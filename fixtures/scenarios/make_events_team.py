#!/usr/bin/env python3
"""Scenario corpus 2: "events-team" — an ordinary office team planning a Customer Day.

ALL PEOPLE AND EVENTS ARE FICTIONAL. Nobody here is rude. The friction is the
everyday kind: polite declines, "I think that's under marketing?", "let me check
and get back", "I thought someone else was handling it", a manager who says
"sort it out among yourselves", and one quiet person who absorbs it all at night.

Regenerate: python3 fixtures/scenarios/make_events_team.py
"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent / "events-team"
MYT = timezone(timedelta(hours=8))

USERS = {
    "U1": "Mei Ling Tan",   # coordinator (the person using team-nudge)
    "U2": "Daniel Lim",     # manager
    "U3": "Farid Hassan",   # operations
    "U4": "Jessica Ong",    # procurement
    "U5": "Arun Kumar",     # marketing
    "U6": "Siti Aminah",    # admin
    "U7": "Wei Jie Tan",    # IT / AV
    "U8": "Nurul Izzah",    # finance
}
ID = {v: k for k, v in USERS.items()}

# (date, time, who, text, where)   where: "wa" = WhatsApp group, "sl" = Slack #customer-day
MSGS = [
    ("02/11", "09:15", "Mei Ling Tan", "Morning all, Customer Day is confirmed for Sat 21 Nov at the Bangsar hall. I'll share the task list by noon.", "wa"),
    ("02/11", "09:20", "Daniel Lim", "Great, thanks Mei Ling. Let's make it smooth this year.", "wa"),
    ("02/11", "11:58", "Mei Ling Tan", "Task list: venue contract, catering, registration form, AV setup, goodie bags, budget sign-off, guest list. Can each of you pick one by tomorrow?", "sl"),
    ("02/11", "12:10", "Siti Aminah", "Noted, I can do the guest list.", "sl"),
    ("02/11", "12:30", "Wei Jie Tan", "Can take AV, but after the Q4 report is out next week ya.", "sl"),
    ("02/11", "14:05", "Arun Kumar", "Let me check with my team on the registration form and get back to you.", "sl"),
    ("02/11", "15:40", "Farid Hassan", "This week quite packed with the warehouse audit, can someone else take catering? I can help from next Monday.", "sl"),
    ("02/11", "16:02", "Jessica Ong", "For the venue contract, I think that's more under marketing side? Usually they handle events.", "sl"),
    ("02/11", "16:20", "Arun Kumar", "Hmm not really ours, we only do the posters and social media.", "sl"),
    ("02/11", "16:45", "Mei Ling Tan", "Daniel, who should own the venue contract?", "sl"),
    ("03/11", "10:30", "Daniel Lim", "Can you guys sort it out among yourselves? I trust the team.", "sl"),
    ("03/11", "10:52", "Nurul Izzah", "Before anyone signs the venue, the deposit is RM2,000 and non-refundable after 6 Nov, so we need the date confirmed in writing by Thursday.", "sl"),
    ("03/11", "11:15", "Mei Ling Tan", "Thanks Nurul, noted. Jessica, could you take the venue contract since it's a vendor contract?", "sl"),
    ("03/11", "13:40", "Jessica Ong", "Can, but I'm not familiar with the event side leh. Maybe Siti can help with the details?", "sl"),
    ("03/11", "13:55", "Siti Aminah", "Ok no problem, I'll help Jessica with the venue details.", "sl"),
    ("03/11", "21:40", "Siti Aminah", "Sent the venue details and floor plan to Jessica. Also started the guest list draft, 120 names so far.", "wa"),
    ("04/11", "09:30", "Mei Ling Tan", "Arun, any update on the registration form?", "sl"),
    ("04/11", "11:20", "Arun Kumar", "Still checking, will update you by tomorrow.", "sl"),
    ("04/11", "15:10", "Wei Jie Tan", "I thought Arun was handling the registration form together with the AV checklist?", "sl"),
    ("04/11", "15:25", "Arun Kumar", "I'm only on the form design, the backend is IT right?", "sl"),
    ("04/11", "15:40", "Wei Jie Tan", "Can, but after the Q4 report.", "sl"),
    ("04/11", "22:15", "Siti Aminah", "I made a simple Google Form for registration first so we don't lose time. Link in the tracker. Can change later.", "wa"),
    ("05/11", "09:05", "Nurul Izzah", "Reminder: venue date must be confirmed in writing by tomorrow 12pm or the RM2,000 deposit is at risk.", "sl"),
    ("05/11", "10:40", "Jessica Ong", "Waiting for Daniel's go-ahead before I sign.", "sl"),
    ("05/11", "17:50", "Daniel Lim", "Ok go ahead.", "sl"),
    ("05/11", "18:05", "Jessica Ong", "Signed and sent the venue contract. Deposit paid.", "sl"),
    ("05/11", "18:10", "Nurul Izzah", "Thanks Jessica, received the invoice.", "sl"),
    ("06/11", "08:45", "Farid Hassan", "Audit done. I can take catering now. Will get 3 quotes by Tuesday.", "sl"),
    ("06/11", "09:30", "Mei Ling Tan", "Thanks Farid! Siti, you've been covering a lot, are you ok with guest list and the form?", "sl"),
    ("06/11", "09:50", "Siti Aminah", "Ok no problem, can manage.", "sl"),
    ("07/11", "21:30", "Siti Aminah", "Guest list done, 180 confirmed. Sent reminder emails to the first batch.", "wa"),
    ("09/11", "10:15", "Arun Kumar", "Let me check on the poster timeline and get back to you.", "sl"),
    ("09/11", "14:00", "Farid Hassan", "Sent 3 catering quotes to Nurul. Cheapest is RM38 per pax, halal certified.", "sl"),
    ("09/11", "15:30", "Nurul Izzah", "Catering at RM38 x 200 pax is within budget. Approved from finance side.", "sl"),
    ("10/11", "09:20", "Mei Ling Tan", "Goodie bags: who can take this one?", "sl"),
    ("10/11", "11:00", "Jessica Ong", "I think goodie bags should be under marketing since it's branding?", "sl"),
    ("10/11", "11:30", "Arun Kumar", "We can design the sticker but sourcing is procurement right?", "sl"),
    ("10/11", "12:10", "Nurul Izzah", "Goodie bag quote came in at RM28 each, so 200 bags is RM800 over the budget line. Need Daniel's approval first before anyone orders.", "sl"),
    ("10/11", "16:30", "Mei Ling Tan", "Daniel, can you approve the extra RM800 for goodie bags, or should we cut the quantity?", "sl"),
    ("11/11", "20:55", "Siti Aminah", "I asked 2 more suppliers for goodie bags. One is RM22 each, within budget. Sent the quote to Nurul.", "wa"),
    ("11/11", "21:10", "Siti Aminah", "Also fixed the registration form, the phone field was rejecting +60 numbers.", "wa"),
    ("12/11", "09:40", "Daniel Lim", "Let's discuss goodie bags in Monday meeting.", "sl"),
    ("12/11", "10:05", "Nurul Izzah", "Siti's RM22 quote is within budget, so no extra approval needed. Ok to order from finance side.", "sl"),
    ("12/11", "10:20", "Mei Ling Tan", "Great, Siti can you place the order?", "sl"),
    ("12/11", "10:25", "Siti Aminah", "Noted, ordering today.", "sl"),
    ("12/11", "22:30", "Siti Aminah", "Ordered 200 goodie bags, delivery on 18 Nov. Updated the tracker.", "wa"),
    ("13/11", "11:00", "Wei Jie Tan", "Q4 report is out. Starting AV checklist now.", "sl"),
    ("13/11", "16:45", "Wei Jie Tan", "AV checklist done: 2 mics, projector, backup laptop. Venue tech check on 20 Nov 3pm.", "sl"),
    ("13/11", "17:00", "Mei Ling Tan", "Arun, posters? Event is next Saturday.", "sl"),
    ("13/11", "17:40", "Arun Kumar", "Sorry, was tied up with the product launch. Will check and revert tomorrow.", "sl"),
    ("14/11", "16:20", "Arun Kumar", "Posters done and shared in the drive. Social media post scheduled for Monday.", "sl"),
    ("16/11", "09:30", "Daniel Lim", "Good progress everyone. Anything blocked?", "sl"),
    ("16/11", "09:45", "Farid Hassan", "Catering confirmed. Need someone to receive the delivery at 8am on the day, I'm driving the stock van that morning.", "sl"),
    ("16/11", "10:10", "Siti Aminah", "I can receive the catering.", "sl"),
    ("16/11", "10:30", "Mei Ling Tan", "Siti, you're already on registration desk at 8am. Anyone else can receive catering?", "sl"),
    ("16/11", "11:15", "Jessica Ong", "I'm not sure I can make it that early, maybe Wei Jie?", "sl"),
    ("16/11", "11:40", "Wei Jie Tan", "I'll be at the venue from 7:30 for AV, can receive catering also.", "sl"),
    ("17/11", "21:50", "Siti Aminah", "Printed 200 name tags and the seating plan. Done.", "wa"),
    ("18/11", "14:20", "Siti Aminah", "Goodie bags arrived, packed 200. Done.", "sl"),
    ("18/11", "20:40", "Siti Aminah", "Sent the final reminder email to all 180 guests with parking info.", "wa"),
    ("19/11", "10:00", "Mei Ling Tan", "Run sheet for Saturday is in the tracker. Please read your part and reply ok.", "sl"),
    ("19/11", "10:05", "Farid Hassan", "Ok, read.", "sl"),
    ("19/11", "10:20", "Wei Jie Tan", "Ok, read. AV ready.", "sl"),
    ("19/11", "11:30", "Jessica Ong", "Ok.", "sl"),
    ("19/11", "15:00", "Arun Kumar", "Let me check the run sheet tonight and get back.", "sl"),
    ("19/11", "22:45", "Siti Aminah", "Read the run sheet. Also added the wheelchair access note for 2 guests. Done.", "wa"),
    ("20/11", "15:30", "Wei Jie Tan", "Venue tech check done, all working.", "sl"),
]

JD = """CUSTOMER DAY — ROLES AND RESPONSIBILITIES (fictional, v2026)

