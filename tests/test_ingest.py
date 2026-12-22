#!/usr/bin/env python3
"""Tests for ingest.py: WhatsApp / Slack / CSV parsing + --mask. All fixture data is fictional."""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INGEST = ROOT / "skills" / "team-nudge" / "scripts" / "ingest.py"
FIX = ROOT / "fixtures"

def run(args, out):
    out = Path(out)
    r = subprocess.run([sys.executable, str(INGEST), *args, "--out", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    msgs = [json.loads(l) for l in (out / "messages.jsonl").read_text().splitlines() if l.strip()]
    return msgs, out

def test_whatsapp():
    msgs, _ = run([str(FIX / "whatsapp-demo.txt")], "/tmp/tn-wa")
    people = {m["person"] for m in msgs}
    assert people == {"Alice Lim", "Bob Tan", "Carl Ng"}, people
    texts = [m["text"] for m in msgs]
    assert any("pricing slides" in t for t in texts)
    # system rows dropped
    assert not any("end-to-end encrypted" in t for t in texts)
    # multiline continuation glued to the right sender
    assert not any(m["text"].startswith("Alice Lim:") for m in msgs)

def test_slack():
    msgs, _ = run([str(FIX / "slack-demo")], "/tmp/tn-slack")
    assert {m["person"] for m in msgs} == {"Alice Lim", "Bob Tan", "Carl Ng"}
    assert {m["channel"] for m in msgs} == {"general"}
    assert any("sync notes" in m["text"] for m in msgs)

def test_csv():
    msgs, _ = run([str(FIX / "chat-demo.csv")], "/tmp/tn-csv")
    assert [m["person"] for m in msgs] == ["Alice Lim", "Bob Tan", "Bob Tan"]
    assert any("SOP" in m["text"] for m in msgs)

def test_mask():
    msgs, out = run([str(FIX / "whatsapp-demo.txt"), "--mask"], "/tmp/tn-mask")
    assert not any("Alice Lim" in m["text"] for m in msgs), "real names must not survive masking"
    assert all(m["person"].startswith("P") for m in msgs)
    maskmap = json.loads((out / "mask-map.json").read_text())
    assert set(maskmap.values()) == {m["person"] for m in msgs}
    # stats exist and contain no real names either
    stats = (out / "stats.md").read_text()
    assert "Alice" not in stats and "Bob" not in stats

def test_alias():
    msgs, _ = run([str(FIX / "whatsapp-demo.txt"), "--alias", "Bob Tan=B"], "/tmp/tn-alias")
    people = {m["person"] for m in msgs}
    assert "B" in people and "Bob Tan" not in people
