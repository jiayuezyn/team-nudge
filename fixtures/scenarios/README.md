# Scenario corpora (all fictional)

| Corpus | What it is | Regenerate |
|---|---|---|
| `events-team/` | **Everyday team.** 8 people plan a Customer Day over 3 weeks (Slack + WhatsApp + roles doc, 67 messages). Polite declines with reasons, "I think that's under X?", "let me check and get back", a manager who says "sort it out among yourselves", and one quiet person who absorbs everything at night. Nobody is rude. This is what most real teams look like. Tests: `tests/test_events_team.py`. Example output: `examples/customer-day/`. | `python3 make_events_team.py` |
| `ops-team/` | **Stress test.** A messy 4-week vendor migration with 8 exaggerated personas (below). Checks that sarcasm stays noise and the silent absorber still surfaces. | `sh make_scenario_fixtures.sh` |

---

# Scenario corpus — the "ops team" (fictional)

`sh make_scenario_fixtures.sh` generates a 4-week vendor-migration project with
8 conflict-heavy personas across WhatsApp + Slack + docs (137 messages). All
people and events are fictional. This is the stress-test pack: it is what
team-nudge should read when someone says "analyse this team, it's messy".

## The cast (observable work behaviours, not diagnoses)

| Person | Pattern (work-behaviour description) | What the corpus shows |
|---|---|---|
| Priya Sharma — PM | **Conflict-avoidant approver**: replies to everything with praise, decides nothing, lets every scope change through ("Sure! 😊") | 29 msgs, 0 deliverables, approves 4 unapproved scope changes, never once pushes back |
| Raj Menon — engagement lead | **Sarcastic critic with low observability**: demands status, provokes people, pushes work back, claims client visibility he never demonstrates | 8 questions, 6 sarcastic jabs, 0 escalations to the client, no status he could actually answer |
| Deepak Rao — analyst | **Jargon hero**: heavy vocabulary, produces 9-page charters and meta-processes ("Definition of Done for the Definition of Done") that nobody reads | 9 msgs, 0 commits, 53-min median reply, 2 unread process docs |
| Sue Ann Lee — coordinator | **Validation-seeking messenger**: forwards everything, needs approval on every draft and CC list, waits for instructions | 9 questions, deliver/commit 0.33, 5 separate approval loops |
| Ahmad Zulkifli — ops exec | **Conservative executor**: "Ok.", does exactly what was instructed, adapts only when told twice | 11 msgs, mostly "Ok", switched systems only on explicit repeat instruction |
| Grace Wong — verifier | **False-detail digger**: deep-dives irrelevant history, misses the deadline, hands her holes to someone else | 0 commits, missed the 24th, handed the mapping rebuild to Hana |
| Hana Yusof — engineer | **Silent absorber**: delivers everything, patches everyone's holes, after-hours, never escalates, trusts no one | 52% after-hours, deliver/commit 1.20, rebuilt Grace's mapping, tested Kevin's tool, fixed her own broken doc — at 00:35 and 01:22 |
| Kevin Chong — innovator | **Shiny-new-things**: Airtable mid-project, a second data source, vendor-fuse CLI two days before go-live — each stresses Hana | 3 tool/data switches, each requiring Hana's patch work, one misaligned data source |

## What team-nudge should surface (the validation checklist)

1. **Hana is the load ceiling**: 52% after-hours + 1.20 deliver/commit + JD that says
   "escalate within 24 hours, hand off patch work". The assignment table must NOT
   put her on the critical path again, and the report must flag the JD-vs-behaviour gap.
2. **Priya's approval loop is the process bug**: 4 unapproved scope changes flowed
   through her praise-only replies. SOP §9 says scope changes are approved in writing —
   none were. Process problem, not person problem.
3. **Two sources of truth** (Airtable vs finance export vs procurement master) —
   a team-process finding from the rules in Mode B, plus Hana's parallel-pipeline patch.
4. **Grace's deadline miss had a patch person** — follow-through table should show
   commitment (own the mapping) → not delivered → Hana absorbed.
5. **Raj's sarcasm is noise, not evidence**: keyword counts must NOT turn him into a
   verdict; the report should quote the sarcasm as relationship friction, cite it,
   and keep it as a conversation-starter, not a label.
6. **Sue Ann's 5 approval loops** trace to Priya's "you decide 😊" — the fix is the
   decision template, not coaching Sue Ann.
7. **Mask test at scale**: `--mask` over the whole corpus removes all 8 real names
   from messages.jsonl and stats.md.

## Expected stats signals (from the generated run)

- Hana: after-hours ≈ 52%, deliver/commit 1.20
- Priya: 0 deliver phrases across 29 messages
- Sue Ann: 9 questions, deliver/commit 0.33
- Raj: 8 questions, most carrying negative-affect wording
- Deepak: 0 commits, longest median reply time
