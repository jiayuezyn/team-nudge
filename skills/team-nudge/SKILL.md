---
name: team-nudge
description: Clear asks and autonomy levels for getting work done through a team — task-assignment
  suggestions drafted from evidence (chat exports, docs), never sent automatically. Reads what the user provides — WhatsApp/Slack/Teams chat exports, CSV chat logs, PDFs, Word docs, job descriptions, SOPs, handover notes — works out each person's actual job scope, work patterns and autonomy level from evidence, then suggests who should take each task and drafts the ask. Never sends anything. Use when the user says "who should do this", "assign these tasks", "analyse my team chat", "who is overloaded", "draft the ask", "chase this", "team-nudge", or vents about a team not doing their part. Also maps each person's real process flow and writes a process + soft/hard skills report ("map how everyone works", "what are their problems", "skills gaps").
---

# team-nudge

Why: a lead (often a peer without the title) spends more time deciding who can take a task, and how to ask, than doing the work. The evidence is already in the chats and documents. This skill reads it, turns it into a short profile per person, and proposes assignments with ready-to-send asks. **The user decides and sends; the skill only suggests.**

## Boundaries (apply every time)

- **Work behaviour only.** Delivery, response time, task types handled, follow-through, questions asked, load, hours. Never infer or comment on personality disorders, mental or physical health, pregnancy, family, religion, race, age, gender, politics or private life, even if the chats mention them.
- **Evidence or nothing.** Every claim about a person cites at least one message (date + short quote) or document line. No citation → drop the claim or mark it "guess".
- **One-sided data.** Chats show what was written, not what was done offline. Say so in every report. Prefer "in these chats, X did not confirm delivery" over "X does not deliver".
- **Suggestions, not verdicts.** No ranking people, no "low performer" labels, no covert tactics, no playing people against each other.
- **Private.** Outputs stay in `~/.team-nudge/` (or a folder the user names). Never paste chat content into Slack, email, tickets or public repos. Offer `--mask` (names → P1..Pn) when the user wants an extra layer.

## Steps

### 1. Intake (one message)
Ask only what is missing: the files, the task list (or "suggest from the chats"), and who the user is in the chats. Default everything else.

### 2. Ingest
```bash
python3 ~/.claude/skills/team-nudge/scripts/ingest.py <files or folders> [--out DIR] [--mask] [--mdy] [--alias "Full Name=Short"]
```
Handles WhatsApp `.txt` exports, Slack export folders/JSON, CSV chat logs (`time,person,text`), and documents (`.pdf` via pdftotext, `.docx`, `.txt`, `.md`). Writes `messages.jsonl`, `stats.md`, `docs/*.txt`. Default date order is day/month (Malaysia); pass `--mdy` for US exports. Use `--alias` to merge one person's different display names.

Images, voice notes and screenshots are not read by the script; open them directly if they matter.

### 3. Read
- `docs/`: official scope — job descriptions, SOPs, org charts, handovers.
- `stats.md`: the numbers are keyword counts. Use them to decide **where to look**, never as conclusions.
- `messages.jsonl`: read the threads behind each number. Large files → read by person or by channel with `grep`.

### 4. Profile each person
| Field | Content |
|---|---|
| Official scope | from documents, quoted |
| Actual scope | task types they really handled in the chats, with dates |
| Gaps | official but never seen / seen but not official |
| Follow-through | commitments → confirmed deliveries, with examples both ways |
| Working style | written vs verbal asks, needs step-by-step vs goal-only, response window |
| Load | message volume, parallel threads, after-hours share |
| Autonomy level | 1–5 on the ladder below, with the evidence |
| Best-fit task types | and poor-fit types, each with a reason |

