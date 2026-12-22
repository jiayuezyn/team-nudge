#!/usr/bin/env python3
"""team-nudge analyze: relationship-node graph + overload/valid-pushback analysis +
auto-nudge drafts, from an ingest run's messages.jsonl + stats.md.

  analyze.py <messages.jsonl> [--docs DIR] [--out DIR] [--sop NAME]

Outputs in DIR:
  graph.md      relationship nodes as mermaid + edge table (who routes work to whom,
                who patches whose holes)
  report.md     the full analysis: graph, valid-vs-noise pushback, overload flags,
                who-can-help matrix, JD-gap notes, assignments, auto-nudge drafts
  graph.json    machine-readable edges for dashboards

Stdlib only. Nudges are DRAFTS — nothing is sent (the skill's rule).
"""
import argparse, json, re, sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

# ── patterns ────────────────────────────────────────────────────────────────
PATCH = re.compile(r"\b(fixed|patched|rebuilt|re-ran|re-run|normalised|normalized|resolved|handled it|it's fine|cross-check|reconcil)\b", re.I)
PROBLEM = re.compile(r"\b(broken|breaks|missing|discrepanc|wrong|mismatch|fails?|drifts?|blocked|delay|error|bug|issue)\b", re.I)
PUSHBACK = re.compile(r"\b(please stop|don't|do not|not going to|against|it breaks|will delay|re-validat|already (done|tested|documented)|80% done|stop re-architect|one week\. please|stabilise first|can we stabilise)\b", re.I)
REASON = re.compile(r"\b(because|since|missing|breaks|delay|re-validat|conflict|duplicate|casing|flags|format|drift|tests?|pipeline|deadline|go-live|documented|stabilise|stability|went live|parallel|automatically)", re.I)  # no trailing \b: "re-validat" must match "re-validating"
SARCASM = re.compile(r"\b(sure|wonderful|great\.|fantastic|confetti|love it|funny how|of course|progress\.|efficient\.|sprinkle|bold strategy|amazing)\b", re.I)
VALIDATION_ASK = re.compile(r"\b(can you check|please check|check (my|the) draft|can you confirm|don'?t want to send wrong|is it ok|should i (say|send|forward))\b", re.I)
# everyday (polite) patterns — most real teams push back like this, not with sarcasm
DECLINE = re.compile(r"\b(quite packed|very packed|packed with|tied up|full this week|not sure i can|can someone else|can'?t make it|cannot make it|not free)\b", re.I)
DECLINE_REASON = re.compile(r"\b(audit|report|launch|driving|because|since|leave|clash|deadline|meeting|from next|after the)\b", re.I)
CONSTRAINT = re.compile(r"\b(before (anyone|we)|must be confirmed|need \w+'?s? (approval|go-ahead)|non-refundable|at risk|over the budget)\b", re.I)
DEFLECT = re.compile(r"\b(more under|should be under|not really (ours|mine|my)|i'?m only on|i thought \w+ (was|is) (handling|doing|on)|maybe \w+ (can|could) (help|take|do)|maybe \w+\?|(procurement|marketing|finance|it|ops) right\?)", re.I)
DEFER = re.compile(r"\b(let me check|get back to you|get back\b|will revert|and revert|will update you|still checking)", re.I)
CLOSE = re.compile(r"\b(done|sent|shared|completed|uploaded|submitted|fixed|scheduled|signed|ordered|printed|confirmed|siap|dah hantar)\b", re.I)
PUNT = re.compile(r"\b(sort it out among yourselves|you guys decide|among yourselves|discuss in (monday|next|the) meeting|let'?s discuss (it )?(later|in))\b", re.I)
STOP = set("the and for that this with from have will can our your just been only also into then than them they what when about which would could should their there right maybe think under more".split())
MENTION = re.compile(r"\b([A-Z][a-z]{2,})\b")

def load_msgs(path):
    return [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]

def parse_ts(m):
    return datetime.fromisoformat(m["ts"])

