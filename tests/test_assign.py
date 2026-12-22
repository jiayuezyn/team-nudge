"""assign.py: the owner comes from the approved owner list, never from a guess.
One clear area → assigned. Anything unclear → needs_owner, and a person decides."""
import json, subprocess, sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skills" / "team-nudge" / "scripts"))
import assign as A  # noqa: E402

LIST_PATH = ROOT / "examples" / "customer-day" / "owner-list.json"
SCRIPT = ROOT / "skills" / "team-nudge" / "scripts" / "assign.py"


def owner_list(**over):
    data = json.loads(LIST_PATH.read_text())
    data.update(over)
    return data


def test_one_clear_area_is_assigned_with_the_rule():
    r = A.assign(owner_list(), text="can someone do the thank-you email to guests?")
    assert (r["status"], r["owner"], r["backup"]) == ("assigned", "Arun Kumar", "Wei Jie Tan")
    assert r["rule"] == "owner-list:v1:comms"
    assert "approved by Daniel Lim" in r["reason"]


def test_plural_and_multi_word_keywords_match():
    r = A.assign(owner_list(), text="who has the goodie bags now?")
    assert (r["status"], r["owner"]) == ("assigned", "Jessica Ong")
    r = A.assign(owner_list(), text="the registration form is broken")
    assert (r["status"], r["area"]) == ("assigned", "forms_av")


def test_two_areas_go_to_a_person_with_both_candidates():
    r = A.assign(owner_list(), text="need someone for the goodie bags and the deposit")
    assert r["status"] == "needs_owner" and r["owner"] is None
    assert r["candidates"] == ["contracts", "payments"]  # ranked: 'goodie bag' outweighs 'deposit'
    assert "maybe two tasks" in r["reason"]


def test_no_match_goes_to_a_person():
    r = A.assign(owner_list(), text="can someone water the plants?")
    assert r["status"] == "needs_owner" and r["candidates"] == []


def test_area_given_by_the_agent_skips_keywords():
    r = A.assign(owner_list(), area="payments")
    assert (r["status"], r["owner"], r["rule"]) == ("assigned", "Nurul Izzah", "owner-list:v1:payments")
    r = A.assign(owner_list(), area="catering")
    assert r["status"] == "needs_owner" and "not an area" in r["reason"]


def test_unapproved_list_never_auto_assigns():
    r = A.assign(owner_list(approved_by=None), text="book the venue")
    assert r["status"] == "needs_owner" and "not approved" in r["reason"]


def test_area_without_owner_goes_to_a_person():
    data = owner_list()
    data["areas"]["comms"]["owner"] = ""
    r = A.assign(data, area="comms")
    assert r["status"] == "needs_owner" and r["backup"] == "Wei Jie Tan"


def test_volunteer_is_accepted_even_off_list_and_even_unapproved():
    r = A.assign(owner_list(approved_by=None), text="the feedback survey", volunteer="Farid Hassan")
    assert (r["status"], r["owner"], r["rule"], r["area"]) == ("assigned", "Farid Hassan", "volunteered", "forms_av")


def test_record_appends_and_never_rewrites(tmp_path):
    log = tmp_path / "asks.jsonl"
    t = datetime(2026, 12, 22, 10, 0)
    first = A.record(log, A.assign(owner_list(), area="comms"), "Thank-you email", "slack:C1/1", "slack-message", now=t)
    before = log.read_text()
    second = A.record(log, A.assign(owner_list(), text="water the plants"), "Plants", "", "manual", now=t)
    assert log.read_text().startswith(before)  # the first line is untouched
    assert (first["id"], second["id"]) == ("ask_0001", "ask_0002")
    assert first["by"] == "rule:owner-list" and second["status"] == "needs_owner"
    vol = A.record(log, A.assign(owner_list(), area="comms", volunteer="Siti Aminah"), "x", "", "manual", now=t)
    assert vol["by"] == "person:Siti Aminah" and vol["rule"] == "volunteered"


def test_cli_end_to_end(tmp_path):
    log = tmp_path / "asks.jsonl"
    r = subprocess.run([sys.executable, str(SCRIPT), "--owner-list", str(LIST_PATH),
                        "--text", "who's booking next year's venue?", "--task", "Book venue",
                        "--record", str(log)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    assert out["owner"] == "Jessica Ong" and out["ask"]["id"] == "ask_0001"
    assert json.loads(log.read_text())["task"] == "Book venue"


def test_cli_rejects_a_broken_list(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text('{"approved_by": "x"}')
    r = subprocess.run([sys.executable, str(SCRIPT), "--owner-list", str(bad), "--area", "comms"],
                       capture_output=True, text=True)
    assert r.returncode == 2 and "areas" in r.stderr
