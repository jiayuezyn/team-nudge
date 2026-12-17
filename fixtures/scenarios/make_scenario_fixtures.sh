#!/bin/sh
# Scenario corpus: 4 weeks of a fictional vendor-migration project with 8
# conflict-heavy personas. ALL DATA IS FICTIONAL. Regenerate: sh make_scenario_fixtures.sh
set -e
D=$(cd "$(dirname "$0")" && pwd)
rm -rf "$D/ops-team"
mkdir -p "$D/ops-team/slack/vendor-migration" "$D/ops-team/docs"

# ── Week 1–4 WhatsApp group "Ops Team" ──────────────────────────────
cat > "$D/ops-team/whatsapp-ops.txt" <<'TXT'
06/10/2026, 09:02 - Messages and calls are end-to-end encrypted.
06/10/2026, 09:05 - Priya Sharma: Morning all! 🌟 Kickoff for the vendor portal migration this week. Excited to get everyone's energy on it!
06/10/2026, 09:08 - Raj Menon: Kickoff? We discussed this in March. It is October. But sure, let us have another kickoff.
06/10/2026, 09:09 - Priya Sharma: Haha good point Raj 😅 but a fresh start is good for alignment!
06/10/2026, 09:12 - Kevin Chong: Before we align on the old plan, I've been evaluating alternatives and honestly the legacy tracker is a dead end. I propose we migrate the tracking to Airtable this sprint. Modern, API-first, data-driven.
06/10/2026, 09:14 - Priya Sharma: Ooh interesting! Sure, Kevin can explore that 😊
06/10/2026, 09:15 - Raj Menon: Explore? We have a deliverable on the 24th. But by all means, explore.
06/10/2026, 09:16 - Deepak Rao: To play devil's advocate, we should architect a holistic governance framework before any tactical tooling decision. Otherwise we're just creating synergistic debt.
06/10/2026, 09:18 - Sue Ann Lee: Noted! 🙏 Should I send an email about the framework first? Or a chat? Whatever is best!
06/10/2026, 09:20 - Priya Sharma: Whatever works best Sue Ann! 😊
06/10/2026, 09:31 - Ahmad Zulkifli: Ok.
06/10/2026, 10:00 - Hana Yusof: I've mapped the current vendor data flows. 3 sources, none documented. I'll take the migration prep, mapping doc by Wednesday.
06/10/2026, 10:02 - Raj Menon: Finally, someone speaking in units of work.
06/10/2026, 10:03 - Priya Sharma: Thanks Hana! 🙌 Everyone else, feel free to support Hana!
06/10/2026, 10:04 - Grace Wong: Before I support anything, I need to fully understand the vendor billing history since 2021. There were discrepancies in March 2022 I want to trace first. I don't want to build on wrong foundations.
06/10/2026, 10:06 - Raj Menon: The March 2022 discrepancy was closed. It is in the audit log. Which I have access to. And you do too.
06/10/2026, 10:07 - Grace Wong: Yes but I want to verify it myself thoroughly.
06/10/2026, 10:08 - Priya Sharma: It's great that everyone is so detailed! 😄
09/10/2026, 14:22 - Kevin Chong: Airtable base is up. I've also moved the deadline tracker there. And I wrote a small sync script. Docs incoming (busy week).
09/10/2026, 14:25 - Ahmad Zulkifli: Ok. I will keep using the excel you gave last month?
09/10/2026, 14:26 - Kevin Chong: No Ahmad, Excel is deprecated for this project. Everything in Airtable now.
09/10/2026, 14:27 - Ahmad Zulkifli: Ok.
09/10/2026, 14:30 - Raj Menon: Deprecated. Right. The tracker I built in 2023. Deprecated by one message.
09/10/2026, 14:31 - Priya Sharma: Let's all be flexible! Change is good 😊
09/10/2026, 16:00 - Hana Yusof: heads up, the Airtable sync script writes vendor IDs in a different format than the finance export. I'll normalise tonight.
09/10/2026, 23:48 - Hana Yusof: normalised. also fixed 2 broken references in the mapping doc. it's fine, small things.
13/10/2026, 09:10 - Sue Ann Lee: Team! Per my last message 🙏, please confirm who is doing what for the 24th so I can update the tracker!
13/10/2026, 09:12 - Raj Menon: The tracker. Which one? Airtable, Excel, or the Notion page Kevin deprecated last month?
13/10/2026, 09:13 - Sue Ann Lee: Hmm! Good question! Kevin, which tracker is official? 🙏
13/10/2026, 09:15 - Kevin Chong: Airtable is source of truth. Well — for tracking. The vendor master data is still in the finance export. For now.
13/10/2026, 09:17 - Grace Wong: I'm still on the billing history. There's more context here than people realise.
13/10/2026, 09:18 - Raj Menon: There is always more context, Grace. The 24th does not move though. Funny how deadlines work.
13/10/2026, 09:19 - Priya Sharma: We've got this team! 💪
14/10/2026, 09:00 - Sue Ann Lee: Priya! Drafted the client email about the migration delay risk 🙏 Can you check the wording? And the tone? And whether we should mention the 24th? I don't want to send something wrong!
14/10/2026, 09:02 - Priya Sharma: Looks great Sue Ann! Maybe soften the delay part?
14/10/2026, 09:04 - Sue Ann Lee: Softened! Can you check again? And is "slight adjustment" ok or should it be "timeline refinement"?
14/10/2026, 09:05 - Priya Sharma: Both fine! You decide 😊
14/10/2026, 09:06 - Sue Ann Lee: Ok! One more check — is the CC list right?
14/10/2026, 09:06 - Priya Sharma: Sure! 😊
14/10/2026, 11:00 - Deepak Rao: Sharing a draft "Vendor Migration Governance Charter" — establishes the interoperability principles, the stewardship model and the escalation taxonomy. Please review by EOW. This is foundational for the operating model going forward.
14/10/2026, 11:02 - Ahmad Zulkifli: Ok. Where do I write my daily update then?
14/10/2026, 11:03 - Deepak Rao: The charter defines that, Ahmad. Section 4.2. Communication cadence artefacts.
14/10/2026, 11:04 - Ahmad Zulkifli: Ok.
14/10/2026, 11:05 - Raj Menon: 9 pages. We are migrating a vendor portal, not launching a moon program.
14/10/2026, 20:44 - Hana Yusof: reconciled Kevin's Airtable IDs against finance export again — the normaliser drifts when new vendors are added. patched. maybe document the ID format, Kevin?
16/10/2026, 09:00 - Kevin Chong: Good news! I found a better data source — the vendor master from the procurement system is fresher than the finance export. Switching the pipeline to that. Cleaner, more data-driven.
16/10/2026, 09:02 - Hana Yusof: the procurement master is missing the GST flags that finance includes. If we switch wholesale the reconciliation breaks.
16/10/2026, 09:03 - Kevin Chong: We'll figure that out. Progress over perfection.
16/10/2026, 09:04 - Hana Yusof: ok. I'll keep both pipelines in parallel until the flags are mapped.
16/10/2026, 09:05 - Raj Menon: Two pipelines. For one vendor list. Wonderful.
17/10/2026, 10:30 - Grace Wong: Update: traced the 2022 discrepancy further than the audit log went. It connects to a vendor name change in 2021. This is actually really important for the migration. Also I checked the naming conventions across all 40+ vendor records manually.
17/10/2026, 10:32 - Raj Menon: The migration deadline is in 7 days and you are doing archaeology.
17/10/2026, 10:33 - Priya Sharma: Haha Raj 😅 but Grace is thorough! Grace, maybe timebox the archaeology? 😊
17/10/2026, 10:34 - Grace Wong: I'm almost done with the verification. Just need to check the 2021 contract scans too.
20/10/2026, 09:00 - Sue Ann Lee: Friendly reminder! 🙏 Deliverables for the 24th — please send me your status so I can compile the update! I'll wait for everyone's input before sending anything!
20/10/2026, 09:01 - Priya Sharma: Great initiative Sue Ann!
20/10/2026, 12:00 - Deepak Rao: Quick note — I've revised the Governance Charter v2 to incorporate the stewardship matrix. The escalation taxonomy now has three tiers. Review comments welcome but let's keep it high-level.
20/10/2026, 12:01 - Raj Menon: Who approved a v2 of a document nobody has finished reading once?
20/10/2026, 12:02 - Priya Sharma: It's always good to iterate! 😊
21/10/2026, 00:35 - Hana Yusof: done. dual-pipeline reconciliation is live. both sources now map to a common vendor key. took a while because procurement master uses different casing for 40% of names. also wrote the normaliser tests kevin wanted.
21/10/2026, 00:36 - Hana Yusof: it's fine. it's all fine.
21/10/2026, 09:00 - Ahmad Zulkifli: Ok. My part is done. I sent the forms. Yesterday.
21/10/2026, 09:01 - Priya Sharma: Thank you Ahmad! 🙌
21/10/2026, 09:30 - Grace Wong: I won't make the 24th. My verification found a name mismatch that cascades into the mapping table. Someone needs to rebuild the mapping with the corrected names. I can explain the findings to whoever takes over.
21/10/2026, 09:31 - Raj Menon: "Someone". Bold strategy, Grace. It's your mapping table.
21/10/2026, 09:32 - Priya Sharma: Let's not point fingers! 😊 I'm sure we can figure it out together!
21/10/2026, 09:33 - Hana Yusof: send me your findings tonight, I'll rebuild the mapping before the 24th.
21/10/2026, 09:34 - Raj Menon: Of course she will.
21/10/2026, 09:35 - Priya Sharma: Teamwork! 💪
22/10/2026, 09:15 - Kevin Chong: New idea — instead of the manual mapping doc, let me spin up a small CLI to auto-merge the vendor keys. I'll call it vendor-fuse. It'll save hours. I have the skeleton already.
22/10/2026, 09:17 - Hana Yusof: kevin, the rebuild is 80% done. a new tool now means re-validating everything. please don't.
22/10/2026, 09:18 - Kevin Chong: Just exploring. It won't bite.
22/10/2026, 09:19 - Raj Menon: Exploring. Two days before the deadline. I repeat myself and nobody hears it, which at this point is a skill.
22/10/2026, 11:11 - Sue Ann Lee: Priya 🙏 the client asked if the "slight adjustment" means the 24th moved. What do I say? I don't want to say the wrong thing! Can you check my draft reply?
22/10/2026, 11:12 - Priya Sharma: Say we're on track-ish! 😊
22/10/2026, 11:13 - Sue Ann Lee: "On track-ish"? Can you confirm exactly what to write? I'll paste my draft!
22/10/2026, 11:14 - Priya Sharma: Looks fine! Send it 😊
23/10/2026, 01:22 - Hana Yusof: mapping rebuilt with grace's corrected names. dual-pipeline reconciliation re-run. green. also fixed the airtable sync that kevin's script broke. and updated the docs nobody maintains. ready for the 24th.
23/10/2026, 01:23 - Hana Yusof: no thanks needed.
23/10/2026, 09:00 - Priya Sharma: HANA! 🙌 You're amazing! Thank you!! Team, we are SO ready!
23/10/2026, 09:01 - Raj Menon: Ready because one person did the work of five. But sure. Team.
23/10/2026, 09:02 - Deepak Rao: Before we celebrate — I'd like to capture the lessons learned in the Governance Charter v3. Institutional memory matters. I'm drafting a retro framework with 12 dimensions.
23/10/2026, 09:03 - Ahmad Zulkifli: Ok.
24/10/2026, 11:00 - Sue Ann Lee: Migration email sent! ✅ I attached the tracker, the charter, and the audit log. Priya checked the draft twice 🙏
24/10/2026, 11:01 - Kevin Chong: vendor-fuse v0.1 is pushed btw. It's rough but the future is composable.
24/10/2026, 11:02 - Hana Yusof: seen.
27/10/2026, 09:00 - Priya Sharma: Retro next Monday! 🎉 Bring your energy!
27/10/2026, 09:01 - Raj Menon: I'll bring the timeline of who committed to what and delivered what. I keep receipts.
27/10/2026, 09:02 - Priya Sharma: Great! Data is always welcome 😊
28/10/2026, 09:44 - Grace Wong: Following up on my archaeology — I found 3 more name mismatches in the NEW mapping Hana rebuilt. They're in the procurement source. This proves we need the full verification pass.
28/10/2026, 09:45 - Hana Yusof: those 3 are the ones the dual-pipeline flags and resolves automatically. documented on friday. they're handled.
28/10/2026, 09:46 - Grace Wong: But I verified them manually. It's important to be sure.
28/10/2026, 09:47 - Raj Menon: Be sure faster next time.
29/10/2026, 10:00 - Deepak Rao: The retro framework draft is ready — 12 dimensions including psychological safety indices, synergy mapping and a governance maturity score. Filling it in before Monday would give us a data-driven baseline.
29/10/2026, 10:01 - Sue Ann Lee: Should I send the framework to the team and collect responses? 🙏 I can chase everyone!
29/10/2026, 10:02 - Priya Sharma: Sure! Great teamwork 😊
29/10/2026, 22:50 - Hana Yusof: filled the 12 dimensions. also fixed the procurement casing issue properly this time. normaliser is stable. also documented the ID format kevin never wrote. and tested vendor-fuse — it double-counts vendors with name variants. flagged it in the repo. good night.
30/10/2026, 09:00 - Kevin Chong: vendor-fuse v0.2 — the double-count is now a feature: variant-aware merging with confidence scores.
30/10/2026, 09:01 - Hana Yusof: seen.
30/10/2026, 09:30 - Ahmad Zulkifli: Ok. I moved my daily updates to airtable as kevin said. The excel is closed now.
30/10/2026, 09:31 - Priya Sharma: Wonderful adaptability Ahmad! 🌟
30/10/2026, 09:32 - Raj Menon: Adaptability. That is one word for retraining a man who was perfectly functional before.
TXT