# ── graph ───────────────────────────────────────────────────────────────────
def build_graph(msgs):
    """Directed edges: reply-chain (prev speaker → this speaker) and explicit
    mentions. Edge kinds: reply, patch (a fix following someone else's problem),
    mention, validate (an approval/validation request)."""
    edges = defaultdict(lambda: {"reply": 0, "patch": 0, "mention": 0, "validate": 0})
    nodes = set()
    prev = None
    for m in sorted(msgs, key=parse_ts):
        me = m["person"]
        nodes.add(me)
        kind_extra = []
        if VALIDATION_ASK.search(m["text"]):
            kind_extra.append("validate")
        if PATCH.search(m["text"]) and prev and prev["person"] != me and PROBLEM.search(prev["text"] or ""):
            kind_extra.append("patch")
        if prev and prev["person"] != me:
            edges[(prev["person"], me)]["reply"] += 1
            if "patch" in kind_extra:
                edges[(prev["person"], me)]["patch"] += 1
            if "validate" in kind_extra:
                edges[(prev["person"], me)]["validate"] += 1
        mentioned = set(MENTION.findall(m["text"])) - {me.split()[0]}
        for name in mentioned:
            full = next((n for n in nodes if n.startswith(name) or name in n), None)
            if full and full != me:
                edges[(me, full)]["mention"] += 1
                if PROBLEM.search(m["text"]):
                    edges[(me, full)]["patch"] += 1
        prev = m
    return nodes, edges

def mermaid(nodes, edges, min_weight=3):
    lines = ["graph LR"]
    for n in sorted(nodes):
        lines.append(f"  {n.split()[0].lower()}[{n}]")
    for (a, b), k in sorted(edges.items(), key=lambda kv: -sum(kv[1].values())):
        if sum(k.values()) < min_weight:  # one-off replies make the picture unreadable; graph.json keeps them
            continue
        label = " ".join(f"{kind}:{v}" for kind, v in k.items() if v)
        lines.append(f"  {a.split()[0].lower()} -->|{label}| {b.split()[0].lower()}")
    return "\n".join(lines)

# ── pushback: valid vs noise ────────────────────────────────────────────────
def classify_pushback(msgs, buckets=None):
    """Buckets: valid pushback (reason cited), noise (sarcasm/no reason),
    validation loops (asking permission — a process gap, not pushback).
    `buckets` (optional dict) also collects the everyday kinds: declines without
    a reason, deflections ("I think that's under X?"), deferrals and punts."""
    valid, noise, loops = [], [], []
    b = buckets if buckets is not None else {}
    for k in ("decline", "deflect", "defer", "punt"):
        b.setdefault(k, [])
    for m in msgs:
        rec = {"person": m["person"], "ts": m["ts"], "text": m["text"][:160], "channel": m.get("channel", "")}
        if VALIDATION_ASK.search(m["text"]):
            loops.append(rec)
            continue
        if PUNT.search(m["text"]):
            b["punt"].append(rec)
            continue
        if CONSTRAINT.search(m["text"]):
            valid.append({**rec, "has_reason": True, "sarcasm": False, "kind": "constraint"})
            continue
        if DEFER.search(m["text"]):  # "tied up, will check and revert" is a deferral, not a decline
            b["defer"].append(rec)
            continue
        if DECLINE.search(m["text"]):
            if DECLINE_REASON.search(m["text"]) or REASON.search(m["text"]):
                valid.append({**rec, "has_reason": True, "sarcasm": False, "kind": "decline"})
            else:
                b["decline"].append(rec)
            continue
        if DEFLECT.search(m["text"]):
            b["deflect"].append(rec)
            continue
        if SARCASM.search(m["text"]):
            noise.append({"person": m["person"], "ts": m["ts"], "text": m["text"][:160],
                          "has_reason": bool(REASON.search(m["text"])), "sarcasm": True})
            continue
        if PUSHBACK.search(m["text"]):
            rec = {"person": m["person"], "ts": m["ts"], "text": m["text"][:160],
                   "has_reason": bool(REASON.search(m["text"])), "sarcasm": bool(SARCASM.search(m["text"]))}
            if rec["has_reason"] and not rec["sarcasm"]:
                valid.append(rec)
            # a "don't" with no reason and no sarcasm is just a sentence, not pushback
    return valid, noise, loops

GENERIC = STOP | set("check checking update tomorrow tonight back team still revert sorry today will done sent shared ready".split())

