"""events-team corpus: an ordinary, polite team. Asserts team-nudge reads everyday
pushback correctly — reasons are information, deflections are owner questions,
"let me check" is tracked until it comes back, and nothing is scored as noise."""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "fixtures" / "scenarios" / "events-team"

def run(tmp_path):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "ingest.py"), str(CORPUS), "--out", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    a = subprocess.run([sys.executable, str(ROOT / "scripts" / "analyze.py"), str(tmp_path / "messages.jsonl"),
                        "--docs", str(tmp_path / "docs"), "--out", str(tmp_path), "--me", "Mei Ling Tan"],
                       capture_output=True, text=True)
    assert a.returncode == 0, a.stderr
    return (tmp_path / "report.md").read_text()

def section(report, start, end):
    return report.split(start)[1].split(end)[0]

def test_reasoned_pushback_is_valid(tmp_path):
    valid = section(run(tmp_path), "**Valid pushback", "**Declined without")
    assert "Farid Hassan** · declined with a reason" in valid
    assert valid.count("Nurul Izzah** · constraint") == 3  # deposit x2 + RM800 over budget
    assert "Arun Kumar" not in valid  # "tied up, will revert" is a deferral, not a reasoned decline

def test_deflection_checked_against_role_doc(tmp_path):
    owners = section(run(tmp_path), "**Owner questions", "**\"Let me check")
    venue = next(l for l in owners.splitlines() if "venue contract" in l)
    assert "role doc also lists *contract, venue*" in venue
    posters = next(l for l in owners.splitlines() if "we only do the posters" in l)
    assert "role doc" not in posters  # describing your own job correctly is not flagged

def test_loops_close_only_on_the_same_topic(tmp_path):
    loops = section(run(tmp_path), "did it come back?**", "**Decisions handed back")
    line = lambda needle: next(l for l in loops.splitlines() if needle in l)
    assert "still open" in line("on the registration form")  # Siti built the form; Arun never came back on it
    assert "closed after" in line("poster timeline")         # posters delivered
    assert "still open" in line("run sheet tonight")

def test_manager_punt_and_overload(tmp_path):
    report = run(tmp_path)
    assert "sort it out among yourselves" in section(report, "**Decisions handed back", "## 3.")
    assert "🔴 **Siti Aminah**" in report and "Escalate to the coordinator" in report
    assert "To Arun Kumar (close the loop)" in report

def test_drafts_are_data_driven_and_me_is_not_scored(tmp_path):
    report = run(tmp_path)
    for leftover in ("reconciliation", "vendor list", "pipeline", "scope change"):
        assert leftover not in report, f"hardcoded text from another corpus: {leftover}"
    assert "**Mei Ling Tan**" not in section(report, "## 4.", "## 5.")
    assert "Noise (sarcasm" not in report  # a polite team produces no noise bucket
