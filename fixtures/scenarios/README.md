# Scenario corpora (all fictional)

| Corpus | What it is | Regenerate |
|---|---|---|
| `events-team/` | **Everyday team.** 8 people plan a Customer Day over 3 weeks (Slack + WhatsApp + roles doc, 67 messages). Polite declines with reasons, "I think that's under X?", "let me check and get back", a manager who says "sort it out among yourselves", and one quiet person who absorbs everything at night. Nobody is rude. This is what most real teams look like. Tests: `tests/test_events_team.py`. Example output: `examples/customer-day/`. | `python3 make_events_team.py` |
| `ops-team/` | **Stress test.** A messy 4-week vendor migration with 8 exaggerated behaviours (below). Checks that sarcasm stays out of the "act on it" list and that the person carrying too much still surfaces. | `sh make_scenario_fixtures.sh` |

---

# Scenario corpus — the "ops team" (fictional)

`sh make_scenario_fixtures.sh` generates a 4-week vendor-migration project with
8 fictional people across WhatsApp + Slack + docs (137 messages). The behaviours are
exaggerated on purpose: it is the stress test for "analyse this team, it's messy".

## The cast (what each person does in the chats — behaviours, not labels)

| Person | What they do in the chats | What the corpus shows |
|---|---|---|
| Priya Sharma — PM | Replies warmly to everything and approves every change without deciding between options ("Sure! 😊") | 29 msgs, 0 deliverables, 4 scope changes approved without a written decision |
| Raj Menon — engagement lead | Asks for status often, mostly in sarcastic remarks, and doesn't escalate to the client | 8 questions, 6 sarcastic remarks, 0 client escalations |
| Deepak Rao — analyst | Writes long process documents and frameworks; no task commitments in the chats | 9 msgs, 0 commitments, 53-min median reply, 2 docs with no replies |
| Sue Ann Lee — coordinator | Checks every draft and CC list with Priya before sending | 9 questions, 1 in 3 commitments confirmed delivered, 5 approval loops |
| Ahmad Zulkifli — ops exec | Replies "Ok." and does exactly what was asked; changes tools only when told twice | 11 msgs, mostly "Ok" |
| Grace Wong — verifier | Researches past billing history in depth before starting; the mapping task passed to Hana | 0 commitments, missed the 24th, mapping rebuilt by Hana |
| Hana Yusof — engineer | Delivers, fixes other people's issues late at night, doesn't escalate | 52% outside working hours, rebuilt the mapping, tested Kevin's tool — at 00:35 and 01:22 |
| Kevin Chong — innovator | Introduces new tools and data sources mid-project | 3 tool/data switches, each needing a fix from Hana |

## What team-nudge should surface (the validation checklist)

1. **Hana is carrying too much**: 52% outside working hours, and the role doc says
   "escalate within 24 hours, hand off patch work". Suggestions must not put Hana on
   the critical path again, and the report must quote the role-doc line.
2. **Priya's approvals are a process gap**: 4 scope changes went through without a
   written decision, though SOP §9 asks for one. Process problem, not person problem.
3. **Two sources of truth** (Airtable vs finance export vs procurement master): a
   team-process finding, plus Hana's workaround.
4. **Grace's missed deadline was absorbed by Hana**: commitment → not delivered →
   Hana rebuilt it.
5. **Raj's sarcasm is frustration, not evidence**: it lands in the "frustration" bucket,
   quoted as something to talk about in person, never as a judgement of Raj.
6. **Sue Ann's 5 approval loops** trace back to Priya's "you decide 😊". The fix is a
   decision template, not coaching Sue Ann.
7. **Mask test at scale**: `--mask` over the whole corpus removes all 8 names from
   messages.jsonl and stats.md.

## Expected stats signals (from the generated run)

- Hana: after-hours ≈ 52%, deliver/commit 1.20
- Priya: 0 deliver phrases across 29 messages
- Sue Ann: 9 questions, deliver/commit 0.33
- Raj: 8 questions, most phrased sarcastically
- Deepak: 0 commits, longest median reply time
