#!/usr/bin/env python3
"""team-nudge ingest: turn chat exports and documents into one normalised message file
plus per-person work-pattern stats. Standard library only (Python 3.9+).

Inputs (files or folders, mixed):
  WhatsApp export .txt (Android "12/10/2026, 14:32 - Name: text" or iOS "[12/10/2026, 2:32:15 PM] Name: text")
  Slack export folder (channel/*.json + users.json) or a single Slack JSON list
  Generic chat CSV with columns time,person,text (any order, header required)
  Documents: .pdf (needs pdftotext), .docx, .txt, .md -> copied as text for scope reading

Usage:
  ingest.py <inputs...> [--out DIR] [--mdy] [--mask] [--alias "Full Name=Short"]...
Outputs in DIR:
  messages.jsonl   one {"ts","person","channel","text","source"} per message
  stats.md         per-person table: volume, active days, reply speed, commits vs delivers, after-hours share
  docs/*.txt       extracted document text (job descriptions, SOPs, reviews)
  mask-map.json    real name -> P1..Pn (only with --mask; keep private)
"""
import csv, json, os, re, shutil, statistics, subprocess, sys, zipfile
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Slack unix ts → wall-clock hour: pinned to MYT (+8) so after-hours % is
# deterministic on every machine (the corpus WA text hours are already local).
MYT = timezone(timedelta(hours=8))

WA_ANDROID = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{2,4}),? (\d{1,2}):(\d{2})(?:\s?([AaPp][Mm]))? - ([^:]+): (.*)$")
WA_IOS = re.compile(r"^\[(\d{1,2})/(\d{1,2})/(\d{2,4}),? (\d{1,2}):(\d{2})(?::\d{2})?\s?([AaPp][Mm])?\] ([^:]+): (.*)$")
COMMIT = re.compile(r"\b(will do|i'?ll|i will|noted|ok noted|can do|let me|boleh|nanti saya|akan)\b|^on it\b", re.I)  # "on it" only when it opens the message — "energy on it!" is not a commitment
DELIVER = re.compile(r"\b(done|sent|completed|uploaded|submitted|fixed|shared|published|siap|dah hantar|dah buat)\b", re.I)
QUESTION = re.compile(r"\?\s*$|\b(how|why|what|which|can you|boleh tak|macam mana)\b", re.I)
SYSTEM = re.compile(r"(Messages and calls are end-to-end encrypted|<Media omitted>|This message was deleted|joined using this group|added|left)$", re.I)


def wa_time(d, m, y, hh, mm, ampm, mdy):
    d, m, y, hh, mm = int(d), int(m), int(y), int(hh), int(mm)
    if mdy:
        d, m = m, d
    if y < 100:
        y += 2000
    if ampm:
        ampm = ampm.lower()
        if ampm == "pm" and hh < 12:
            hh += 12
        if ampm == "am" and hh == 12:
            hh = 0
    return datetime(y, m, d, hh, mm)


def mask_text(text, names):
    """Mask full names AND bare first-name mentions — people quote each other by
    first name constantly, and quoted names must not survive --mask (found by
    the 4-week scenario corpus)."""
    for real, alias in sorted(names.items(), key=lambda kv: -len(kv[0])):
        text = text.replace(real, alias)
    token_alias = {}
    for real, alias in names.items():
        for tok in real.split():
            if len(tok) >= 3:
                token_alias[tok] = alias
    for tok in sorted(token_alias, key=len, reverse=True):
        # case-insensitive: people write names lowercase in casual text
        # ("grace's corrected names", "kevin's script") — found in the scenario output
        text = re.sub(r"\b" + re.escape(tok) + r"\b", token_alias[tok], text, flags=re.IGNORECASE)
    return text


def read_whatsapp(path, mdy):
    out, cur = [], None
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.replace("‎", "").replace(" ", " ")
        mt = WA_IOS.match(line) or WA_ANDROID.match(line)
        if mt:
            d, m, y, hh, mm, ampm, who, text = mt.groups()
            try:
                ts = wa_time(d, m, y, hh, mm, ampm, mdy)
            except ValueError:
                continue
            cur = {"ts": ts, "person": who.strip(), "channel": path.stem, "text": text, "source": path.name}
            out.append(cur)
        elif cur:
            cur["text"] += "\n" + line
    return [r for r in out if not SYSTEM.search(r["text"].strip())]