def topic(text):
    return {x.rstrip("s") for x in re.findall(r"[a-z]{4,}", text.lower())} - GENERIC

def open_loops(msgs, defers):
    """A deferral ("let me check and get back") is closed only when the same person
    later delivers on the SAME topic in the same channel. The topic = the deferral's
    own words + the message it answered (e.g. "Arun, posters?")."""
    ordered = sorted(msgs, key=parse_ts)
    rows = []
    for d in defers:
        t0 = datetime.fromisoformat(d["ts"])
        before = [m for m in ordered if parse_ts(m) < t0 and m.get("channel", "") == d["channel"] and m["person"] != d["person"]]
        subject = topic(d["text"]) | (topic(before[-1]["text"]) if before else set())
        closed = next((m for m in ordered
                       if m["person"] == d["person"] and m.get("channel", "") == d["channel"]
                       and parse_ts(m) > t0 and CLOSE.search(m["text"]) and not DEFER.search(m["text"])
                       and subject & topic(m["text"])), None)
        rows.append({**d, "closed_ts": closed["ts"] if closed else None,
                     "days": round((parse_ts(closed) - t0).total_seconds() / 86400, 1) if closed else None})
    return rows

def role_line(docs_text, person):
    """The role-doc line that names this person (first name match), or ''."""
    first = person.split()[0]
    return next((l.strip() for l in docs_text.splitlines() if first in l and len(l.strip()) > 20), "")

SELF = re.compile(r"\b(only|we can|we do|i'?m on)\b", re.I)

def overlap_words(msg, role):
    """Words the deflected subject shares with the deflector's role line. Clauses where
    people describe their own job ("we only do posters") are ignored: that is not
    the thing being pushed away."""
    subject = " ".join(c for c in re.split(r"[,.?!;]", msg) if not SELF.search(c))
    w = lambda t: {x.rstrip("s") for x in re.findall(r"[a-z]{4,}", t.lower())} - STOP
    return sorted(w(subject) & w(role))

# ── overload + helpers ──────────────────────────────────────────────────────
def load_stats(stats_path):
    rows = {}
    for line in Path(stats_path).read_text().splitlines():
        if not line.startswith("| ") or "Person" in line or line.startswith("|--"):
            continue
        cols = [c.strip() for c in line.strip("|").split("|")]
        if len(cols) == 10:
            rows[cols[0]] = {"msgs": int(cols[1]), "days": int(cols[2]), "reply": cols[4],
                             "commit": int(cols[5]) if cols[5].isdigit() else 0,
                             "deliver": int(cols[6]) if cols[6].isdigit() else 0,
                             "questions": int(cols[8]),
                             "after": int(cols[9].rstrip("%"))}
    return rows

def overload_flags(stats, msgs):
    """Overloaded = high after-hours AND high volume AND (deliver ≥ commit)."""
    flags = []
    ask_count = defaultdict(int)
    for m in msgs:
        for name in set(MENTION.findall(m["text"])):
            ask_count[name] += 1
    for person, s in stats.items():
        if s["after"] >= 35 and s["msgs"] >= 15 and s["deliver"] >= s["commit"]:
            flags.append({"person": person, "after": s["after"], "msgs": s["msgs"],
                          "deliver": s["deliver"], "commit": s["commit"],
                          "asked_about": ask_count.get(person.split()[0], 0) + ask_count.get(person, 0)})
    return sorted(flags, key=lambda f: -f["after"]), ask_count

def who_can_help(stats, overload):
    """Candidates = everyone not overloaded, ranked by (capacity, follow-through).
    Capacity = low msg volume + low after-hours; follow-through = deliver/commit."""
    overloaded = {f["person"] for f in overload}
    cands = []
    for person, s in stats.items():
        if person in overloaded:
            continue
        follow = (s["deliver"] / s["commit"]) if s["commit"] else None
        cands.append({"person": person, "msgs": s["msgs"], "after": s["after"],
                      "commit": s["commit"], "deliver": s["deliver"],
                      "follow": round(follow, 2) if follow is not None else None,
                      "questions": s["questions"]})
    def rank(c):
        tier = 0 if (c["follow"] or 0) >= 1 else (1 if c["follow"] is not None else 2)
        return (tier, c["questions"], c["msgs"])
    return sorted(cands, key=rank)

