# Design: always-on team-nudge

**Status:** proposal, not built. **Scope:** how team-nudge could run automatically, connected to Slack, Jira and other agents, without turning into a surveillance tool.

## 1. The problem

Today team-nudge runs when someone calls it. A lead exports the chats, asks "who should take these tasks?", reads the suggestions and sends the messages. That works for a one-off review, but it can't keep responsibility moving day to day:

- **Assignment depends on who asks.** Whoever calls the skill decides what gets assigned, so there is no standing authority. When the lead is busy, nothing moves.
- **Promises go stale silently.** "Let me check and get back" is only caught at the next manual run, often weeks later.
- **The lead is still the bottleneck.** Every reminder is one more thing the lead has to remember to send.

The goal is a version that runs continuously: it notices new tasks and promises as they happen, assigns what it can by agreed rules, follows up on its own, and asks a human only for real judgement calls.

## 2. Design principles

1. **An agreed owner list is the authority, not the bot.** The manager approves an owner list once (area → owner → backup). Automation enforces that list. Every assignment can then say why: "comms belongs to Arun per the owner list", not "the bot decided". Without this list, automatic assignment has no legitimacy and should not happen.
2. **Visible helper, not hidden analyst.** In shared channels the bot is announced and only does neutral bookkeeping that helps everyone: assigning by the list, reminding people of their own promises, flagging tasks with no owner. Personal analysis (who is overloaded, follow-through patterns) is never posted to the team. It goes only to the lead, and only when asked or in a private digest.
3. **Automatic for bookkeeping, a human for judgement.** Anything that could feel like a decision about a person needs one tap from a human (see §5).
4. **Rules decide, AI writes.** Assignment is deterministic code and config, so it is cheap, repeatable and explainable. The language model has two narrow jobs: classify a free-text request into an area ("can someone do the guest email?" → comms), and draft the friendly wording of messages.
5. **Same voice as the skill.** Messages to team members follow the Voice rules in `SKILL.md`: thanks first, one small ask, an easy yes and an easy "not now", no statistics, no blame.

## 3. Where the skill fits

| Mode | What runs | Used for |
|---|---|---|
| **Interactive** (today) | The team-nudge skill inside an agent | One-off team reviews, "who should take these 5 tasks?", writing the first owner list |
| **Automated** (this design) | A small service with the same scripts as its core, plus an owner list and rules | Day-to-day assignment, reminders, digests |

The skill stays. The automated service does not need the skill at runtime. It reuses the scripts (`ingest.py` for parsing, the pushback and "let me check" detection in `analyze.py`) and adds state, rules and connectors.

## 4. Architecture

```mermaid
flowchart LR
  subgraph IN["Inbound"]
    SE["Slack events<br/>(messages, mentions)"]
    SI["Slack buttons<br/>(approve, reassign)"]
    JW["Jira webhook<br/>(new or unassigned issue)"]
    GT["Generic task hook<br/>(other systems, agents)"]
    CR["Scheduler<br/>(reminder sweep, digest)"]
  end
  subgraph CORE["team-nudge service"]
    CL["Classify<br/>area + intent"]
    OL[("Owner list<br/>manager-approved")]
    RU["Rules<br/>when · if · do"]
    ST[("Asks + promises<br/>state")]
    AU[("Audit log")]
  end
  subgraph OUT["Outbound"]
    SP["Slack thread reply<br/>(visible)"]
    SL["Private note to lead"]
    JI["Jira issue / assignee"]
    WH["Webhook to other<br/>agents or skills"]
  end
  SE --> CL
  JW --> CL
  GT --> CL
  CL --> RU
  OL --> RU
  RU --> ST
  CR --> RU
  SI --> RU
  RU --> SP
  RU --> SL
  RU --> JI
  RU --> WH
  RU --> AU
```