def read_slack_dir(root):
    users = {}
    uf = root / "users.json"
    if uf.exists():
        for u in json.loads(uf.read_text()):
            users[u["id"]] = u.get("real_name") or u.get("profile", {}).get("real_name") or u.get("name")
    out = []
    for f in sorted(root.rglob("*.json")):
        if f.name in ("users.json", "channels.json", "groups.json", "dms.json", "mpims.json", "integration_logs.json"):
            continue
        out += read_slack_list(f, users, f.parent.name)
    return out


def read_slack_list(f, users, channel):
    try:
        data = json.loads(f.read_text())
    except (json.JSONDecodeError, UnicodeDecodeError):
        return []
    if not isinstance(data, list):
        return []
    out = []
    for m in data:
        if not isinstance(m, dict) or "ts" not in m or m.get("subtype") in ("channel_join", "channel_leave", "bot_message"):
            continue
        who = m.get("user_profile", {}).get("real_name") or users.get(m.get("user")) or m.get("user_name") or m.get("user") or "?"
        out.append({"ts": datetime.fromtimestamp(float(m["ts"]), MYT).replace(tzinfo=None), "person": who, "channel": channel,
                    "text": m.get("text", ""), "source": f.name})
    return out


def read_csv_chat(path):
    with path.open(encoding="utf-8", errors="replace") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        return []
    keys = {k.lower().strip(): k for k in rows[0]}
    tk, pk, xk = (next((keys[k] for k in keys if k in names), None) for names in
                  (("time", "timestamp", "date", "ts"), ("person", "user", "name", "sender", "from"), ("text", "message", "body", "content")))
    if not (tk and pk and xk):
        return None  # not a chat CSV
    out = []
    for r in rows:
        try:
            ts = datetime.fromisoformat(r[tk].strip().replace("Z", ""))
        except ValueError:
            continue
        out.append({"ts": ts, "person": r[pk].strip(), "channel": path.stem, "text": r[xk], "source": path.name})
    return out


def docx_text(path):
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8", errors="replace")
    xml = re.sub(r"</w:p>", "\n", xml)
    return re.sub(r"<[^>]+>", "", xml)


def pdf_text(path):
    if not shutil.which("pdftotext"):
        return None
    return subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True).stdout


def looks_whatsapp(path):
    head = path.read_text(encoding="utf-8", errors="replace")[:4000].splitlines()
    return sum(bool(WA_IOS.match(l.replace("‎", "")) or WA_ANDROID.match(l)) for l in head[:40]) >= 3


