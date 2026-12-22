# Team analysis — nodes, load, pushback, nudges

> Signals are evidence-cited work behaviour. This is a private coaching aid,
> not a performance review. Nudges are DRAFTS — you send them.

## 1. Relationship nodes

```mermaid
graph LR
  arun[Arun Kumar]
  daniel[Daniel Lim]
  farid[Farid Hassan]
  jessica[Jessica Ong]
  mei[Mei Ling Tan]
  nurul[Nurul Izzah]
  siti[Siti Aminah]
  wei[Wei Jie Tan]
  mei -->|reply:4 mention:3| siti
  mei -->|reply:2 mention:2| daniel
  nurul -->|reply:4| mei
  mei -->|reply:3 mention:1| jessica
  mei -->|reply:2 mention:2| arun
  daniel -->|reply:1 mention:2| mei
  siti -->|reply:3| wei
  wei -->|reply:2 mention:1| arun
  jessica -->|reply:3| arun
  siti -->|reply:3| mei
  jessica -->|reply:1 mention:2| wei
```

**Strongest routes:** Mei Ling Tan→Siti Aminah (7) · Mei Ling Tan→Daniel Lim (4) · Nurul Izzah→Mei Ling Tan (4) · Mei Ling Tan→Jessica Ong (4) · Mei Ling Tan→Arun Kumar (4) · Daniel Lim→Mei Ling Tan (3) · Siti Aminah→Wei Jie Tan (3) · Wei Jie Tan→Arun Kumar (3)

## 2. Pushback: what to act on, what to talk about

Pushback with a concrete reason is **information**: plan around it. Most pushback is polite and ordinary; none of it is a verdict on a person.

**Valid pushback (act on it):**
- 2026-11-02T15:40 **Farid Hassan** · declined with a reason: “This week quite packed with the warehouse audit, can someone else take catering? I can help from next Monday.…”
- 2026-11-03T10:52 **Nurul Izzah** · constraint: “Before anyone signs the venue, the deposit is RM2,000 and non-refundable after 6 Nov, so we need the date confirmed in writing by Thursday.…”
- 2026-11-05T09:05 **Nurul Izzah** · constraint: “Reminder: venue date must be confirmed in writing by tomorrow 12pm or the RM2,000 deposit is at risk.…”
- 2026-11-10T12:10 **Nurul Izzah** · constraint: “Goodie bag quote came in at RM28 each, so 200 bags is RM800 over the budget line. Need Daniel's approval first before anyone orders.…”

**Declined without a reason (ask what would make it possible, or by when):**
- 2026-11-16T11:15 **Jessica Ong**: “I'm not sure I can make it that early, maybe Wei Jie?…”

**Owner questions ("I think that's under X?") — settle the owner in writing, don't argue it in chat:**
- 2026-11-02T16:02 **Jessica Ong**: “For the venue contract, I think that's more under marketing side? Usually they handle events.…” · their role doc also lists *contract, venue*: “Procurement (Jessica Ong): all vendor contracts and supplier quotes, including the venue, catering contracts and merchandise such as goodie ”
- 2026-11-02T16:20 **Arun Kumar**: “Hmm not really ours, we only do the posters and social media.…”
- 2026-11-03T13:40 **Jessica Ong**: “Can, but I'm not familiar with the event side leh. Maybe Siti can help with the details?…”
- 2026-11-04T15:10 **Wei Jie Tan**: “I thought Arun was handling the registration form together with the AV checklist?…” · their role doc also lists *form, registration*: “IT / AV (Wei Jie Tan): AV setup, registration form backend, venue tech check.”
- 2026-11-04T15:25 **Arun Kumar**: “I'm only on the form design, the backend is IT right?…”
- 2026-11-10T11:00 **Jessica Ong**: “I think goodie bags should be under marketing since it's branding?…” · their role doc also lists *bag, goodie*: “Procurement (Jessica Ong): all vendor contracts and supplier quotes, including the venue, catering contracts and merchandise such as goodie ”
- 2026-11-10T11:30 **Arun Kumar**: “We can design the sticker but sourcing is procurement right?…”