This is the same shape as [vertebra](https://github.com/jiayuezyn/vertebra): events in, rules (when / if / do), actions with dry-run and approval, an append-only audit. An automated team-nudge is a natural vertebra app: an `asks` module with a state machine, an owner-list module, and Slack and Jira as channels.

## 5. What runs on its own, and what needs a tap

| Runs automatically | Needs one tap from a human |
|---|---|
| Assign a task when the owner list has exactly one clear owner | Assign a task outside the owner list, or with two possible owners |
| Remind someone of **their own** "let me check" when the date they gave passes (or after 2 working days if they gave none) | Move a task away from someone |
| Post "this one has no owner yet" on an unmatched task | A second reminder on the same item |
| Send the lead a private morning digest | Anything sent to a manager |
| Create a Jira issue for an approved ask | Create a Jira issue for an unapproved ask |

The left column is bookkeeping that nobody can reasonably object to. Everything in the right column is a decision about a person, so a human owns it.

**What it will never do automatically:** post anyone's workload, after-hours share or follow-through numbers in a shared channel; message a manager about a person; trigger other agents to do someone's work in order to show them up. Automating a task is fine. Do it openly ("the thank-you emails are automated now, Arun is free for the album"), never as a public comparison.

## 6. Endpoints

### Inbound

| Endpoint | Source | Purpose |
|---|---|---|
| `POST /hooks/slack/events` | Slack Events API (`message.channels`, `app_mention`) | See messages in channels the bot was invited to: new requests, "let me check", "done" |
| `POST /hooks/slack/interactive` | Slack interactivity | Button clicks: Approve, Reassign, "I'll take it", "Not now" |
| `POST /hooks/jira` | Jira webhook (issue created / updated) | Catch new or unassigned issues |
| `POST /hooks/task` | Any system or agent | Generic entry: `{title, due, area?, source}` |
| Scheduler | Cron inside the service | Reminder sweep (hourly, working hours only) and the morning digest |

### Outbound

| Call | Purpose |
|---|---|
| Slack `chat.postMessage` (in thread) | Visible assignment or reminder, where the task was raised |
| Slack `chat.postEphemeral`, or a DM via `conversations.open` | Private notes and the digest for the lead |
| Jira `POST /rest/api/3/issue`, `PUT /rest/api/3/issue/{key}/assignee` | Turn an approved ask into a ticket |
| `POST {agent-url}/tasks` | Hand an approved ask to another agent or skill, using the ask object below |

### Service API (for an admin page or other tools)

| Endpoint | Purpose |
|---|---|
| `GET /asks?status=open` | Open asks with owner, due date and source |
| `POST /asks` | Propose an ask manually |
| `POST /asks/{id}/approve` · `POST /asks/{id}/reassign` | The human taps from §5 |
| `GET /owner-list` · `PUT /owner-list` | Read and update the list. An update needs the manager's approval |

## 7. The ask object

Every task, from any source, becomes one of these:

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
  "history": [{"at": "2026-12-22T10:01:00+08:00", "by": "rule:owner-list", "change": "proposed → assigned"}]
}
```

`rule` records why this owner was chosen. `history` is append-only: an ask is never edited in place, only moved to a new status.

### Life of an ask

```mermaid
stateDiagram-v2
  [*] --> proposed: new task or request seen
  proposed --> assigned: owner list has one clear owner
  proposed --> needs_owner: no match, or two candidates
  needs_owner --> assigned: a human taps Approve or "I'll take it"
  assigned --> checking: owner says "let me check"
  checking --> assigned: owner replies, or gives a new date
  assigned --> done: "done" or Jira resolved
  checking --> overdue: their own date passes
  assigned --> overdue: due date passes
  overdue --> assigned: friendly reminder answered
  overdue --> needs_owner: second miss, lead decides
  done --> [*]
```

## 8. Trust, consent and privacy

The tool only helps if the team trusts it. Concretely:

- **Announce it.** When the bot joins a channel it posts what it does and what it doesn't do, in plain words. No silent listening.
- **Work channels only.** It reads only the channels it was invited to. Never DMs, never private groups it wasn't added to.
- **Keep little, for a short time.** Store the asks and promises it tracks, not full message history. Raw messages are processed and dropped. Personal analysis for the lead is computed on demand, not kept as a running profile.
- **Everyone can see their own record.** Anyone can ask the bot "what do you have on me?" and get their open asks and promises. Nothing about a person is hidden from that person.
- **Local law.** Processing staff messages is processing personal data. In Malaysia that falls under the PDPA. Check with HR or legal before turning it on, and write down why the data is processed.

## 9. Platform notes

- **Slack:** fully supported. Needs a Slack app with the Events API, interactivity, and the `channels:history`, `chat:write` and `users:read` scopes, installed by a workspace admin.
- **Jira:** an API token or OAuth app created by a Jira admin, plus a webhook pointing at `/hooks/jira`. The rest is configuration.
- **Other agents and skills:** anything that accepts the ask object over HTTP. Approval still happens in team-nudge first.
- **WhatsApp: not supported for live use.** There is no clean, official way to add a bot to an ordinary WhatsApp group, and unofficial libraries break WhatsApp's terms and get numbers banned. WhatsApp stays a manual export into the interactive skill.

## 10. Rollout

1. **Owner list first, no automation.** Use the interactive skill to draft the owner list from past chats and the role docs. The manager approves it. This alone removes most "I think that's under X?".
2. **Read-only digest.** The bot reads one channel and sends the lead a private morning digest. It posts nothing to the team. Check that the classification is right.
3. **Visible bookkeeping in one channel.** Announced. Assignment by the owner list, reminders of people's own promises, "no owner yet" flags.
4. **Connectors.** Jira, then other agents, only for approved asks.

Each phase runs for at least two weeks before the next one starts.

## 11. Open questions

- Who may change the owner list, and does a change need the manager every time or only for new areas?
- What counts as "working hours" for reminders across time zones and shifts?
- Should "I'll take it" from someone outside the owner list be accepted automatically if the listed owner doesn't object within a set time?
- Where does it run: a small service on the team's own cloud, or as a vertebra app?
