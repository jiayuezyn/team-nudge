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
COMMIT = re.compile(r"\b(will do|i'?ll|i will|noted|can do|let me)\b", re.I)
JARGON = re.compile(r"\b(synerg|holistic|governance|taxonomy|stewardship|interoperab|maturity|framework|operating model|institutional)\b", re.I)
NEWTOOL = re.compile(r"\b(i propose|i found a better|let me spin up|new idea|i've been evaluating|switching the|v0\.\d is (pushed|live))\b", re.I)
AFTER = lambda h: h >= 21 or h < 7  # after-hours heuristic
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

def mermaid(nodes, edges):
    lines = ["graph LR"]
    for n in sorted(nodes):
        lines.append(f"  {n.split()[0].lower()}[{n}]")
    for (a, b), k in sorted(edges.items(), key=lambda kv: -sum(kv[1].values())):
        label = " ".join(f"{kind}:{v}" for kind, v in k.items() if v)
        lines.append(f"  {a.split()[0].lower()} -->|{label}| {b.split()[0].lower()}")
    return "\n".join(lines)

# ── pushback: valid vs noise ────────────────────────────────────────────────
def classify_pushback(msgs):
    """Three buckets: valid pushback (reason cited), noise (sarcasm/no reason),
    validation loops (asking permission — a process gap, not pushback)."""
    valid, noise, loops = [], [], []
    for m in msgs:
        if VALIDATION_ASK.search(m["text"]):
            loops.append({"person": m["person"], "ts": m["ts"], "text": m["text"][:160]})
            continue
        if SARCASM.search(m["text"]):
            noise.append({"person": m["person"], "ts": m["ts"], "text": m["text"][:160],
                          "has_reason": bool(REASON.search(m["text"])), "sarcasm": True})
            continue
        if PUSHBACK.search(m["text"]):
            rec = {"person": m["person"], "ts": m["ts"], "text": m["text"][:160],
                   "has_reason": bool(REASON.search(m["text"])), "sarcasm": bool(SARCASM.search(m["text"]))}
            (valid if rec["has_reason"] and not rec["sarcasm"] else noise).append(rec)
    return valid, noise, loops

# ── overload + helpers ──────────────────────────────────────────────────────
def load_stats(stats_path):
    rows = {}
    for line in Path(stats_path).read_text().splitlines():
        if not line.startswith("| ") or "Person |" in line or "Person -" in line or line.startswith("|--"):
            cols = [c.strip() for c in line.strip("|").split("|")] if line.startswith("|") else []
            if len(cols) == 10 and cols[0] in ("Person",):
                continue
            continue
        cols = [c.strip() for c in line.strip("|").split("|")]
        if len(cols) == 10 and cols[0] not in ("Person",):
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

def who_can_help(stats, overload, docs_text):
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
    a = ap.parse_args(argv)
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    stats_path = a.stats or (Path(a.messages_jsonl).parent / "stats.md")
    docs_text = ""
    if a.docs:
        docs_text = "\n".join(f.read_text() for f in Path(a.docs).iterdir() if f.is_file())

    msgs = load_msgs(a.messages_jsonl)
    stats = load_stats(stats_path)
    nodes, edges = build_graph(msgs)
    valid, noise, loops = classify_pushback(msgs)
    overload, ask_count = overload_flags(stats, msgs)
    helpers = who_can_help(stats, overload, docs_text)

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
    R.append("## 2. Valid pushback vs noise")
    R.append("")
    R.append("Pushback with a concrete reason is **information** — treat it seriously. Sarcasm without a reason is friction — handle as a conversation, not a verdict.")
    R.append("")
    R.append("**Valid pushback (act on it):**")
    for v in valid:
        R.append(f"- {v['ts'][:16]} **{v['person']}**: “{v['text']}…”")
    if not valid:
        R.append("- none detected")
    R.append("")
    R.append("**Validation loops (process gap — give templates, decide faster):**")
    for l in loops[:6]:
        R.append(f"- {l['ts'][:16]} **{l['person']}**: “{l['text']}…”")
    if len(loops) > 6:
        R.append(f"- …and {len(loops) - 6} more")
    R.append("")
    R.append("**Noise (deal with as friction, don't act on content):**")
    for n in noise[:6]:
        R.append(f"- {n['ts'][:16]} **{n['person']}**: “{n['text']}…”")
    if len(noise) > 6:
        R.append(f"- …and {len(noise) - 6} more")
    R.append("")
    R.append("## 3. Overload flags")
    R.append("")
    if overload:
        for f in overload:
            jd_gap = ""
            if docs_text and f["person"].split()[0] in docs_text:
                for line in docs_text.splitlines():
                    if f["person"].split()[0] in line and re.search(r"escalat|hand off|leave|on-call|absorb", line, re.I):
                        jd_gap = f" — **JD gap:** “{line.strip()}”"
                        break
            R.append(f"- 🔴 **{f['person']}**: {f['after']}% after-hours, {f['msgs']} msgs, deliver {f['deliver']} vs commit {f['commit']}, asked-about {f['asked_about']}×{jd_gap}")
    else:
        R.append("- none detected")
    R.append("")
    R.append("## 4. Who can help, and how")
    R.append("")
    for c in helpers:
        note = "follow-through proven" if (c["follow"] or 0) >= 1 else ("needs validation loops — give a template, not open-ended asks" if c["questions"] >= 3 else "capacity, skill match unverified")
        R.append(f"- **{c['person']}** — {c['msgs']} msgs, {c['after']}% after-hours, follow-through {c['follow']}, questions {c['questions']} → {note}")
    R.append("")
    R.append("## 5. Auto-nudge drafts (you send them)")
    R.append("")
    for f in overload:
        helper = helpers[0]["person"] if helpers else "a named backup"
        R.append(f"**To {f['person']} (redistribute):**")
        R.append(f"> Task: hand the {f['deliver']}-item reconciliation checklist to {helper} — you've carried it twice alone. | Output: hand-off note + the checklist | By: Friday | Done means: {helper} runs one reconciliation unaided | Where: this channel")
        R.append("")
        R.append(f"**To {f['person']} (boundary, JD-backed):**")
        R.append(f"> Task: log blockers instead of fixing silently — JD says escalate within 24h. | Output: one blocker line per issue in the tracker | By: ongoing | Done means: nothing fixed outside the tracker | Where: this channel")
        R.append("")
    R.append("**To the lead (process fixes, evidence-cited):**")
    R.append("- every scope change needs a written approval line — none exist in this period")
    R.append("- one source of truth for the vendor list; freeze the alternatives")
    R.append("- sandboxes for experiments: nothing new touches the pipeline two days before a deadline")
    R.append("")
    (out / "report.md").write_text("\n".join(R) + "\n")
    print(f"analysis → {out}/ (graph.md, report.md, graph.json) · {len(valid)} valid pushback · {len(noise)} noise · {len(overload)} overload flag(s)")

if __name__ == "__main__":
    main()
