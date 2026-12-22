# team-nudge

**Know who to ask, and how to ask so it gets done.**

If you lead a team, or you're the person everyone comes to without the title, you know the real work isn't the task. It's figuring out who should take it, how to phrase the ask so it doesn't come back half-done, and when to follow up without sounding like a nag.

team-nudge reads the chats and documents you already have, and helps with exactly that. It suggests who fits each task and drafts a clear message for each person. **You decide, and you send.** It never messages anyone.

## Why I built this

I spent more of my week on "who should do this, and how do I say it" than on doing the work. The answers were already sitting in old chat threads: who replies fast, who quietly delivers, who says yes and then goes silent, who is already carrying too much. I just couldn't read three months of messages every time I needed to hand something over.

I also learned that a vague ask is the most expensive kind. "Can you look into this?" gets you a question back two days later. "Here's the task, here's what done looks like, by Thursday, reply in this thread" gets you a result. This skill writes the second kind for you.

## What it does

1. **Reads your evidence.** WhatsApp exports, Slack exports, chat CSVs, plus job descriptions, SOPs and handover notes (PDF, Word, text).
2. **Builds a short work profile per person.** What they're supposed to do vs what they actually do, whether they follow through, how loaded they are. Every point links back to a real dated message. No evidence, no claim.
3. **Suggests who takes what.** An owner and a backup for each task, with the reason. It warns you before you put an overloaded person on something critical.
4. **Drafts the asks.** One message per person in a simple shape: **Task / Output / By when / Done means / Where to reply.**

### The trust ladder

People get more freedom as they earn it:

1. Do exactly as told
2. Tell me before you do it
3. Do it, tell me after
4. Only tell me if something goes wrong
5. It's yours

Two clean weeks moves someone up a step. A slip moves them down one. The drafted message matches each person's step.

### What it will never do

- Judge personality, health, family, religion, race, age, gender or politics. **Work behaviour only.**
- Rank people or label anyone a "low performer".
- Pretend chats are the whole story. Every report says what the data can't see.
- Send anything. You stay in charge.

Everything stays on your machine in `~/.team-nudge/`. Add `--mask` and names become P1, P2, P3 everywhere.

## See an example

A fictional office team planning a Customer Day: 8 people, 67 messages across Slack and WhatsApp, and a roles doc. Nobody is rude. The friction is the everyday kind: "quite packed this week", "I think that's under marketing?", "let me check and get back", and one person quietly doing everything at night.

![example response](docs/screenshots/example-response.png)

- [What team-nudge answers in chat](examples/customer-day/agent-response.md): three things to do this week, who could take what, and friendly messages ready to send
- [The full report](examples/customer-day/report.md): start here, messages, what people said and what to do with it, who's carrying a lot
- [The numbers](examples/customer-day/stats.md) and [who talks to whom](examples/customer-day/graph.md)

![who talks to whom](docs/screenshots/example-graph.png)

## Getting your messages in

| Source | How |
|---|---|
| **Slack, if you're a workspace admin** | Workspace settings → Import/Export Data → Export. Free and Pro plans export public channels only. Unzip it and point team-nudge at the folder. |
| **Slack, if you're not an admin** | Ask an admin for a one-channel export. Or copy the messages into a CSV (`time,person,text`, one row per message). Slack's own copy-paste layout is not read directly. |
| **WhatsApp** | In the group: ⋮ → More → Export chat → Without media. Gives a `.txt`. |
| **Anything else** | A CSV with `time,person,text` columns. |
| **Role docs** | Job descriptions, SOPs, handover notes as `.pdf`, `.docx`, `.txt` or `.md`. They let it check "I think that's under X?" against who actually owns X. |

Keep the export on your own machine. Add `--mask` to replace every name with P1, P2… before anything else reads it.

## What's next

[docs/AUTOMATION_DESIGN.md](docs/AUTOMATION_DESIGN.md) is a proposal for running the same skill automatically in Slack: it would assign tasks from an approved owner list, accept "I'll take it", remind people when their own "let me check" goes overdue, and hand approved asks to Jira. It would still ask a human before any decision about a person.

## How to use

**Install** (Claude Code or pi):

```sh
cp -R skills/team-nudge ~/.claude/skills/
```

Other agents: paste `skills/team-nudge/SKILL.md` into your agent's rules.

**Then ask your agent:** "Use team-nudge on these chat exports and tell me who should take these 4 tasks." Point it at your files.

Or run the two scripts yourself:

```sh
python3 skills/team-nudge/scripts/ingest.py <files or folders> --out run/          # add --mask to hide names
python3 skills/team-nudge/scripts/analyze.py run/messages.jsonl --docs run/docs --out run/ --me "Your Name"
```

`--me` keeps you out of the scoring: you're the one asking, not one of the people being read.

Once the team has an approved owner list, `assign.py` picks the owner of a new request from it, and hands anything unclear back to you:

```sh
python3 skills/team-nudge/scripts/assign.py --owner-list examples/customer-day/owner-list.json --text "who's booking next year's venue?"
# → assigned to Jessica Ong, rule owner-list:v1:contracts
```

**Tests** (all fixture people are made up):

```sh
python3 -m pytest tests/ -q
```

## License

MIT
