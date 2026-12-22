# Design: always-on team-nudge

**Status:** proposal. Built so far: `assign.py` (§3). Everything else is not built. **Scope:** how team-nudge can run automatically in Slack for many companies and their outlets, assign tasks and follow up on its own, and hand work to Jira or other agents, without turning into a surveillance tool.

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

## 3. Skill and platform

The thinking stays in the skill. The data and the permissions live in a **platform** that owns tenants, outlets, owner lists and the work being tracked (§8). Automation means **an agent with the team-nudge skill installed, started by events instead of by a person**, reading and writing through the platform:

| | Interactive (today) | Automated (this design) |
|---|---|---|
| Who starts it | The lead, in a chat with their agent | A Slack event (mention, new message in a watched channel) or the schedule |
| Where it runs | The lead's agent | An agent host that is in the Slack workspace (for example Claude in Slack, or any agent harness with a Slack bot), with the skill installed |
| What it reads | Exports the lead provides | Messages in channels the bot was invited to, through the host's Slack connection |
| What it does | Writes a report and drafts | Assigns by the owner list, reminds, flags, sends the lead a private digest, drafts for anything needing a tap |
| Where it keeps state | Nothing between runs | The platform database (§8). A single team without the platform can use three local files instead (§7) |

What the skill gains:

- `SKILL.md`: an **"Automated mode"** section: when started by an event, follow the rules in §5 exactly, never improvise an assignment, and never post personal analysis in a channel.
- `scripts/assign.py` (**built**): given a request (free text, or an area the agent already classified) and `owner-list.json`, returns the owner, the backup and the rule that matched, or `needs_owner` with the reason. It auto-assigns only when exactly one area matches and the list is approved; two areas, no match, no owner or an unapproved list all go to a person. "I'll take it" is recorded as `volunteered`. `--record asks.jsonl` appends the ask. The agent never picks an owner itself. Example list: `examples/customer-day/owner-list.json`.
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
    OL[("owner-list.json")]
    ST[("asks.jsonl<br/>append-only")]
    SE[("settings.json<br/>hours, admins")]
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
| Create a Jira issue for an approved ask | **Change the owner list** — only a named admin, with a confirmation step (§9) |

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

## 7. State for a single team: three small files

A single team can run without the platform, keeping state in the skill's data folder (default `~/.team-nudge/`). With the platform, the same three things become tables (§8): `owner-list.json` → `owner_list_versions` + `owner_list_entries`, `settings.json` → `outlets` + `role_grants`, `asks.jsonl` → `asks` + `ask_events`.

**`owner-list.json`** — the authority

```json
{
  "approved_by": "U02",
  "approved_at": "2026-12-22",
  "version": 3,
  "areas": {
    "comms":     {"owner": "U05", "backup": "U07", "keywords": ["email", "poster", "social media", "copy"]},
    "contracts": {"owner": "U04", "backup": "U08", "keywords": ["venue", "vendor", "contract", "quote"]},
    "payments":  {"owner": "U08", "backup": "U04", "keywords": ["payment", "deposit", "invoice", "budget"]}
  }
}
```

JSON, not YAML: the skill is standard-library Python only.

**`settings.json`** — who may change things, and when reminders may go out

```json
{
  "admins": ["U01"],
  "working_hours": {"days": ["mon", "tue", "wed", "thu", "fri"], "start": "09:00", "end": "18:00", "tz": "Asia/Kuala_Lumpur"},
  "watched_channels": ["C123"]
}
```

`admins` are the only people who can change the owner list.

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

## 8. Platform and data model

The platform owns the data. The skill owns the thinking: it reads chats, sorts what people said and writes messages, then reads and writes through the platform.

### Levels

```
Platform (the operator)       billing and plans; cannot read tenant data except through an audited break-glass
└─ Tenant (a company)         Slack/Jira connections, the area list (comms, contracts…), tenant admins
   └─ Outlet (a branch/team)  its own owner list, working hours, channels, outlet admins
      └─ People               one person can belong to several outlets (e.g. an area manager)
         └─ Asks + promises   the work being tracked
```

- **Working hours** are the team's hours, set by an admin per outlet, with the tenant's hours as the default. People don't set their own.
- **The owner list** belongs to an outlet. Outlet A's comms owner can differ from Outlet B's. The areas themselves are shared across the tenant.
- **Admins:** a tenant admin can change anything in the tenant; an outlet admin only that outlet's owner list and settings.

### Tables

```mermaid
erDiagram
  tenants ||--o{ outlets : has
  tenants ||--o{ people : employs
  tenants ||--o{ integrations : connects
  tenants ||--o{ areas : defines
  outlets ||--o{ outlet_members : has
  people ||--o{ outlet_members : "belongs to"
  people ||--o{ role_grants : holds
  outlets ||--o{ channels : watches
  integrations ||--o{ channels : provides
  outlets ||--o{ owner_list_versions : versions
  owner_list_versions ||--o{ owner_list_entries : contains
  areas ||--o{ owner_list_entries : "owned via"
  outlets ||--o{ asks : tracks
  asks ||--o{ ask_events : "history of"
  people ||--o{ promises : makes
  tenants ||--o{ audit_log : records
```

