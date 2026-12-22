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

    # report.md
    R = []
    R.append("# Team analysis — nodes, load, pushback, nudges")
    R.append("")
    R.append("> Signals are evidence-cited work behaviour. This is a private coaching aid,")
    R.append("> not a performance review. Nudges are DRAFTS — you send them.")
    R.append("")
    R.append("## 1. Relationship nodes")
    R.append("")
    R.append("```mermaid")
    R.append(mermaid(nodes, edges))
    R.append("```")
    R.append("")
    top = sorted(edges.items(), key=lambda kv: -sum(kv[1].values()))[:8]
    R.append("**Strongest routes:** " + " · ".join(f"{f}→{t} ({sum(k.values())})" for (f, t), k in top))
    R.append("")
    patch_edges = [(f, t, k) for (f, t), k in edges.items() if k["patch"]]
    if patch_edges:
        R.append("**Patch dependency (who fixes whose holes):**")
        for f, t, k in patch_edges:
            R.append(f"- {f} raises problems → **{t} patches** ({k['patch']}×) — dependency, not collaboration")
        R.append("")
    R.append("## 2. Pushback: what to act on, what to talk about")
    R.append("")
    R.append("Pushback with a concrete reason is **information**: plan around it. Most pushback is polite and ordinary; none of it is a verdict on a person.")
    R.append("")
    R.append("**Valid pushback (act on it):**")
    for v in valid:
        tag = {"constraint": " · constraint", "decline": " · declined with a reason"}.get(v.get("kind"), "")
        R.append(f"- {v['ts'][:16]} **{v['person']}**{tag}: “{v['text']}…”")
    if not valid:
        R.append("- none detected")
    R.append("")
    if buckets["decline"]:
        R.append("**Declined without a reason (ask what would make it possible, or by when):**")
        for d in buckets["decline"]:
            R.append(f"- {d['ts'][:16]} **{d['person']}**: “{d['text']}…”")
        R.append("")
    if buckets["deflect"]:
        R.append("**Owner questions (\"I think that's under X?\") — settle the owner in writing, don't argue it in chat:**")
        for d in buckets["deflect"]:
            jd = role_line(docs_text, d["person"]) if docs_text else ""
            hit = overlap_words(d["text"], jd) if jd else []
            note = f" · their role doc also lists *{', '.join(hit)}*: “{jd[:140]}”" if hit else ""
            R.append(f"- {d['ts'][:16]} **{d['person']}**: “{d['text']}…”{note}")
        R.append("")
    if loops_open:
        R.append("**\"Let me check and get back\" — did it come back?**")
        for o in loops_open:
            status = f"closed after {o['days']} days" if o["closed_ts"] else "**still open**"
            R.append(f"- {o['ts'][:16]} **{o['person']}**: “{o['text']}…” → {status}")
        R.append("")
    if buckets["punt"]:
        R.append("**Decisions handed back to the team (needs an owner, not a discussion):**")
        for d in buckets["punt"]:
            R.append(f"- {d['ts'][:16]} **{d['person']}**: “{d['text']}…”")
        R.append("")
    if loops:
        R.append("**Validation loops (process gap — give templates, decide faster):**")
        for l in loops[:6]:
            R.append(f"- {l['ts'][:16]} **{l['person']}**: “{l['text']}…”")
        if len(loops) > 6:
            R.append(f"- …and {len(loops) - 6} more")
        R.append("")
    if noise:
        R.append("**Noise (sarcasm — handle as friction, don't act on content):**")
        for n in noise[:6]:
            R.append(f"- {n['ts'][:16]} **{n['person']}**: “{n['text']}…”")
        if len(noise) > 6:
            R.append(f"- …and {len(noise) - 6} more")
        R.append("")
    R.append("## 3. Overload flags")
    R.append("")
    jd_gaps = {}
    if overload:
        for f in overload:
            jd_gap = ""
            if docs_text and f["person"].split()[0] in docs_text:
                for line in docs_text.splitlines():
                    if f["person"].split()[0] in line and re.search(r"escalat|hand off|leave|on-call|absorb", line, re.I):
                        jd_gap = line.strip()
                        break
            jd_gaps[f["person"]] = jd_gap
            gap_txt = f" — **JD gap:** “{jd_gap}”" if jd_gap else ""
            R.append(f"- 🔴 **{f['person']}**: {f['after']}% after-hours, {f['msgs']} msgs, deliver {f['deliver']} vs commit {f['commit']}, asked-about {f['asked_about']}×{gap_txt}")
    else:
        R.append("- none detected")
    R.append("")
    R.append("## 4. Who can help, and how")
    R.append("")
    for c in helpers:
        note = "follow-through proven" if (c["follow"] or 0) >= 1 else ("needs validation loops — give a template, not open-ended asks" if c["questions"] >= 3 else "capacity, skill match unverified")
        R.append(f"- **{c['person']}** — {c['msgs']} msgs, {c['after']}% after-hours, follow-through {c['follow']}, questions {c['questions']} → {note}")
    R.append("")
    R.append("## 5. Nudge drafts (you send them)")
    R.append("")
    R.append("Every draft uses the same shape: Task · Output · By · Done means · Where. Edit the wording into your own voice before sending.")
    R.append("")
    helper = next((c["person"] for c in helpers if (c["follow"] or 0) >= 1), helpers[0]["person"] if helpers else "a named backup")
    for f in overload:
        R.append(f"**To {f['person']} (redistribute):**")
        R.append(f"> Task: pick one of your open items and hand it to {helper} with a short note — you've delivered {f['deliver']} things, {f['after']}% of your messages after hours. | Output: one hand-off note | By: tomorrow 5pm | Done means: {helper} confirms they have it, and you stop working on it | Where: {main_channel}")
        R.append("")
        if jd_gaps.get(f["person"]):
            R.append(f"**To {f['person']} (boundary, JD-backed):**")
            R.append(f"> Task: log blockers instead of fixing silently — your role doc says: “{jd_gaps[f['person']][:160]}” | Output: one line in the tracker when the load goes past normal hours | By: ongoing | Done means: no more late-night catch-up that nobody knows about | Where: {main_channel}")
            R.append("")
    still_open = [o for o in loops_open if not o["closed_ts"]]
    for o in still_open:
        R.append(f"**To {o['person']} (close the loop):**")
        R.append(f"> Task: come back on “{o['text'][:90]}” ({o['ts'][:10]}) | Output: the answer, or a new date | By: tomorrow 12pm | Done means: one reply in the thread | Where: {o['channel'] or main_channel}")
        R.append("")
    fixes = []
    if len(buckets["deflect"]) >= 2:
        fixes.append(f"Write an owner list for recurring tasks (task → owner → backup) and get it confirmed in one line by the manager — {len(buckets['deflect'])} tasks bounced between people with \"I think that's under…?\".")
    late = [o for o in loops_open if not o["closed_ts"] or (o["days"] or 0) > 2]
    if len(late) >= 2:
        fixes.append(f"Every \"let me check\" gets a date (\"…by Thu 3pm\") — {len(loops_open)} deferrals, {len(late)} came back late or not at all.")
    if buckets["punt"]:
        who = ", ".join(sorted({p["person"] for p in buckets["punt"]}))
        n = len(buckets["punt"])
        fixes.append(f"Ask {who} for a one-line mandate (\"X decides Y; tell me only if it costs more than Z\") — {n} decision{'s were' if n > 1 else ' was'} handed back to the team.")
    if len(loops) >= 3:
        fixes.append(f"A decision template for drafts (who decides, by when, what \"good enough\" means) — {len(loops)} approval loops.")
    for f in overload:
        fixes.append(f"Stop routing to {f['person']} by default: say \"who else can take this?\" before accepting their \"I can help\".")
    R.append("**To the lead (process fixes, evidence-cited):**")
    for x in fixes or ["no recurring process gap detected in this period"]:
        R.append(f"- {x}")
    R.append("")
    R.append("**Data limits:** chats show what was written, not what happened in person or in DMs. Use this to decide what to ask about, not to conclude.")
    R.append("")
    (out / "report.md").write_text("\n".join(R) + "\n")
    print(f"analysis → {out}/ (graph.md, report.md, graph.json) · {len(valid)} valid pushback · {len(buckets['deflect'])} owner questions · {sum(1 for o in loops_open if not o['closed_ts'])} open loops · {len(noise)} noise · {len(overload)} overload flag(s)")

if __name__ == "__main__":
    main()