# ── main ────────────────────────────────────────────────────────────────────
def main(argv=None):
    ap = argparse.ArgumentParser(prog="analyze")
    ap.add_argument("messages_jsonl")
    ap.add_argument("--stats", default=None, help="stats.md from ingest (default: alongside messages)")
    ap.add_argument("--docs", default=None, help="docs dir with JD/SOP text (grounding)")
    ap.add_argument("--out", default=".")
    ap.add_argument("--me", default=None, help="your own name in the chats: never scored, never suggested as a helper")
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    stats_path = a.stats or (Path(a.messages_jsonl).parent / "stats.md")
    docs_text = ""
    if a.docs:
        docs_text = "\n".join(f.read_text() for f in Path(a.docs).iterdir() if f.is_file())

    msgs = load_msgs(a.messages_jsonl)
    stats = load_stats(stats_path)
    if a.me:
        stats.pop(a.me, None)
    nodes, edges = build_graph(msgs)
    buckets = {}
    valid, noise, loops = classify_pushback(msgs, buckets)
    if a.me:
        loops = [l for l in loops if l["person"] != a.me]
    loops_open = open_loops(msgs, buckets["defer"])
    overload, ask_count = overload_flags(stats, msgs)
    helpers = who_can_help(stats, overload)
    channels = defaultdict(int)
    for m in msgs:
        channels[m.get("channel", "")] += 1
    main_channel = max(channels, key=channels.get) if channels else "this channel"

    # graph.md
    graph_lines = ["# Relationship graph (nodes = people, edges = interactions)",
                   "",
                   "```mermaid", mermaid(nodes, edges), "```", "",
                   "| From → To | replies | patches | mentions | validations |",
                   "|---|---|---|---|---|"]
    for (f, t), k in sorted(edges.items(), key=lambda kv: -sum(kv[1].values())):
        if sum(k.values()) >= 2:
            graph_lines.append(f"| {f} → {t} | {k['reply']} | {k['patch']} | {k['mention']} | {k['validate']} |")
    (out / "graph.md").write_text("\n".join(graph_lines) + "\n")
    (out / "graph.json").write_text(json.dumps(
        {"nodes": sorted(nodes), "edges": [{"from": f, "to": t, **k} for (f, t), k in edges.items()]}, indent=1))

    # report.md — written for a tired lead first, and every message for the person receiving it
    def first(name):
        """What a colleague would call them: 'Wei Jie' for Wei Jie Tan, 'Siti' for Siti Aminah,
        'Ahmad' for Ahmad bin Ali. Edit the drafts if this guesses wrong."""
        parts = name.split()
        for i, w in enumerate(parts):
            if w.lower() in ("bin", "binti", "a/l", "a/p", "anak", "s/o", "d/o") and i:
                parts = parts[:i]
                break
        return " ".join(parts[:-1]) if len(parts) >= 3 else parts[0]
    jd_gaps = {}
    for f in overload:
        jd_gaps[f["person"]] = ""
        if docs_text and first(f["person"]) in docs_text:
            for line in docs_text.splitlines():
                if first(f["person"]) in line and re.search(r"escalat|hand off|leave|on-call|absorb", line, re.I):
                    jd_gaps[f["person"]] = line.strip()
                    break
    helper = next((c["person"] for c in helpers if (c["follow"] or 0) >= 1), helpers[0]["person"] if helpers else None)
    still_open = [o for o in loops_open if not o["closed_ts"]]
    late = [o for o in loops_open if not o["closed_ts"] or (o["days"] or 0) > 2]

    def subject_of(text):
        """'the registration form' from 'Let me check with my team on the registration form…';
        short words count when they lead into a kept word ('run' in 'run sheet')."""
        keep = topic(text)
        words = re.findall(r"[A-Za-z]+", text)
        mark = [w.lower().rstrip("s") in keep for w in words]
        for i in range(len(words) - 1):
            if not mark[i] and mark[i + 1] and len(words[i]) >= 3 and words[i].lower() not in GENERIC | {"the", "and", "for", "with"}:
                mark[i] = True
        picked = [w for w, m in zip(words, mark) if m][:3]
        return ("the " + " ".join(picked).lower()) if picked else None

    # what to do first (max 3), in plain words
    start_here = []
    for f in overload[:1]:
        start_here.append(f"**Take something off {first(f['person'])}'s plate** before asking them for anything new. They are carrying more than anyone else.")
    if len(buckets["deflect"]) >= 2:
        start_here.append(f"**Agree who owns what, in writing.** {len(buckets['deflect'])} times a task was passed around with \"I think that's under…?\". People weren't refusing; nobody had told them.")
    if still_open:
        names = ", ".join(sorted({first(o['person']) for o in still_open}))
        start_here.append(f"**Close the open \"let me check\" items** with a friendly nudge to {names}, and ask for a date with every future \"let me check\".")
    if not start_here and valid:
        start_here.append("**Read the concerns with a good reason first.** They are early warnings that save time or money.")

    R = []
    R.append("# Your team, in plain words")
    R.append("")
    R.append("> Private notes for you. This is not a performance review, and nothing has been sent.")
    R.append("> It only shows what was written in the chats — not what happened in person or in DMs.")
    R.append("")
    R.append("## Start here")
    R.append("")
    for i, x in enumerate(start_here or ["Nothing urgent stood out. Use the sections below to plan the next round of work."], 1):
        R.append(f"{i}. {x}")
    R.append("")

    # ── messages you can send ──
    R.append("## Messages you can send")
    R.append("")
    R.append("Each message thanks the person for something real, asks for one small thing, and makes it easy to say yes or suggest another time. Change the words so they sound like you. Don't paste numbers from this report into a message — they're for you, not for them.")
    R.append("")
    overloaded_names = {f["person"] for f in overload}

    def handoff(person):
        """The concrete thing this person should pass on, and to whom: work they took on
        that sits in someone else's role line (e.g. goodie bags → procurement). Falls back
        to their most recent piece of work, passed to the best helper."""
        roles = {}
        for other in stats:
            if other in overloaded_names or other == person or other == a.me:
                continue
            line = role_line(docs_text, other) if docs_text else ""
            if line:
                label = re.sub(r"^\s*\d+[.)]\s*", "", line.split("(")[0]).strip(" :-")
                roles[other] = (topic(line), label)
        best, best_score, best_at = None, 0, ""
        mine = sorted((m for m in msgs if m["person"] == person), key=parse_ts)
        for m in mine:
            words = topic(m["text"])
            for other, (rwords, label) in roles.items():
                hit = words & rwords
                if not hit:
                    continue
                # the longest run of adjacent matching words: "goodie bags", not "suppliers … goodie bags"
                toks = re.findall(r"[A-Za-z]+", m["text"])
                runs, cur = [], []
                for w in toks:
                    if w.lower().rstrip("s") in hit:
                        cur.append(w.lower())
                    else:
                        if cur:
                            runs.append(cur)
                        cur = []
                if cur:
                    runs.append(cur)
                run = max(runs, key=len) if runs else []
                if len(run) >= 2 and (len(run) > best_score or (len(run) == best_score and m["ts"] > best_at)):
                    best, best_score, best_at = ("the " + " ".join(run[:3]), other, label), len(run), m["ts"]
        if best:
            return best
        # fallback: the last thing they fixed or built ("fixed the procurement casing issue")
        DID = re.compile(r"\b(?:fixed|rebuilt|patched|built|made|ordered|sorted|handled|updated|set up)\s+(?:the\s+|a\s+)?([a-z]+(?:\s+[a-z]+){0,2})", re.I)
        for m in reversed(mine):
            hit = DID.search(m["text"])
            if hit:
                words = [w for w in hit.group(1).lower().split() if w not in STOP and w not in {"properly", "again", "too", "also", "this", "time"}]
                if words:
                    return ("the " + " ".join(words), helper, "") if helper else (None, None, "")
        return (None, helper, "")

    for f in overload:
        p = first(f["person"])
        thing, to, label = handoff(f["person"])
        R.append(f"**To {f['person']} (lighten the load):**")
        if thing and to:
            why = f" It's usually {first(to)}'s area anyway." if label else ""
            hand = f" Could you pass {thing} over to {first(to)}?{why} A short note on where it stands is plenty — I'll let {first(to)} know it's coming."
        elif to:
            hand = f" Could you tell me which of your tasks {first(to)} could take over? I'll set it up with {first(to)}."
        else:
            hand = " Could you tell me which of your tasks someone else could take over?"
        R.append(f"> Hi {p}, thank you for everything you've picked up lately — a lot went smoothly because of you. I don't want it all sitting on your plate, though.{hand} Tomorrow by 5pm would be great, but tell me if another time works better.")
        R.append(f"> ")
        R.append(f"> And going forward: if something is going to eat into your evening, just tell me that day. That's exactly what I want to hear about, and it's never a bother.")
        R.append("")
        if to:
            what = thing or "one item"
            R.append(f"**To {to} (heads-up):**")
            R.append(f"> Hi {first(to)}, {p} will pass you {what} with a short note on where it stands. Could you take it from there? Shout if you're already full and we'll find another way. Thank you!")
            R.append("")
    by_person = defaultdict(list)
    for o in still_open:
        subj = subject_of(o["text"])
        if subj and subj not in by_person[o["person"]]:
            by_person[o["person"]].append(subj)
        by_person.setdefault(o["person"], [])
    for person, subjects in by_person.items():
        what = " and ".join(subjects) if subjects else "what you were checking"
        R.append(f"**To {person} (friendly follow-up):**")
        R.append(f"> Hi {first(person)}, just circling back on {what}. No need for the full answer yet — a quick reply with either the answer or a day that works for you is perfect. Could you let me know by tomorrow 12pm? Thanks!")
        R.append("")
    for d in buckets["decline"]:
        R.append(f"**To {d['person']} (no-pressure check):**")
        R.append(f"> Hi {first(d['person'])}, no problem at all if that doesn't work for you. Is there a time that does, or someone you'd suggest? Either answer helps.")
        R.append("")
    punters = sorted({p["person"] for p in buckets["punt"]})
    if punters or len(buckets["deflect"]) >= 2:
        to = punters[0] if punters else "whoever assigns the work"
        R.append(f"**To {to} (one quick decision):**")
        R.append(f"> Hi {first(to) if punters else 'there'}, could you help with one thing? A few tasks have been going back and forth because it isn't clear who owns them. I'll draft a short owner list — you'd only need to reply \"ok\" or change anything. It'll save everyone time next round.")
        R.append("")

    # ── what people said, and what to do with it ──
    R.append("## What people said, and what to do with it")
    R.append("")
    R.append("Most pushback in a busy team is ordinary and polite. None of it is a verdict on a person — it tells you where the process needs help.")
    R.append("")
    R.append("**Concerns with a good reason — plan around these:**")
    for v in valid:
        tag = {"constraint": " *(cost or deadline warning)*", "decline": " *(busy, with a reason)*"}.get(v.get("kind"), "")
        R.append(f"- {v['ts'][:10]} **{v['person']}**{tag}: “{v['text']}”")
    if not valid:
        R.append("- none in these chats")
    R.append("")
    if buckets["deflect"]:
        R.append("**Not sure whose job it is — settle it with a written owner list:**")
        for d in buckets["deflect"]:
            jd = role_line(docs_text, d["person"]) if docs_text else ""
            hit = overlap_words(d["text"], jd) if jd else []
            note = f" — *their role guide also mentions {', '.join(hit)}: “{jd[:140]}”*" if hit else ""
            R.append(f"- {d['ts'][:10]} **{d['person']}**: “{d['text']}”{note}")
        R.append("")
    if loops_open:
        R.append("**Said they'd check and get back — did they?**")
        for o in loops_open:
            status = f"came back after {o['days']:g} days" if o["closed_ts"] else "**not yet**"
            R.append(f"- {o['ts'][:10]} **{o['person']}**: “{o['text']}” → {status}")
        R.append("")
    if buckets["decline"]:
        R.append("**Said no without a reason — ask kindly what would work:**")
        for d in buckets["decline"]:
            R.append(f"- {d['ts'][:10]} **{d['person']}**: “{d['text']}”")
        R.append("")
    if buckets["punt"]:
        R.append("**Decisions passed back to the team — someone needs to decide:**")
        for d in buckets["punt"]:
            R.append(f"- {d['ts'][:10]} **{d['person']}**: “{d['text']}”")
        R.append("")
    if loops:
        R.append("**Asked for approval many times — give a simple template and say what \"good enough\" looks like:**")
        for l in loops[:6]:
            R.append(f"- {l['ts'][:10]} **{l['person']}**: “{l['text']}”")
        if len(loops) > 6:
            R.append(f"- …and {len(loops) - 6} more")
        R.append("")
    if noise:
        R.append("**Frustration (sarcastic remarks) — talk about it in person; don't act on the content:**")
        for n in noise[:6]:
            R.append(f"- {n['ts'][:10]} **{n['person']}**: “{n['text']}”")
        if len(noise) > 6:
            R.append(f"- …and {len(noise) - 6} more")
        R.append("")

    # ── load ──
    R.append("## Who is carrying a lot, and who has room")
    R.append("")
    for f in overload:
        gap = f" Their role guide says: *“{jd_gaps[f['person']]}”* — they haven't raised it, so you'll need to." if jd_gaps.get(f["person"]) else ""
        R.append(f"- **{f['person']} is carrying a lot.** Finished {f['deliver']} things; {f['after']}% of their messages were sent outside working hours.{gap}")
    if not overload:
        R.append("- Nobody stands out as overloaded in these chats.")
    for c in helpers:
        if (c["follow"] or 0) >= 1:
            note = f"finishes what they take on ({c['deliver']} done, {c['commit']} promised). A good first choice."
        elif c["commit"] and c["follow"] is not None:
            note = f"said \"I'll do it\" {c['commit']} times, {c['deliver']} done so far. Give a clear date with every ask."
        elif c["deliver"]:
            note = f"delivered {c['deliver']} thing{'s' if c['deliver'] > 1 else ''} in these chats without being chased."
        elif c["questions"] >= 3:
            note = f"asks questions before starting ({c['questions']}). A short written ask with an example helps."
        else:
            note = "not enough in the chats to tell. Ask them directly."
        R.append(f"- **{c['person']}**: {note}")
    R.append("")

    # ── process ──
    fixes = []
    if len(buckets["deflect"]) >= 2:
        fixes.append("**One owner list** (task → owner → backup), confirmed in one line by the manager, before the next task list goes out.")
    if len(late) >= 2:
        fixes.append("**Every \"let me check\" gets a date**, e.g. \"let me check, back to you by Thu 3pm\". Say it yourself first; others copy it.")
    if buckets["punt"]:
        fixes.append("**A one-line mandate** from the manager: \"X decides Y; tell me only if it costs more than Z\". Fewer things wait on one person.")
    if len(loops) >= 3:
        fixes.append("**A simple template** for drafts that need sign-off: who decides, by when, and what \"good enough\" means.")
    for f in overload:
        fixes.append(f"**Ask \"who else can take this?\"** before accepting {first(f['person'])}'s \"I can help\". Being willing isn't the same as having time.")
    R.append("## Small changes that make the next round easier")
    R.append("")
    for x in fixes or ["Nothing recurring stood out in this period."]:
        R.append(f"- {x}")
    R.append("")

    # ── who works with whom (least urgent, last) ──
    R.append("## Who works with whom")
    R.append("")
    R.append("Arrows show who replied to or mentioned whom, at least 3 times. Thick clusters are where work actually flows.")
    R.append("")
    R.append("```mermaid")
    R.append(mermaid(nodes, edges))
    R.append("```")
    R.append("")
    patch_edges = [(f, t, k) for (f, t), k in edges.items() if k["patch"]]
    if patch_edges:
        R.append("**Who quietly fixes problems others raise:**")
        for f, t, k in patch_edges:
            R.append(f"- {t} fixed things after {f} raised them ({k['patch']}×). Worth thanking — and worth checking it isn't always the same person.")
        R.append("")
    (out / "report.md").write_text("\n".join(R) + "\n")
    print(f"analysis → {out}/ (graph.md, report.md, graph.json) · {len(valid)} valid pushback · {len(buckets['deflect'])} owner questions · {sum(1 for o in loops_open if not o['closed_ts'])} open loops · {len(noise)} noise · {len(overload)} overload flag(s)")

if __name__ == "__main__":
    main()
