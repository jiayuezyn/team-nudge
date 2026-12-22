"""analyze.py tests on the scenario corpus — asserts the findings the corpus was
designed to produce (see fixtures/scenarios/README.md)."""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCEN = ROOT / "fixtures" / "scenarios"

def ingest(tmp_path):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "ingest.py"),
                        str(SCEN / "ops-team"), "--out", str(tmp_path / "in")],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    a = subprocess.run([sys.executable, str(ROOT / "scripts" / "analyze.py"),
                        str(tmp_path / "in" / "messages.jsonl"), "--stats", str(tmp_path / "in" / "stats.md"),
                        "--docs", str(tmp_path / "in" / "docs"), "--out", str(tmp_path / "out")],
                       capture_output=True, text=True)
    assert a.returncode == 0, a.stderr
    report = (tmp_path / "out" / "report.md").read_text()
    graph = json.loads((tmp_path / "out" / "graph.json").read_text())
    return report, graph

def test_hana_is_flagged_overloaded(tmp_path):
    report, _ = ingest(tmp_path)
    assert "🔴 **Hana Yusof**" in report
    assert "52% after-hours" in report

def test_hana_jd_gap_is_quoted(tmp_path):
    report, _ = ingest(tmp_path)
    assert "JD gap:" in report
    assert "escalat" in report.lower() or "hand off" in report.lower()  # the real role-doc line, quoted

def test_hana_pushback_is_valid_not_noise(tmp_path):
    report, _ = ingest(tmp_path)
    valid = report.split("**Valid pushback")[1].split("**Validation loops")[0]
    noise = report.split("**Noise (")[1].split("## 3.")[0]
    assert "please stop re-architecting" in valid
    assert "can we stabilise first" in valid
    assert "please stop re-architecting" not in noise

def test_raj_sarcasm_is_noise_not_verdict(tmp_path):
    report, _ = ingest(tmp_path)
    noise = report.split("**Noise (")[1].split("## 3.")[0]
    assert "Raj Menon" in noise  # his sarcasm lands in noise, never valid pushback
    assert "…and" in noise  # noise list is capped — corpus has 16+ entries
    assert "Raj Menon" not in report.split("**Valid pushback")[1].split("**Validation loops")[0]

def test_sue_ann_validation_loops_bucket(tmp_path):
    report, _ = ingest(tmp_path)
    loops = report.split("**Validation loops")[1].split("**Noise (")[0]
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

def test_nudges_are_drafts_and_name_helpers(tmp_path):
    report, _ = ingest(tmp_path)
    assert "you send them" in report
    assert "To Hana Yusof (redistribute)" in report
    assert "Ahmad Zulkifli" in report.split("## 5.")[1]  # top helper named in the draft
    assert "log blockers instead of fixing silently" in report  # JD-backed boundary nudge

def test_helper_ranking_prefers_proven_follow_through(tmp_path):
    report, _ = ingest(tmp_path)
    helpers = report.split("## 4. Who can help")[1].split("## 5.")[0]
    assert helpers.index("Ahmad Zulkifli") < helpers.index("Deepak Rao"), \
        "proven follow-through ranks above zero-commit jargon heroes"
