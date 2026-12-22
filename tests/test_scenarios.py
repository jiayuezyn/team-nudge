"""Scenario corpus tests: 4-week ops-team pack, 8 conflict personas.
Asserts what fixtures/scenarios/README.md says team-nudge should surface."""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCEN = ROOT / "fixtures" / "scenarios"

def ingest(out, extra=()):
    r = subprocess.run([sys.executable, str(ROOT / "skills" / "team-nudge" / "scripts" / "ingest.py"),
                        str(SCEN / "ops-team"), "--out", str(out), *extra],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    msgs = [json.loads(l) for l in (Path(out) / "messages.jsonl").read_text().splitlines() if l.strip()]
    stats = (Path(out) / "stats.md").read_text()
    return msgs, stats

def stat_row(stats, person):
    for line in stats.splitlines():
        if f"| {person} |" in line:
            return [c.strip() for c in line.strip("|").split("|")]
    raise AssertionError(f"no stats row for {person}")

def test_all_eight_personas_ingested(tmp_path):
    msgs, stats = ingest(tmp_path)
    people = {m["person"] for m in msgs}
    assert people == {"Priya Sharma", "Raj Menon", "Kevin Chong", "Deepak Rao",
                      "Sue Ann Lee", "Ahmad Zulkifli", "Grace Wong", "Hana Yusof"}
    assert len(msgs) > 120, f"corpus shrank: {len(msgs)}"

def test_both_channels_and_docs(tmp_path):
    msgs, stats = ingest(tmp_path)
    assert {"whatsapp-ops", "vendor-migration"} <= {m["channel"] for m in msgs}
    docs_text = "".join(f.read_text() for f in (tmp_path / "docs").iterdir())
    assert "OPS TEAM SOP" in docs_text

def test_hana_is_the_load_ceiling(tmp_path):
    _, stats = ingest(tmp_path)
    row = stat_row(stats, "Hana Yusof")
    after_hours = int(row[9].rstrip("%"))
    assert after_hours >= 40, f"Hana's after-hours should flag the silent absorber (got {after_hours}%)"

def test_priya_delivers_nothing(tmp_path):
    _, stats = ingest(tmp_path)
    row = stat_row(stats, "Priya Sharma")
    assert int(row[1]) >= 15, "Priya talks a lot"
    assert int(row[6]) == 0, "Priya should have zero deliver phrases (praise-only approver)"

def test_sue_ann_validation_loops(tmp_path):
    _, stats = ingest(tmp_path)
    row = stat_row(stats, "Sue Ann Lee")
    assert int(row[8]) >= 5, "Sue Ann's question count should surface the approval loops"

def test_raj_sarcasm_is_noise_not_verdict(tmp_path):
    msgs, stats = ingest(tmp_path)
    row = stat_row(stats, "Raj Menon")
    assert int(row[8]) >= 5  # his questions show up as counts
    # the stats header must frame counts as non-judgements
    assert "not judgements" in stats

def test_grace_zero_commits(tmp_path):
    _, stats = ingest(tmp_path)
    row = stat_row(stats, "Grace Wong")
    assert row[5] == "0", "Grace commits nothing in the corpus (commit/deliver gap)"

def test_mask_removes_lowercase_quoted_names(tmp_path):
    # found in the real output: "grace's corrected names", "kevin's script" —
    # quoted lowercase first names survived the old case-sensitive mask
    out = tmp_path / "masked"
    msgs, _ = ingest(out, extra=["--mask"])
    blob = json.dumps(msgs)
    assert "grace's" not in blob and "kevin's" not in blob
    assert "P3's corrected names" in blob  # replaced with the masked id, readable


def test_mask_removes_all_eight_names(tmp_path):
    msgs, stats = ingest(tmp_path / "masked", extra=["--mask"])
    real = ["Priya Sharma", "Raj Menon", "Kevin Chong", "Deepak Rao",
            "Sue Ann Lee", "Ahmad Zulkifli", "Grace Wong", "Hana Yusof"]
    blob = json.dumps(msgs) + stats
    for name in real:
        for token in name.split():
            assert token not in blob, f"{token} survived masking"
    maskmap = json.loads((tmp_path / "masked" / "mask-map.json").read_text())
    assert len(maskmap) == 8
