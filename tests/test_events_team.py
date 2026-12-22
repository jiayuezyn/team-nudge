"""events-team corpus: an ordinary, polite team. Asserts team-nudge reads everyday
pushback correctly — reasons are information, deflections are owner questions,
"let me check" is tracked until it comes back, and nothing is scored as noise."""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "fixtures" / "scenarios" / "events-team"

def run(tmp_path):
    r = subprocess.run([sys.executable, str(ROOT / "skills" / "team-nudge" / "scripts" / "ingest.py"), str(CORPUS), "--out", str(tmp_path)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    a = subprocess.run([sys.executable, str(ROOT / "skills" / "team-nudge" / "scripts" / "analyze.py"), str(tmp_path / "messages.jsonl"),
                        "--docs", str(tmp_path / "docs"), "--out", str(tmp_path), "--me", "Mei Ling Tan"],
                       capture_output=True, text=True)
    assert a.returncode == 0, a.stderr
    return (tmp_path / "report.md").read_text()

def section(report, start, end):
    return report.split(start)[1].split(end)[0]

def test_reasoned_pushback_is_valid(tmp_path):
    valid = section(run(tmp_path), "**Concerns with a good reason", "**Not sure whose job")
    assert "Farid Hassan** *(busy, with a reason)*" in valid
    assert valid.count("Nurul Izzah** *(cost or deadline warning)*") == 3  # deposit x2 + RM800 over budget
    assert "Arun Kumar" not in valid  # "tied up, will revert" is a deferral, not a reasoned decline

def test_deflection_checked_against_role_doc(tmp_path):
    owners = section(run(tmp_path), "**Not sure whose job", "**Said they'd check")
    venue = next(l for l in owners.splitlines() if "venue contract" in l)
    assert "role guide also mentions contract, venue" in venue
    posters = next(l for l in owners.splitlines() if "we only do the posters" in l)
    assert "role guide" not in posters  # describing your own job correctly is not flagged

def test_loops_close_only_on_the_same_topic(tmp_path):
    loops = section(run(tmp_path), "get back — did they?**", "**Said no without")
    line = lambda needle: next(l for l in loops.splitlines() if needle in l)
    assert "not yet" in line("on the registration form")  # Siti built the form; Arun never came back on it
    assert "came back after" in line("poster timeline")         # posters delivered
    assert "not yet" in line("run sheet tonight")

def test_manager_punt_and_overload(tmp_path):
    report = run(tmp_path)
    assert "sort it out among yourselves" in section(report, "**Decisions passed back", "## Who is carrying")
    assert "**Siti Aminah is carrying a lot.**" in report and "Escalate to the coordinator" in report
    assert "To Daniel Lim (one quick decision)" in report

def test_one_friendly_follow_up_per_person(tmp_path):
    msgs = section(run(tmp_path), "## Messages you can send", "## What people said")
    assert msgs.count("To Arun Kumar (friendly follow-up)") == 1
    assert "circling back on the registration form and the run sheet" in msgs
    assert "Hi Wei," not in msgs  # three-word Chinese name: never shortened to 'Wei'
    assert "Hi Jessica, no problem at all" in msgs

def test_handoff_names_the_thing_and_the_person(tmp_path):
    msgs = section(run(tmp_path), "## Messages you can send", "## What people said")
    # Siti took on the goodie bags; the roles doc puts merchandise under procurement (Jessica)
    assert "Could you pass the goodie bags over to Jessica? It's usually Jessica's area anyway." in msgs
    assert "Hi Jessica, Siti will pass you the goodie bags" in msgs
    assert "pick one thing" not in msgs and "one item" not in msgs

def test_drafts_are_data_driven_and_me_is_not_scored(tmp_path):
    report = run(tmp_path)
    for leftover in ("reconciliation", "vendor list", "pipeline", "scope change"):
        assert leftover not in report, f"hardcoded text from another corpus: {leftover}"
    assert "**Mei Ling Tan**" not in section(report, "## Who is carrying", "## Small changes")
    assert "Frustration (sarcastic" not in report  # a polite team produces no frustration bucket