def main(argv):
    args, out_dir, mdy, mask, aliases = [], None, False, False, {}
    it = iter(argv)
    for a in it:
        if a == "--out":
            out_dir = next(it)
        elif a == "--mdy":
            mdy = True
        elif a == "--mask":
            mask = True
        elif a == "--alias":
            k, _, v = next(it).partition("=")
            aliases[k.strip()] = v.strip()
        else:
            args.append(a)
    if not args:
        print(__doc__)
        return 2
    out = Path(out_dir or Path.home() / ".team-nudge" / "runs" / datetime.now().strftime("%Y%m%d_%H%M%S"))
    (out / "docs").mkdir(parents=True, exist_ok=True)

    msgs, docs, skipped = [], [], []
    for a in args:
        p = Path(a).expanduser()
        slack_users = {}
        if p.is_dir():
            files = [f for f in p.rglob("*") if f.is_file()]
            # per-file routing (a mixed folder can hold Slack JSON AND WhatsApp txt
            # AND docs — found by the 4-week scenario corpus)
            uf = next((f for f in files if f.name == "users.json"), None)
            if uf:
                for u in json.loads(uf.read_text()):
                    slack_users[u["id"]] = u.get("real_name") or u.get("profile", {}).get("real_name") or u.get("name")
                files = [f for f in files if f != uf]
        else:
            files = [p]
        for f in files:
            ext = f.suffix.lower()
            if ext == ".json":
                msgs += read_slack_list(f, slack_users, f.parent.name)
            elif ext == ".csv":
                r = read_csv_chat(f)
                (msgs.extend(r) if r is not None else skipped.append(f.name))
            elif ext == ".txt" and looks_whatsapp(f):
                msgs += read_whatsapp(f, mdy)
            elif ext in (".txt", ".md"):
                docs.append((f, f.read_text(encoding="utf-8", errors="replace")))
            elif ext == ".docx":
                docs.append((f, docx_text(f)))
            elif ext == ".pdf":
                t = pdf_text(f)
                (docs.append((f, t)) if t else skipped.append(f.name + " (pdftotext missing)"))
            else:
                skipped.append(f.name)

    for m in msgs:
        m["person"] = aliases.get(m["person"], m["person"])
    people = sorted({m["person"] for m in msgs})
    names = {p: (f"P{i + 1}" if mask else p) for i, p in enumerate(people)}
    if mask:
        pass
        (out / "mask-map.json").write_text(json.dumps(names, indent=2, ensure_ascii=False))

    msgs.sort(key=lambda m: m["ts"])
    with (out / "messages.jsonl").open("w", encoding="utf-8") as fh:
        for m in msgs:
            text = m["text"]
            if mask:
                text = mask_text(text, names)
            fh.write(json.dumps({"ts": m["ts"].isoformat(timespec="minutes"), "person": names[m["person"]],
                                 "channel": m["channel"], "text": text, "source": m["source"]}, ensure_ascii=False) + "\n")
    for f, t in docs:
        t = t or ""
        if mask:
            t = mask_text(t, names)
        (out / "docs" / (f.stem + ".txt")).write_text(t, encoding="utf-8")

    # Per-person work patterns. Reply speed = minutes from someone else's message in the same channel
    # to this person's next message, counted only when the gap is under 8 hours (same working stretch).
    s = defaultdict(lambda: {"n": 0, "days": set(), "reply": [], "commit": 0, "deliver": 0, "ask": 0, "after": 0, "channels": set()})
    last = {}
    for m in msgs:
        p, st = m["person"], s[m["person"]]
        st["n"] += 1
        st["days"].add(m["ts"].date())
        st["channels"].add(m["channel"])
        st["commit"] += bool(COMMIT.search(m["text"]))
        st["deliver"] += bool(DELIVER.search(m["text"]))
        st["ask"] += bool(QUESTION.search(m["text"]))
        st["after"] += m["ts"].hour >= 19 or m["ts"].hour < 8 or m["ts"].weekday() >= 5
        prev = last.get(m["channel"])
        if prev and prev["person"] != p:
            gap = (m["ts"] - prev["ts"]).total_seconds() / 60
            if gap < 480:
                st["reply"].append(gap)
        last[m["channel"]] = m

    span = f"{msgs[0]['ts']:%Y-%m-%d} to {msgs[-1]['ts']:%Y-%m-%d}" if msgs else "no messages"
    lines = [f"# team-nudge stats", "", f"Messages: {len(msgs)} | People: {len(people)} | Span: {span} | Docs: {len(docs)}", "",
             "Signals are counts of keyword matches, not judgements. Read the messages before concluding anything.", "",
             "| Person | Msgs | Active days | Channels | Median reply (min) | Commit phrases | Deliver phrases | Deliver/commit | Questions | After-hours % |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for p in sorted(s, key=lambda k: -s[k]["n"]):
        st = s[p]
        med = f"{statistics.median(st['reply']):.0f}" if st["reply"] else "-"
        ratio = f"{st['deliver'] / st['commit']:.2f}" if st["commit"] else "-"
        lines.append(f"| {names[p]} | {st['n']} | {len(st['days'])} | {len(st['channels'])} | {med} | {st['commit']} | {st['deliver']} | {ratio} | {st['ask']} | {100 * st['after'] / st['n']:.0f} |")
    if skipped:
        lines += ["", "Skipped: " + ", ".join(skipped)]
    (out / "stats.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"out: {out}\nmessages: {len(msgs)}  people: {len(people)}  docs: {len(docs)}  skipped: {len(skipped)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