**"Let me check and get back" — did it come back?**
- 2026-11-02T14:05 **Arun Kumar**: “Let me check with my team on the registration form and get back to you.…” → **still open**
- 2026-11-04T11:20 **Arun Kumar**: “Still checking, will update you by tomorrow.…” → **still open**
- 2026-11-09T10:15 **Arun Kumar**: “Let me check on the poster timeline and get back to you.…” → closed after 5.3 days
- 2026-11-13T17:40 **Arun Kumar**: “Sorry, was tied up with the product launch. Will check and revert tomorrow.…” → closed after 0.9 days
- 2026-11-19T15:00 **Arun Kumar**: “Let me check the run sheet tonight and get back.…” → **still open**

**Decisions handed back to the team (needs an owner, not a discussion):**
- 2026-11-03T10:30 **Daniel Lim**: “Can you guys sort it out among yourselves? I trust the team.…”

## 3. Overload flags

- 🔴 **Siti Aminah**: 60% after-hours, 15 msgs, deliver 8 vs commit 3, asked-about 5× — **JD gap:** “Admin (Siti Aminah): guest list, name tags, registration desk on the day. Escalate to the coordinator if workload exceeds normal hours.”

## 4. Who can help, and how

- **Wei Jie Tan** — 8 msgs, 0% after-hours, follow-through 2.0, questions 1 → follow-through proven
- **Arun Kumar** — 9 msgs, 11% after-hours, follow-through 0.33, questions 2 → capacity, skill match unverified
- **Farid Hassan** — 5 msgs, 0% after-hours, follow-through None, questions 0 → capacity, skill match unverified
- **Nurul Izzah** — 6 msgs, 0% after-hours, follow-through None, questions 0 → capacity, skill match unverified
- **Daniel Lim** — 5 msgs, 0% after-hours, follow-through None, questions 2 → capacity, skill match unverified
- **Jessica Ong** — 7 msgs, 0% after-hours, follow-through None, questions 3 → needs validation loops — give a template, not open-ended asks

## 5. Nudge drafts (you send them)

Every draft uses the same shape: Task · Output · By · Done means · Where. Edit the wording into your own voice before sending.

**To Siti Aminah (redistribute):**
> Task: pick one of your open items and hand it to Wei Jie Tan with a short note — you've delivered 8 things, 60% of your messages after hours. | Output: one hand-off note | By: tomorrow 5pm | Done means: Wei Jie Tan confirms they have it, and you stop working on it | Where: customer-day

**To Siti Aminah (boundary, JD-backed):**
> Task: log blockers instead of fixing silently — your role doc says: “Admin (Siti Aminah): guest list, name tags, registration desk on the day. Escalate to the coordinator if workload exceeds normal hours.” | Output: one line in the tracker when the load goes past normal hours | By: ongoing | Done means: no more late-night catch-up that nobody knows about | Where: customer-day

**To Arun Kumar (close the loop):**
> Task: come back on “Let me check with my team on the registration form and get back to you.” (2026-11-02) | Output: the answer, or a new date | By: tomorrow 12pm | Done means: one reply in the thread | Where: customer-day

**To Arun Kumar (close the loop):**
> Task: come back on “Still checking, will update you by tomorrow.” (2026-11-04) | Output: the answer, or a new date | By: tomorrow 12pm | Done means: one reply in the thread | Where: customer-day

**To Arun Kumar (close the loop):**
> Task: come back on “Let me check the run sheet tonight and get back.” (2026-11-19) | Output: the answer, or a new date | By: tomorrow 12pm | Done means: one reply in the thread | Where: customer-day

**To the lead (process fixes, evidence-cited):**
- Write an owner list for recurring tasks (task → owner → backup) and get it confirmed in one line by the manager — 7 tasks bounced between people with "I think that's under…?".
- Every "let me check" gets a date ("…by Thu 3pm") — 5 deferrals, 4 came back late or not at all.
- Ask Daniel Lim for a one-line mandate ("X decides Y; tell me only if it costs more than Z") — 1 decision was handed back to the team.
- Stop routing to Siti Aminah by default: say "who else can take this?" before accepting their "I can help".

**Data limits:** chats show what was written, not what happened in person or in DMs. Use this to decide what to ask about, not to conclude.