# ── Slack: vendor-migration channel ─────────────────────────────────
cat > "$D/ops-team/slack/users.json" <<'JSON'
[
  {"id": "U01", "real_name": "Priya Sharma"},
  {"id": "U02", "real_name": "Raj Menon"},
  {"id": "U03", "real_name": "Kevin Chong"},
  {"id": "U04", "real_name": "Deepak Rao"},
  {"id": "U05", "real_name": "Sue Ann Lee"},
  {"id": "U06", "real_name": "Ahmad Zulkifli"},
  {"id": "U07", "real_name": "Grace Wong"},
  {"id": "U08", "real_name": "Hana Yusof"}
]
JSON
cat > "$D/ops-team/slack/vendor-migration/vendor-migration.json" <<'JSON'
[
  {"ts": "1764992400.000001", "user": "U02", "text": "Status, anyone? The client asked me what 'on track-ish' means. I had no answer. Because there is no answer."},
  {"ts": "1764996000.000002", "user": "U03", "text": "Vendor-fuse is composable now. Also exploring swapping the normaliser for a rule-engine so it's configurable. Thinking of trying litellm for the matching confidence scores too."},
  {"ts": "1764996100.000003", "user": "U08", "text": "the normaliser is stable and tested. please stop re-architecting it two days before go-live."},
  {"ts": "1764996200.000004", "user": "U04", "text": "To synergise: the rule-engine proposal should go through the Governance Charter's tooling-intake lane. I can draft the intake form."},
  {"ts": "1764996300.000005", "user": "U05", "text": "Should the intake form go by email or chat? 🙏 I don't want to double-send!"},
  {"ts": "1764996400.000006", "user": "U01", "text": "Whatever is easiest for everyone! 😊"},
  {"ts": "1765003200.000007", "user": "U06", "text": "Ok. I did my daily update. In airtable. As instructed."},
  {"ts": "1765003300.000008", "user": "U02", "text": "Fantastic. A daily update about the forms he sent three days ago. Progress."},
  {"ts": "1765010400.000009", "user": "U07", "text": "I compiled the verification matrix for all 40+ vendor records. It's 14 tabs. I think everyone should review it before go-live for completeness."},
  {"ts": "1765010500.000010", "user": "U08", "text": "the dual-pipeline check already validates those rows automatically. reviewing 14 tabs manually before tomorrow will delay go-live."},
  {"ts": "1765010600.000011", "user": "U07", "text": "Manual verification has caught things automation missed though. I'm just being thorough."},
  {"ts": "1765010700.000012", "user": "U08", "text": "it's fine. I'll cross-check your 14 tabs tonight so go-live isn't blocked."},
  {"ts": "1765017000.000013", "user": "U02", "text": "Of course she will. Again. I have stopped being surprised. It is inefficient to be surprised twice."},
  {"ts": "1765020000.000014", "user": "U05", "text": "Priya 🙏 the client replied asking about the GST flags Kevin mentioned! Do I forward it to Hana? Or Kevin? Or both? And should I summarise it first? I've drafted a summary, can you check it before I forward? 🙏"},
  {"ts": "1765020100.000015", "user": "U01", "text": "Forward to Hana! She knows it best 😊"},
  {"ts": "1765020200.000016", "user": "U05", "text": "Forwarded! Also added a summary! Please check the summary is accurate Hana 🙏"},
  {"ts": "1765027000.000017", "user": "U08", "text": "checked. summary is accurate. and I already had the GST mapping done yesterday. it was in the doc."},
  {"ts": "1765027100.000018", "user": "U03", "text": "Great, so the procurement switch is validated end to end. Told you progress over perfection works."},
  {"ts": "1765027200.000019", "user": "U08", "text": "the switch is validated because I built and tested the parallel pipeline while the switch was being decided. that's not progress-over-perfection, that's a safety net."},
  {"ts": "1765027300.000020", "user": "U01", "text": "Both are right! Teamwork! 😊"},
  {"ts": "1765030000.000021", "user": "U04", "text": "One more thing before go-live: I propose a formal Definition of Done for the Definition of Done. Meta, but the taxonomy needs it. Draft by tomorrow."},
  {"ts": "1765030100.000022", "user": "U02", "text": "I am going to pretend I did not read that."},
  {"ts": "1765030200.000023", "user": "U06", "text": "Ok. Where do I put my daily update."},
  {"ts": "1765030300.000024", "user": "U04", "text": "Section 4.2, Ahmad. As per the charter."},
  {"ts": "1765030400.000025", "user": "U06", "text": "Ok."},
  {"ts": "1765035000.000026", "user": "U08", "text": "go-live checklist complete. 31 items verified. dual-pipeline green. airtable synced. docs updated. charter section 4.2 respected. everything is ready. everything is fine."},
  {"ts": "1765035100.000027", "user": "U01", "text": "AMAZING Hana!! 🎉🎈 Confetti for everyone!!"},
  {"ts": "1765035200.000028", "user": "U02", "text": "Confetti. For a migration that one person carried. Sure. Sprinkle away."},
  {"ts": "1765044000.000029", "user": "U03", "text": "Post-go-live idea: let's try wiring vendor-fuse into a local LLM for auto-classification. I want to experiment with agent workflows here. High upside."},
  {"ts": "1765044100.000030", "user": "U08", "text": "we just went live. can we stabilise first. one week. please."},
  {"ts": "1765044200.000031", "user": "U01", "text": "Let's let Kevin explore! Stability can happen in parallel 😊"},
  {"ts": "1765044300.000032", "user": "U08", "text": "sure."},
  {"ts": "1765048000.000033", "user": "U05", "text": "Hana 🙏 the client asks for a go-live report! I drafted one, can you check the numbers? I don't want to send wrong numbers! I've also asked Grace to double-check my draft! 🙏"},
  {"ts": "1765048100.000034", "user": "U07", "text": "I verified the draft. 2 of 14 numbers were rounded differently. Corrected. Also cross-checked against my 14-tab matrix. It is consistent."},
  {"ts": "1765048200.000035", "user": "U08", "text": "numbers confirmed on my side too. sending in 5 mins."},
  {"ts": "1765051000.000036", "user": "U02", "text": "Notice how the report needed three people to check five numbers. Efficient."}
]
JSON