Coordinator (Mei Ling Tan): owns the task list and the run sheet. Chases owners. Does not own any vendor contract.
Manager (Daniel Lim): approves budget changes above the budget line and confirms dates in writing within 1 working day.
Operations (Farid Hassan): catering, logistics, delivery and receiving on the event day.
Procurement (Jessica Ong): all vendor contracts and supplier quotes, including the venue, catering contracts and merchandise such as goodie bags.
Marketing (Arun Kumar): posters, social media, registration form design and copy. Replies to coordinator requests within 1 working day.
Admin (Siti Aminah): guest list, name tags, registration desk on the day. Escalate to the coordinator if workload exceeds normal hours.
IT / AV (Wei Jie Tan): AV setup, registration form backend, venue tech check.
Finance (Nurul Izzah): budget lines, deposits, payment approval within the budget line.
"""

def main():
    (OUT / "slack" / "customer-day").mkdir(parents=True, exist_ok=True)
    (OUT / "docs").mkdir(parents=True, exist_ok=True)
    wa = ["02/11/2026, 09:00 - Messages and calls are end-to-end encrypted."]
    sl = []
    for d, t, who, text, where in MSGS:
        if where == "wa":
            wa.append(f"{d}/2026, {t} - {who}: {text}")
        else:
            dt = datetime.strptime(f"{d}/2026 {t}", "%d/%m/%Y %H:%M").replace(tzinfo=MYT)
            sl.append({"ts": f"{dt.timestamp():.6f}", "user": ID[who], "text": text})
    (OUT / "whatsapp-customer-day.txt").write_text("\n".join(wa) + "\n", encoding="utf-8")
    (OUT / "slack" / "customer-day" / "customer-day.json").write_text(json.dumps(sl, indent=1, ensure_ascii=False) + "\n")
    (OUT / "slack" / "users.json").write_text(json.dumps([{"id": k, "real_name": v} for k, v in USERS.items()], indent=1) + "\n")
    (OUT / "docs" / "roles.txt").write_text(JD)
    print(f"events-team written: {len(wa) - 1} WhatsApp + {len(sl)} Slack messages, 1 doc")

if __name__ == "__main__":
    main()