| Table | Key columns | Notes |
|---|---|---|
| `tenants` | id, name, slug, plan, timezone, working_hours, created_at, deleted_at | `working_hours` is the default for its outlets |
| `outlets` | id, tenant_id, name, code, timezone, working_hours, deleted_at | Hours set by an admin; overrides the tenant default |
| `people` | id, tenant_id, display_name, email, slack_user_id, status | One row per person per tenant |
| `outlet_members` | outlet_id, person_id, role_title, joined_at, left_at | Many-to-many; leaving sets `left_at` |
| `role_grants` | id, tenant_id, outlet_id (null = whole tenant), person_id, role, granted_by, granted_at, revoked_at | `tenant_admin`, `outlet_admin`, `lead` |
| `integrations` | id, tenant_id, kind, external_id, config, secret_ref, disabled_at | `slack`, `jira`, `webhook`; secrets stored by reference only |
| `channels` | id, outlet_id, integration_id, external_channel_id, watched | Which Slack channels belong to which outlet |
| `areas` | id, tenant_id, key, label, keywords | comms, contracts, payments… |
| `owner_list_versions` | id, outlet_id, version, approved_by, approved_at, note | A change is a new version, never an edit |
| `owner_list_entries` | version_id, area_id, owner_person_id, backup_person_id | |
| `asks` | id, tenant_id, outlet_id, area_id, title, done_means, due_at, source, source_ref, created_at | The task's identity |
| `ask_events` | id, ask_id, at, actor_kind, actor_id, from_status, to_status, owner_person_id, rule | Append-only; current status = latest event. `rule` = `owner-list:v3:comms`, `volunteered`, `approved-by:…` |
| `promises` | id, tenant_id, outlet_id, person_id, ask_id, topic, said_at, due_at, closed_at | A "let me check", with a short topic only |
| `audit_log` | id, tenant_id, at, actor, action, subject, before, after | Append-only: owner-list changes, settings, role grants, integrations |

**Deliberately missing: a messages table.** Slack messages are processed and dropped. Only asks, promises and short topics are kept, and the lead's digest is computed fresh each time, never stored as a profile of anyone.

### Keeping tenants apart, keeping history

- Every row carries `tenant_id`, and Postgres row-level security filters on it.
- Foreign keys are composite, e.g. `(outlet_id, tenant_id)`, so a row can never point at another tenant's outlet, even by mistake.
- Nothing is hard-deleted: `deleted_at`, `left_at`, `revoked_at`, plus append-only `ask_events` and `audit_log`. "Who owned comms at Outlet A on 3 Nov?" always has an answer.

## 9. Changing the owner list

Only admins can change the owner list (a tenant admin for any outlet, an outlet admin for their own; `role_grants` with the platform, `admins` in `settings.json` without it), and every change is confirmed:

1. A named admin asks the bot, e.g. "@team-nudge make Jessica the owner of goodie bags".
2. The bot checks the person against `admins`. Anyone else gets a polite "only Mei Ling can change the owner list — I've let them know you asked."
3. The bot replies with the exact change (before → after) and **Confirm / Cancel** buttons, visible only to that admin.
4. On Confirm, the new list is written and a short, neutral note goes in the channel: "Owner list updated: goodie bags → Jessica."

The list keeps `approved_by` and `approved_at`, so anyone can see who agreed to the current version.

## 10. Trust, consent and privacy

The tool only helps if the team trusts it. Concretely:

- **Announce it.** When the bot joins a channel it posts what it does and what it doesn't do, in plain words. No silent listening.
- **Work channels only.** It reads only the channels listed in `watched_channels`. Never DMs, never private groups it wasn't added to.
- **Keep little, for a short time.** Store the asks and promises it tracks, not message history. Personal analysis for the lead is computed when the digest runs, not kept as a running profile.
- **Everyone can see their own record.** Anyone can ask "what do you have on me?" and get their open asks and promises. Nothing about a person is hidden from that person.
- **Local law.** Processing staff messages is processing personal data. In Malaysia that falls under the PDPA. Check with HR or legal before turning it on, and write down why the data is processed.

## 11. Platform notes

- **Slack:** fully supported through the agent host's Slack connection.
- **Jira:** a token or OAuth app plus a webhook, both from a Jira admin.
- **Other agents and skills:** anything that accepts the ask object. Approval still happens in team-nudge first.
- **WhatsApp: not supported for live use.** There is no clean, official way to add a bot to an ordinary WhatsApp group, and unofficial libraries break WhatsApp's terms and get numbers banned. WhatsApp stays a manual export into the interactive skill.

## 12. Rollout

1. **Owner list first, no automation.** Use the interactive skill to draft the owner list from past chats and the role docs. An admin approves it.
2. **Read-only digest.** The bot reads one channel and sends the lead a private morning digest. It posts nothing to the team. Check that the classification is right.
3. **Visible bookkeeping in one channel.** Announced. Assignment by the owner list, "I'll take it", reminders of people's own promises, "no owner yet" flags.
4. **Connectors.** Jira, then other agents, only for approved asks.

Each phase runs for at least two weeks before the next one starts.

## 13. Decisions

| Question | Decision |
|---|---|
| Who can change the owner list? | Only named admins (tenant or outlet). In Slack the bot checks the name and asks for a confirmation first (§9). |
| What counts as working hours for reminders? | The team's hours, set by an admin per outlet, with the tenant's hours as the default. People don't set their own. |
| Is "I'll take it" from someone outside the owner list accepted automatically? | Yes. It's recorded with the reason "volunteered". |
| Separate service, or a vertebra app? | Neither. The thinking stays a skill, started by an agent host's Slack triggers and schedule. |
| Who owns the data? | A platform that holds tenants, outlets, owner lists, asks and the audit (§8). The skill reads and writes through it. |
