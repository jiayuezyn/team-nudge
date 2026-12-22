"""analyze.py tests on the scenario corpus — asserts the findings the corpus was
designed to produce (see fixtures/scenarios/README.md)."""
import json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCEN = ROOT / "fixtures" / "scenarios"

def ingest(tmp_path):
    r = subprocess.run([sys.executable, str(ROOT / "skills" / "team-nudge" / "scripts" / "ingest.py"),
                        str(SCEN / "ops-team"), "--out", str(tmp_path / "in")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    a = subprocess.run([sys.executable, str(ROOT / "skills" / "team-nudge" / "scripts" / "analyze.py"),
                        str(tmp_path / "in" / "messages.jsonl"), "--stats", str(tmp_path / "in" / "stats.md"),
                        "--docs", str(tmp_path / "in" / "docs"), "--out", str(tmp_path / "out")],
                       capture_output=True, text=True)
    assert a.returncode == 0, a.stderr
    report = (tmp_path / "out" / "report.md").read_text()
    graph = json.loads((tmp_path / "out" / "graph.json").read_text())
    return report, graph

VALID = "**Concerns with a good reason"
LOOPS = "**Asked for approval many times"
NOISE = "**Frustration (sarcastic remarks)"

def sec(report, start, end):
    return report.split(start)[1].split(end)[0]

def test_hana_is_flagged_overloaded(tmp_path):
    report, _ = ingest(tmp_path)
    assert "**Hana Yusof is carrying a lot.**" in report
    assert "52% of their messages were sent outside working hours" in report
    assert "Take something off Hana's plate" in sec(report, "## Start here", "## Messages")

def test_hana_jd_gap_is_quoted(tmp_path):
    report, _ = ingest(tmp_path)
    load = sec(report, "## Who is carrying a lot", "## Small changes")
    assert "Their role guide says" in load
    assert "escalat" in load.lower() or "hand off" in load.lower()  # the real role-doc line, quoted

def test_hana_pushback_is_valid_not_noise(tmp_path):
    report, _ = ingest(tmp_path)
    valid = sec(report, VALID, "\n\n")
    noise = sec(report, NOISE, "## Who is carrying")
    assert "please stop re-architecting" in valid
    assert "can we stabilise first" in valid
    assert "please stop re-architecting" not in noise

def test_raj_sarcasm_is_noise_not_verdict(tmp_path):
    report, _ = ingest(tmp_path)
    noise = sec(report, NOISE, "## Who is carrying")
    assert "Raj Menon" in noise  # his sarcasm lands in frustration, never in valid concerns
    assert "…and" in noise  # list is capped — corpus has 16+ entries
    assert "Raj Menon" not in sec(report, VALID, "\n\n")

def test_sue_ann_validation_loops_bucket(tmp_path):
    report, _ = ingest(tmp_path)
    loops = sec(report, LOOPS, NOISE)
    assert loops.count("Sue Ann Lee") >= 5
    assert "check the wording" in loops

def test_patch_dependency_edges(tmp_path):
    _, graph = ingest(tmp_path)
    edges = {(e["from"], e["to"]): e for e in graph["edges"]}
    # Kevin breaks it → Hana patches it (reply edge + patch signal)
    kh = edges.get(("Kevin Chong", "Hana Yusof"), {})
    assert kh.get("reply", 0) >= 2
    # Grace's problems flow to Hana
    gh = edges.get(("Grace Wong", "Hana Yusof"), {})
    assert gh.get("reply", 0) >= 2

def test_messages_are_drafts_and_name_a_helper(tmp_path):
    report, _ = ingest(tmp_path)
    msgs = sec(report, "## Messages you can send", "## What people said")
    assert "nothing has been sent" in report
    assert "To Hana Yusof (lighten the load)" in msgs
    assert "Could you pass the procurement casing issue over to Ahmad?" in msgs  # a real item, to the top proven helper
    assert "To Ahmad Zulkifli (heads-up)" in msgs
    assert "pick one thing" not in msgs
    assert "eat into your evening" in msgs  # the boundary, said kindly

def test_messages_never_quote_stats_or_blame(tmp_path):
    report, _ = ingest(tmp_path)
    msgs = sec(report, "## Messages you can send", "## What people said")
    quoted = "\n".join(l for l in msgs.splitlines() if l.startswith(">"))
    assert not re.search(r"\d+%|after.hours|role (doc|guide)|JD|silently|failed|missed|you never|you didn'?t", quoted, re.I), quoted
    for line in quoted.splitlines():
        if line.startswith("> Hi "):
            assert re.search(r"thank|no problem|could you help|circling back", line, re.I), line  # warm opener

def test_helper_ranking_prefers_proven_follow_through(tmp_path):
    report, _ = ingest(tmp_path)
    helpers = sec(report, "## Who is carrying a lot", "## Small changes")
    assert helpers.index("Ahmad Zulkifli") < helpers.index("Deepak Rao"), \
        "proven follow-through ranks above people with no commitments in the chats"
