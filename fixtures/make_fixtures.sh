#!/bin/sh
# generates the made-up test exports (all fictional people, nothing real)
set -e
D=$(cd "$(dirname "$0")" && pwd)

cat > "$D/whatsapp-demo.txt" <<'TXT'
12/10/2026, 09:15 - Messages and calls are end-to-end encrypted.
12/10/2026, 09:20 - Alice Lim: Morning team! The vendor deck is due Friday.
12/10/2026, 09:21 - Alice Lim: Bob Tan, can you own the pricing slides?
12/10/2026, 09:22 - Bob Tan: Will do, draft by Thursday.
12/10/2026, 10:05 - Carl Ng: Alice, the invoice from Acme still shows the old total.
12/10/2026, 10:06 - Alice Lim: Bob can you check the invoice numbers too?
12/10/2026, 10:07 - Bob Tan: Noted, will verify against the PO.
13/10/2026, 08:55 - Bob Tan: Done, sent the corrected deck to Alice.
13/10/2026, 11:30 - Carl Ng: <Media omitted>
13/10/2026, 11:31 - Carl Ng: How do I open the shared tracker?
12/10/2026, 12:00 - Alice Lim: It's in the pinned message, steps 1-3.
TXT

mkdir -p "$D/slack-demo"
cat > "$D/slack-demo/users.json" <<'JSON'
[
  {"id": "U1", "real_name": "Alice Lim"},
  {"id": "U2", "real_name": "Bob Tan"},
  {"id": "U3", "real_name": "Carl Ng"}
]
JSON
mkdir -p "$D/slack-demo/general"
cat > "$D/slack-demo/general/general.json" <<'JSON'
[
  {"ts": "1760346000.000100", "user": "U1", "text": "Reminder: weekly sync notes due end of day."},
  {"ts": "1760346600.000200", "user": "U2", "text": "Noted, will post mine by 5pm."},
  {"ts": "1760350200.000300", "user": "U3", "text": "Done, uploaded to the drive."},
  {"ts": "1760400000.000400", "user": "U2", "text": "Sent the sync notes."}
]
JSON

cat > "$D/chat-demo.csv" <<'CSV'
time,person,text
2026-10-14 09:00,Alice Lim,Can you review the SOP draft?
2026-10-14 09:30,Bob Tan,On it, feedback by tomorrow.
2026-10-15 10:00,Bob Tan,Done, comments are in the doc.
CSV
echo "fixtures generated"