# ── docs: fake SOP + JD ─────────────────────────────────────────────
cat > "$D/ops-team/docs/ops-sop.txt" <<'TXT'
OPS TEAM SOP (v3, 2026-08)
1. Daily updates: every member posts a daily update in the official tracker by 10:00.
2. Coordinator (Sue Ann Lee): compiles the weekly client update. Owner: compile only; content owners confirm their numbers.
3. Engineer (Hana Yusof): owns data pipelines, mapping tables and go-live checklists. Escalation point for data discrepancies.
4. Analyst (Deepak Rao): owns governance documentation and process charters.
5. Innovation (Kevin Chong): may run experiments in a sandbox; production changes require sign-off from Hana.
6. Finance ops (Ahmad Zulkifli): owns form submissions and daily ops entries.
7. Verification (Grace Wong): spot-checks deliverables. Verification is sampling, not full rework.
8. Engagement lead (Raj Menon): client-facing status reporting; receives escalations.
9. PM (Priya Sharma): owns scope and priorities. Approves scope changes in writing.
TXT
cat > "$D/ops-team/docs/hana-jd.txt" <<'TXT'
SENIOR DATA ENGINEER — JOB DESCRIPTION (fictional)
Role: own data pipelines end-to-end, including mapping tables, reconciliation
jobs and go-live checklists. Expected to escalate blockers within 24 hours.
Expected to hand off patch work rather than absorbing it. Annual leave is
protected; on-call rotations are shared across engineers.
TXT
echo "scenario corpus written: $(grep -c ' - ' "$D/ops-team/whatsapp-ops.txt") WA lines, $(python3 -c "import json; print(len(json.load(open('$D/ops-team/slack/vendor-migration/vendor-migration.json'))))") slack msgs, 2 docs"
