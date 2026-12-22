# Design: always-on team-nudge

**Status:** proposal, not built. **Scope:** how team-nudge can run automatically in Slack, assign tasks and follow up on its own, and hand work to Jira or other agents, while staying a skill and never turning into a surveillance tool.

## 1. The problem

Today team-nudge runs when someone calls it. A lead exports the chats, asks "who should take these tasks?", reads the suggestions and sends the messages. That works for a one-off review, but it can't keep responsibility moving day to day:

- **Assignment depends on who asks.** Whoever calls the skill decides what gets assigned, so there is no standing authority. When the lead is busy, nothing moves.
- **Promises go stale silently.** "Let me check and get back" is only caught at the next manual run, often weeks later.
- **The lead is still the bottleneck.** Every reminder is one more thing the lead has to remember to send.

The goal: the same skill, started automatically. It notices new tasks and promises as they happen, assigns what it can by agreed rules, follows up on its own, and asks a human only for real judgement calls.

## 2. Design principles

1. **An agreed owner list is the authority, not the bot.** The owner list (area → owner → backup) is approved once. The skill enforces it, so every assignment can say why: "comms belongs to Arun per the owner list", not "the bot decided". Without this list, automatic assignment has no legitimacy and does not happen.
2. **Visible helper, not hidden analyst.** In shared channels the bot is announced and only does neutral bookkeeping that helps everyone: assigning by the list, reminding people of their own promises, flagging tasks with no owner. Personal analysis (who is overloaded, follow-through patterns) is never posted to the team. It goes only to the lead, privately.
3. **Automatic for bookkeeping, a human for judgement.** Anything that could feel like a decision about a person needs one tap from a human (see §5).
4. **Rules decide, the model writes.** The agent runs the skill, but the choice of owner comes from a script that matches the owner list, so it is repeatable and explainable. The model has two narrow jobs: classify a free-text request into an area ("can someone do the guest email?" → comms), and write the friendly message.
5. **Same voice as the skill.** Messages to team members follow the Voice rules in `SKILL.md`: thanks first, one small ask, an easy yes and an easy "not now", no statistics, no blame.

## 3. It stays a skill

There is no separate service. Automation means **an agent with the team-nudge skill installed, started by events instead of by a person**:

| | Interactive (today) | Automated (this design) |
|---|---|---|
| Who starts it | The lead, in a chat with their agent | A Slack event (mention, new message in a watched channel) or the schedule |
| Where it runs | The lead's agent | An agent host that is in the Slack workspace (for example Claude in Slack, or any agent harness with a Slack bot), with the skill installed |
| What it reads | Exports the lead provides | Messages in channels the bot was invited to, through the host's Slack connection |
| What it does | Writes a report and drafts | Assigns by the owner list, reminds, flags, sends the lead a private digest, drafts for anything needing a tap |
| Where it keeps state | Nothing between runs | Small files in the skill's data folder (§7) |

What the skill gains:

- `SKILL.md`: an **"Automated mode"** section: when started by an event, follow the rules in §5 exactly, never improvise an assignment, and never post personal analysis in a channel.
- `scripts/assign.py` (new): given a classified request and `owner-list.yml`, returns the owner, the backup and the rule that matched, or "no owner". The agent never picks an owner itself.
- `scripts/promises.py` (new): records "let me check" promises and finds the ones whose date has passed, within working hours.
- The existing `ingest.py` and `analyze.py` stay as they are: they power the lead's private digest.

## 4. Architecture

```mermaid
flowchart LR
  subgraph IN["What starts it"]
    SM["Slack mention<br/>or message in a watched channel"]
    SB["Slack button<br/>(approve, reassign, I'll take it)"]
    JW["Jira: new or<br/>unassigned issue"]
    CR["Schedule<br/>(reminder sweep, digest)"]
  end
  subgraph AG["Agent with the team-nudge skill"]
    CL["Classify request<br/>(model)"]
    AS["assign.py<br/>(owner list match)"]
    PR["promises.py<br/>(let-me-check tracker)"]
    WR["Write message<br/>(model, Voice rules)"]
  end
  subgraph DATA["Skill data folder"]
    OL[("owner-list.yml")]
    ST[("asks.jsonl<br/>append-only")]
    SE[("settings.yml<br/>hours, admins")]
  end
  subgraph OUT["Connectors"]
    SP["Slack: reply in thread"]
    SL["Slack: private note<br/>to the lead"]
    JI["Jira: create / assign"]
    WH["Other agents<br/>or skills"]
  end
  SM --> CL
  JW --> CL
  CL --> AS
  OL --> AS
  SB --> AS
  CR --> PR
  SE --> PR
  AS --> ST
  PR --> ST
  AS --> WR
  PR --> WR
  WR --> SP
  WR --> SL
  AS --> JI
  AS --> WH
```