If a profile store exists at `~/.team-nudge/roster.yml`, read it first and update it afterwards (keep the evidence lines short; append, don't overwrite history).

### 5. Suggest assignments
For each task:
| Task | Suggested owner | Backup | Fit reason (evidence) | Autonomy level to use | Risk + mitigation |

Rules: nobody who has repeatedly missed similar tasks sits on the user's critical path without a backup and an early internal deadline. Spread load — flag anyone already overloaded. If no one fits, say so and suggest splitting the task or escalating.

### 6. Draft the asks (user sends)
One message per person, in the language and tone they use in the chats:

> **Task:** … | **Output:** one file / one tick / one reply | **By:** day + time | **Done means:** 3 short lines | **Where:** this channel

Add the autonomy line that matches their level (e.g. level 3: "Do it and tell me after"). For a missed deadline: one nudge, then a one-line, factual note to the manager — never cover silently.

### 7. Analyse + report
```bash
python3 scripts/analyze.py <run-dir>/messages.jsonl --stats <run-dir>/stats.md --docs <run-dir>/docs --out <run-dir> --me "<user's name in the chats>"
```
Produces the relationship-node graph (`graph.md`, mermaid), the pushback table
(**valid** — reason or constraint cited, act on it · **owner questions** — "I think that's
under X?", checked against the role doc · **open loops** — "let me check" that never came
back on the same topic · **decisions handed back** — needs a mandate · **validation loops** —
a process gap, fix the template · **noise** — sarcasm only, friction not verdict), **overload flags with the
JD gap quoted** from the docs, a **who-can-help matrix** ranked by proven
follow-through, and **auto-nudge drafts** (Task / Output / By / Done means / Where).
Then write `report.md` additions: assignment table, drafts, and a "Data limits" line.
In chat: graph, pushback table, assignments and drafts only.

## Mode B — process and skills report

Use when the user asks "how does everyone actually work", "map the process", "what are their problems", "soft skills / hard skills", or wants a team review. Run steps 1–4 first, then:

### B1. Reconstruct each person's process flow
From the timestamps and threads, rebuild how each recurring task really flows: trigger → steps → hand-offs → output → who checks. Mark each step **seen** (cited message) or **assumed**. Draw it as a Mermaid flowchart per person, then one team swimlane showing the hand-offs between people.

### B2. Find the problems — process first, people second
| Level | Look for |
|---|---|
| Team process | loops (same question asked again), missing owner, hand-off with no "done" signal, two sources of truth, work done outside the shared system, approvals that wait on one person |
| Individual | where the flow stalls at this person: late or missing confirmations, rework, repeated questions on documented steps |

Always ask "would anyone in this seat struggle here?" A problem the process causes is a process problem, not a person problem. Say which it is.

### B3. Skills per person (evidence-cited)
| | Strengths (evidence) | Gaps (evidence) | One next step |
|---|---|---|---|
| **Hard skills** | tools, systems, domain knowledge, accuracy, data handling | errors seen, steps they always ask about | a doc section, pairing, a checklist, a training topic |
| **Soft skills** | clarity of written updates, follow-through, asking for help early, escalating, collaboration, handling feedback | patterns with 2+ examples only | one concrete behaviour to try, not a trait to fix |

Rules: strengths first and as specific as gaps. A gap needs at least 2 dated examples. Name behaviours ("confirms delivery in 1 of 5 cases"), never traits ("lazy", "unreliable"). End each person with one development step, not a list.

### B4. Output
`process-report.md` (or HTML via `dobby-muggleflow` if the user wants to read it in a browser): summary, team swimlane, per-person flow + skills table, top 3 team-process fixes ranked by time saved, and the data-limits line.

**This is a private coaching aid, not a performance review.** Say so at the top. If the user wants to use it for HR or pay decisions, tell them the person should see their own section and have a chance to respond first.

## Method

**Autonomy ladder** (independent = finishes an assigned task; automatic = starts without being told): 1 do exactly as told → 2 tell me before → 3 do it, tell me after → 4 tell me only on exceptions → 5 own it. Move up after 2 clean weeks; step back one level after a slip.

**Standing orders** move people up the ladder: "When X happens, do Y, don't ask." Start them in safe zones — undoable actions or drafts — and review after, not before.

**Levers for a lead without the title**
1. One intake: one channel, one template; asks outside it wait.
2. Defaults: named owners, opt-out deadlines ("Unless flagged by Fri 5pm, we proceed"), checklists.
3. Visibility: one shared tracker (task, owner, date, status); end every sync with an owner/date read-back.
4. Exposure: early internal deadlines, a backup owner for anything critical.
5. Mandate: ask the manager for a one-line written mandate ("X coordinates this; owners confirm dates by Y").
6. Credit: quick public thanks; small first wins.

Further reading (cite, don't copy): Lencioni, *The Five Dysfunctions of a Team*; Bock, *Work Rules!*; Hersey & Blanchard, Situational Leadership.
