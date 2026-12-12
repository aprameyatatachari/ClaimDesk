# Product note: ClaimDesk (one page)

**Name:** Aprameya Tatachari

## 1. Who I'm building for

**The customer: Arjun, 34, Bengaluru.** He has just dented the rear bumper of his Hyundai i20 in a parking lot. He is standing next to the car with his phone, slightly rattled, and he has never filed a motor claim before. He does not want to phone a call centre or decipher policy jargon. He wants two things fast: "am I covered, and what do I do next?" Then, for the next week, he wants to know whether anyone is actually looking at his claim and whether he still owes the insurer something.

**The ops person: a claims reviewer at SureDrive.** They start the day with a queue of 13 claims, some older than others, and a target of clearing the oldest first. They need the whole story of a claim — what happened, what the garage estimated, what evidence exists, what was already said to the customer — without opening five tools. They decide the next step, and they need that decision to reach the customer without rewriting it as a separate email.

## 2. My bet

**Be legible, not clever.** A typical claim form collects data and then goes quiet: the customer cannot tell whether the claim is moving, and the ops person cannot tell what the customer was last told. ClaimDesk makes the state of the claim the product.

- Every claim has **one status**, **one next action with an owner**, and a **public timeline**. The customer sees the same status the ops team sees, plus a plain-language "what happens next".
- The **garage's repair estimate** is shown as a line-item sum and labelled as an estimate, never as an approved amount. At Level 1 no money is calculated, approved or paid automatically.
- The **audit trail is the source of truth**. Every status, next-action or message change appends an event. Ops writes internal notes on the same screen; the customer API strips them server-side, not in the browser.
- **Evidence is explicit.** The document checklist distinguishes what the claim type needs from what has actually arrived, and `PHOTOS` only appears as received when real image files were uploaded and decoded.

Where to see it: the customer claim detail (`:3000/claims/CL-…`) and the ops review panel (`:3001/claims/CL-…`). Change a status in ops, add a public message, then refresh the customer tracker: the status, the next step and the message are there, and the internal note is not.

## 3. My two screens

```
CUSTOMER  :3000                         OPS  :3001
┌──────────────────────────────┐        ┌───────────────┬──────────────────────────────┐
│ ClaimDesk        Arjun · i20 │        │ ClaimDesk Ops │ CL-0201  In review           │
│                              │        │               │ Arjun · Hyundai i20          │
│ CL-0201        ● In review   │        │ Claims queue  │ MP-1001 · KA-01-AB-1234      │
│ Rear bumper, parked          │        │ [search…]     │                              │
│                              │        │ All ▾ Oldest  │ What happened                │
│ NEXT STEP                    │        │               │ Rear bumper dented…          │
│ You: add photos of damage    │        │ CL-0101 ●     │                              │
│ [ Add photos ]               │        │ CL-0103 ●     │ Documents  RC ✓  DL ✓        │
│                              │        │ CL-0102 ●     │ Estimate   ₹14,500 (garage)  │
│ GARAGE ESTIMATE   ₹14,500    │        │ CL-0104 ●     │ Photos     1                 │
│ (not the approved amount)    │        │ …             │                              │
│                              │        │               │ ┌ Review ──────────────────┐ │
│ TIMELINE                     │        │               │ │ Status  [Docs pending ▾] │ │
│ 12 Dec  We have your photos… │        │               │ │ Next    [Customer ▾]     │ │
│ 12 Dec  Claim submitted      │        │               │ │ Public message           │ │
│                              │        │               │ │ Internal note            │ │
│ [ Refresh ]  [ Add photos ]  │        │               │ │ [ Save update ]          │ │
└──────────────────────────────┘        │               │ └──────────────────────────┘ │
                                        │               │ Timeline (public + internal) │
                                        └───────────────┴──────────────────────────────┘
```

The single most important thing on the customer screen is the **next step and who owns it**. On the ops screen it is the **review panel**, because that is where a human decision becomes a customer-visible event.

## 4. My assumptions

1. **Money is exact, so store it exactly.** The database holds integer paise; the API exposes whole-rupee `*_inr` fields. There is no float arithmetic and no formatted currency in storage. The supplied seed values are already whole rupees.
2. **Level 1 means a human decides everything.** New claims always start in `MANUAL_REVIEW`. There is no rules engine, SLA clock, reminder sender, triage score, depreciation or payout calculation. `check_practice.py` is therefore expected to fail — the product deliberately does not make the decision it checks.
3. **Identity is the policy, not the claim ID.** A customer proves who they are with policy number **and** registration, which creates a short-lived server-side session. Reopening the tracker requires both again. `GET /api/customer/claims/{id}` returns `404` outside that policy.
4. **Seed history is history.** The 13 supplied claims keep their statuses, timestamps, reminder counters and approved amounts, even where the IDs skip `CL-0107`–`CL-0109`. New claims continue at `CL-0201`. The demo "today" is pinned to 12 Dec 2026 so date and cover checks stay reproducible.