## 5. What runs on its own, and what needs a tap

| Runs automatically | Needs one tap from a human |
|---|---|
| Assign a task when the owner list has exactly one clear owner | Assign a task with two possible owners, or none |
| Accept "I'll take it", including from someone outside the owner list (recorded with the reason "volunteered") | Move a task away from someone |
| Remind someone of **their own** "let me check" when the date they gave passes (or after 2 working days if they gave none), inside working hours | A second reminder on the same item |
| Post "this one has no owner yet" on an unmatched task | Anything sent to a manager |
| Send the lead a private morning digest | Create a Jira issue for an unapproved ask |
| Create a Jira issue for an approved ask | **Change the owner list** — only a named admin, with a confirmation step (§8) |

The left column is bookkeeping that nobody can reasonably object to. Everything in the right column is a decision about a person or about the rules, so a human owns it.

**What it will never do automatically:** post anyone's workload, after-hours share or follow-through numbers in a shared channel; message a manager about a person; trigger other agents to do someone's work in order to show them up. Automating a task is fine. Do it openly ("the thank-you emails are automated now, Arun is free for the album"), never as a public comparison.

## 6. Connection points

The skill does not host its own endpoints. The agent host provides the triggers, and the skill uses the host's connectors.

### What starts the skill

| Trigger | From | Purpose |
|---|---|---|
| Slack `app_mention` and `message.channels` events | Slack Events API, received by the agent host | New requests, "let me check", "done", "I'll take it" |
| Slack interactivity (button clicks) | Slack, received by the agent host | Approve, Reassign, I'll take it, Not now |
| Jira webhook (issue created / updated) | Jira, pointed at the agent host | New or unassigned issues |
| Schedule | The agent host's scheduler | Reminder sweep (hourly, inside working hours) and the morning digest |

### What the skill calls

| Call | Purpose |
|---|---|
| Slack `chat.postMessage` (in thread) | Visible assignment, reminder, "no owner yet" |
| Slack `chat.postEphemeral`, or a DM via `conversations.open` | Private notes and the digest for the lead |
| Jira `POST /rest/api/3/issue`, `PUT /rest/api/3/issue/{key}/assignee` | Turn an approved ask into a ticket |
| Another skill or agent | Hand over an approved ask, using the ask object below |

Who connects what: a Slack workspace admin installs the bot (scopes `app_mentions:read`, `channels:history`, `chat:write`, `users:read`). A Jira admin creates the token and the webhook. No custom server is needed.

## 7. State: three small files

All state lives in the skill's data folder (default `~/.team-nudge/`, or a shared drive the host can read):

**`owner-list.yml`** — the authority

```yaml
approved_by: U02          # who signed it off
approved_at: 2026-12-22
areas:
  comms:     { owner: U05, backup: U07, keywords: [email, poster, social, copy] }
  contracts: { owner: U04, backup: U08, keywords: [venue, vendor, contract, quote] }
  payments:  { owner: U08, backup: U04, keywords: [payment, deposit, invoice, budget] }
```

**`settings.yml`** — who may change things, and when reminders may go out

```yaml
admins: [U01]                     # the only people who can change the owner list
working_hours: { days: [mon, tue, wed, thu, fri], start: "09:00", end: "18:00", tz: Asia/Kuala_Lumpur }
watched_channels: [C123]
```

**`asks.jsonl`** — one line per change, append-only. Every task becomes an ask:

