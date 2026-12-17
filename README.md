# team-nudge

**Clear asks and autonomy levels** for getting work done through a team. A lead (often a peer without the title) spends more time deciding *who* should take a task and *how to ask* than doing the work. This skill reads the evidence already in your chat exports and documents, builds a short profile per person, and proposes assignments with ready-to-send asks. **You decide and send; it only suggests.**

## Install

```sh
# Claude Code / pi
cp -R skills/team-nudge ~/.claude/skills/
```

Other agents: paste `skills/team-nudge/SKILL.md` into your agent's rules.

## What it does

1. **Ingest** — WhatsApp `.txt` exports, Slack export folders, chat CSVs, plus job descriptions / SOPs / handover docs (`.pdf`, `.docx`, `.txt`, `.md`) → one normalised `messages.jsonl` + per-person work-pattern stats.
   ```sh
   python3 scripts/ingest.py <files or folders> [--out DIR] [--mask] [--alias "Full Name=Short"]
   ```
2. **Profile** — official scope vs actual scope, follow-through (commitments → confirmed deliveries, both ways), working style, load, autonomy level (1–5 ladder), best-fit task types. Every claim cites a dated message or a document line.
3. **Suggest** — assignment table with owner, backup, fit reason, autonomy level, risk + mitigation. Nobody overloaded lands on your critical path silently.
4. **Draft the asks** — one message per person: **Task / Output / By / Done means / Where**, with the autonomy line that matches their level. You send them.

## The autonomy ladder

1. do exactly as told → 2. tell me before → 3. do it, tell me after → 4. tell me only on exceptions → 5. own it. Move up after two clean weeks; step back one level after a slip. **Standing orders** ("when X happens, do Y, don't ask") move people up — start them in safe zones (drafts, undoable actions).

## Boundaries (enforced every run)

- **Work behaviour only** — delivery, response times, task types. Never personality, health, family, religion, race, age, gender, politics.
- **Evidence or nothing** — no citation → the claim is dropped or marked "guess".
- **One-sided data** — chats show what was written, not what happened offline. Say so in every report.
- **Suggestions, not verdicts** — no rankings, no "low performer" labels.
- **Private** — outputs stay in `~/.team-nudge/`. `--mask` replaces names with P1..Pn everywhere (messages, stats, mask-map).

## Tests

```sh
python3 -m pytest tests/ -q     # 5 tests on generated WhatsApp / Slack / CSV fixtures
```

All fixture people are fictional. `fixtures/make_fixtures.sh` regenerates them.

## License

MIT
