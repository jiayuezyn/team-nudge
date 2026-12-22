#!/usr/bin/env python3
"""team-nudge assign: pick the owner of a task from an approved owner list.

  assign.py --owner-list owner-list.json --text "can someone do the guest email?"
  assign.py --owner-list owner-list.json --area comms
  assign.py --owner-list owner-list.json --text "..." --volunteer "Wei Jie Tan"
  assign.py ... --task "Thank-you email" --where "slack:C123/1734" --record asks.jsonl

Prints one JSON result. The owner comes from the list, never from a guess:
  assigned      exactly one area matched and it has an owner, or someone volunteered
  needs_owner   no area matched, more than one area matched, the area has no owner,
                or the list is not approved yet; a person decides (one tap)

The owner list (JSON, stdlib only):
  {"approved_by": "Daniel Lim", "approved_at": "2026-12-22", "version": 1,
   "areas": {"comms": {"owner": "Arun Kumar", "backup": "Wei Jie Tan",
                       "keywords": ["poster", "social media", "email"]}}}

--record appends the ask to an append-only JSONL file: a status change is a new
line, never an edit. Stdlib only. Nothing is sent to anyone.
"""
import argparse, json, re, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

MYT = timezone(timedelta(hours=8))


def load_owner_list(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data.get("areas"), dict) or not data["areas"]:
        raise ValueError(f"{path}: needs an 'areas' object with at least one area")
    for key, area in data["areas"].items():
        if not isinstance(area, dict):
            raise ValueError(f"{path}: area '{key}' must be an object")
    return data


def _hits(keyword, text):
    """Whole-word match, case-insensitive, tolerant of a plural s/es ("goodie bags")."""
    words = [re.escape(w) for w in keyword.lower().split()]
    pattern = r"\b" + r"\s+".join(words) + r"(?:s|es)?\b"
    return len(re.findall(pattern, text.lower()))


def classify(owner_list, text):
    """Areas whose keywords appear in the text, ranked by hits (longer keywords count
    more). Returns [(area, score)] best first, zero scores dropped. assign() only
    auto-assigns when exactly one area matches; the ranking orders the candidates."""
    scores = []
    for key, area in owner_list["areas"].items():
        score = sum(_hits(k, text) * len(k.split()) for k in area.get("keywords", []))
        if score:
            scores.append((key, score))
    return sorted(scores, key=lambda kv: -kv[1])


def assign(owner_list, area=None, text=None, volunteer=None):
    """The decision, as a dict. Pure: no files, no clock."""
    version = owner_list.get("version", 1)
    out = {"status": "needs_owner", "area": area, "owner": None, "backup": None,
           "rule": None, "candidates": [], "reason": ""}

    if volunteer:
        # anyone may take a task; recorded as volunteered, not as the list's choice
        if not area and text:
            ranked = classify(owner_list, text)
            area = ranked[0][0] if len(ranked) == 1 else None
        backup = owner_list["areas"].get(area, {}).get("backup") if area else None
        return {**out, "status": "assigned", "area": area, "owner": volunteer, "backup": backup,
                "rule": "volunteered", "reason": f"{volunteer} volunteered"}

    if not owner_list.get("approved_by") or not owner_list.get("approved_at"):
        return {**out, "reason": "the owner list is not approved yet, so nothing is assigned automatically"}

    if area is None:
        if not text:
            return {**out, "reason": "no area and no text to classify"}
        ranked = classify(owner_list, text)
        if not ranked:
            return {**out, "reason": "no area in the owner list matches this request"}
        if len(ranked) > 1:
            # one clear owner only: a request touching two areas may really be two tasks
            names = [k for k, _ in ranked]
            return {**out, "candidates": names,
                    "reason": f"touches more than one area ({', '.join(names)}); maybe two tasks, so a person decides"}
        area = ranked[0][0]

    entry = owner_list["areas"].get(area)
    if entry is None:
        return {**out, "area": area, "reason": f"'{area}' is not an area in the owner list"}
    if not entry.get("owner"):
        return {**out, "area": area, "backup": entry.get("backup"), "reason": f"'{area}' has no owner yet"}
    return {**out, "status": "assigned", "area": area, "owner": entry["owner"], "backup": entry.get("backup"),
            "rule": f"owner-list:v{version}:{area}",
            "reason": f"{entry['owner']} owns {area} per the owner list approved by {owner_list['approved_by']}"}


def record(path, result, task, where, source, by="rule:owner-list", now=None):
    """Append one ask line. Existing lines are never rewritten."""
    p = Path(path)
    lines = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
    ids = {json.loads(l)["id"] for l in lines if l.strip()}
    line = {
        "id": f"ask_{len(ids) + 1:04d}",
        "task": task, "area": result["area"], "owner": result["owner"], "backup": result["backup"],
        "where": where, "source": source, "rule": result["rule"], "status": result["status"],
        "reason": result["reason"],
        "at": (now or datetime.now(MYT)).isoformat(timespec="seconds"),
        "by": "person:" + result["owner"] if result["rule"] == "volunteered" else by,
    }
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(line, ensure_ascii=False) + "\n")
    return line


def main(argv=None):
    ap = argparse.ArgumentParser(prog="assign", description="Pick a task's owner from an approved owner list.")
    ap.add_argument("--owner-list", required=True, help="owner-list.json")
    ap.add_argument("--area", help="the area, if already known (e.g. classified by the agent)")
    ap.add_argument("--text", help="the request in free text; matched against each area's keywords")
    ap.add_argument("--volunteer", help="someone said \"I'll take it\": assign to them")
    ap.add_argument("--task", help="short task title, for --record")
    ap.add_argument("--where", default="", help="where it was asked, e.g. slack:C123/1734850000.0001")
    ap.add_argument("--source", default="manual", help="slack-message, jira, manual …")
    ap.add_argument("--record", help="append the result to this asks.jsonl")
    a = ap.parse_args(argv)
    if not (a.area or a.text or a.volunteer):
        ap.error("give --area, --text or --volunteer")
    try:
        owner_list = load_owner_list(a.owner_list)
    except (OSError, ValueError) as e:
        print(f"assign: {e}", file=sys.stderr)
        return 2
    result = assign(owner_list, area=a.area, text=a.text, volunteer=a.volunteer)
    if a.record:
        result["ask"] = record(a.record, result, a.task or a.text or a.area or "", a.where, a.source)
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