```json
{
  "id": "ask_0142",
  "task": "Thank-you email to the 180 guests",
  "area": "comms",
  "owner": "U05",
  "backup": "U07",
  "due": "2026-12-24T15:00:00+08:00",
  "done_means": "Draft in the shared drive, checked by the coordinator",
  "where": "slack:C123/1734850000.000100",
  "source": "slack-message",
  "rule": "owner-list:comms",
  "status": "assigned",
  "at": "2026-12-22T10:01:00+08:00",
  "by": "rule:owner-list"
}
```

`rule` records why this owner was chosen (`owner-list:comms`, `volunteered`, `approved-by:U01`). Asks are never edited in place: a status change is a new line.

### Life of an ask

```mermaid
stateDiagram-v2
  [*] --> proposed: new task or request seen
  proposed --> assigned: owner list has one clear owner
  proposed --> assigned: someone says "I'll take it"
  proposed --> needs_owner: no match, or two candidates
  needs_owner --> assigned: a human taps Approve
  assigned --> checking: owner says "let me check"
  checking --> assigned: owner replies, or gives a new date
  assigned --> done: "done" or Jira resolved
  checking --> overdue: their own date passes
  assigned --> overdue: due date passes
  overdue --> assigned: friendly reminder answered
  overdue --> needs_owner: second miss, lead decides
  done --> [*]
```

## 8. Changing the owner list

Only people listed under `admins` in `settings.yml` can change the owner list, and every change is confirmed:

1. A named admin asks the bot, e.g. "@team-nudge make Jessica the owner of goodie bags".
2. The bot checks the person against `admins`. Anyone else gets a polite "only Mei Ling can change the owner list — I've let them know you asked."
3. The bot replies with the exact change (before → after) and **Confirm / Cancel** buttons, visible only to that admin.
4. On Confirm, the new list is written and a short, neutral note goes in the channel: "Owner list updated: goodie bags → Jessica."

The list keeps `approved_by` and `approved_at`, so anyone can see who agreed to the current version.

## 9. Trust, consent and privacy

The tool only helps if the team trusts it. Concretely:

- **Announce it.** When the bot joins a channel it posts what it does and what it doesn't do, in plain words. No silent listening.
- **Work channels only.** It reads only the channels listed in `watched_channels`. Never DMs, never private groups it wasn't added to.
- **Keep little, for a short time.** Store the asks and promises it tracks, not message history. Personal analysis for the lead is computed when the digest runs, not kept as a running profile.
- **Everyone can see their own record.** Anyone can ask "what do you have on me?" and get their open asks and promises. Nothing about a person is hidden from that person.
- **Local law.** Processing staff messages is processing personal data. In Malaysia that falls under the PDPA. Check with HR or legal before turning it on, and write down why the data is processed.

## 10. Platform notes

- **Slack:** fully supported through the agent host's Slack connection.
- **Jira:** a token or OAuth app plus a webhook, both from a Jira admin.
- **Other agents and skills:** anything that accepts the ask object. Approval still happens in team-nudge first.
- **WhatsApp: not supported for live use.** There is no clean, official way to add a bot to an ordinary WhatsApp group, and unofficial libraries break WhatsApp's terms and get numbers banned. WhatsApp stays a manual export into the interactive skill.

## 11. Rollout

1. **Owner list first, no automation.** Use the interactive skill to draft the owner list from past chats and the role docs. An admin approves it.
2. **Read-only digest.** The bot reads one channel and sends the lead a private morning digest. It posts nothing to the team. Check that the classification is right.
3. **Visible bookkeeping in one channel.** Announced. Assignment by the owner list, "I'll take it", reminders of people's own promises, "no owner yet" flags.
4. **Connectors.** Jira, then other agents, only for approved asks.

Each phase runs for at least two weeks before the next one starts.

## 12. Decisions

| Question | Decision |
|---|---|
| Who can change the owner list? | Only the people named as `admins` in `settings.yml`. In Slack the bot checks the name and asks for a confirmation first (§8). |
| What counts as working hours for reminders? | Configurable, set by the owner (admin) in `settings.yml`. Not hardcoded. |
| Is "I'll take it" from someone outside the owner list accepted automatically? | Yes. It's recorded with the reason "volunteered". |
| Separate service, or a vertebra app? | Neither. It stays a skill, started by an agent host's Slack triggers and schedule. |
