# ClaimDesk

A two-screen motor-claim demo for SureDrive: a mobile-first **customer app**, an internal **ops console**, and one shared FastAPI + SQLite backend. The Level 1 flows are in place, and the Level 2 rules engine triages every newly filed claim; a human still reviews anything the engine does not fast-track.

- Customer app: <http://localhost:3000>
- Ops console: <http://localhost:3001>
- API + OpenAPI docs: <http://localhost:8000/docs>

## Run it

**Docker (one command):**

```bash
docker compose up --build
```

The stack seeds the 13 supplied claims on first start, seeds the 12 supplied policies and 11 garages, and serves everything on the ports above. Demo data lives in the `claimdesk_claimdesk-var` volume; `docker compose down -v` removes it.

**Local development (three commands):**

```bash
cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8000
cd customer && npm install && npm run dev
cd ops && npm install && npm run dev
```

Run each in its own terminal from the repository root. The Vite dev servers proxy `/api` to `http://localhost:8000`, so cookies stay first-party. Requires Python 3.12+ with [uv](https://docs.astral.sh/uv/), Node 22+, and npm.

### Demo data

The demo is pinned to **12 Dec 2026** (`DEMO_TODAY`), so cover dates, "cannot be in the future" checks and reminder timing stay stable.

| Policy | Registration | Holder | Vehicle | City |
| --- | --- | --- | --- | --- |
| MP-1001 | KA-01-AB-1234 | Arjun | Hyundai i20 | Bengaluru |
| MP-1002 | MH-12-CD-5678 | Sneha | Maruti Swift | Pune |
| MP-1003 | TS-09-EF-2468 | Imran | Honda City | Hyderabad |
| MP-1004 | TN-10-GH-1357 | Kavya | Tata Nexon | Chennai |
| MP-1005 | DL-8C-JK-9090 | Rohit | Kia Seltos | Delhi |
| MP-1006 | KA-03-LM-4321 | Neha | Maruti Baleno | Bengaluru |
| MP-1007 | MH-02-NP-7777 | Vikram | Mahindra XUV700 | Mumbai |
| MP-1008 | WB-06-QR-1122 | Priyanka | Hyundai Creta | Kolkata |
| MP-1009 | RJ-14-ST-3344 | Sameer | Renault Kwid | Jaipur |
| MP-1010 | KA-05-UV-5566 | Ayesha | Toyota Innova Crysta | Bengaluru |
| MP-1011 | GJ-01-WX-7788 | Manoj | Maruti Dzire | Ahmedabad |
| MP-1012 | KL-07-YZ-9900 | Divya | Honda Amaze | Kochi |

The 13 seed claims keep their supplied IDs, statuses, dates and `approved_amount_inr`. New claims start at `CL-0201`. `CL-0101`–`CL-0106` and `CL-0110`–`CL-0116` exist; the gap is intentional because the seed IDs are preserved exactly.

## Architecture

```
┌────────────────────────┐        ┌────────────────────────┐
│  Customer app (React)  │        │   Ops app (React)      │
│  localhost:3000        │        │   localhost:3001       │
│  filing, tracker,      │        │  queue, claim detail,  │
│  photos, timeline      │        │  review, reset demo    │
└───────────┬────────────┘        └───────────┬────────────┘
            │  same-origin /api (nginx proxy)  │
            └───────────────┬──────────────────┘
                            ▼
              ┌─────────────────────────────┐
              │  FastAPI backend  :8000     │
              │  routes → services → repos  │
              │  session cookie scope       │
              └──────────────┬──────────────┘
                             ▼
              ┌─────────────────────────────┐
              │  SQLite (WAL)               │
              │  claims, events, photos,    │
              │  sessions, policies         │
              └─────────────────────────────┘
```

- One backend serves both apps; the client apps never talk to each other.
- The customer is scoped by a server-side session created after a policy number **and** registration match. Re-verifying both is required to open the full tracker; knowing a claim ID only exposes the public status endpoint. Session rows expire (`SESSION_TTL_MINUTES`, default 240).
- Every status, next-action or note change appends a row to `claim_events`. The customer timeline is the same rows with `internal_note` stripped server-side; the ops timeline keeps both.
- Photos are stored as BLOBs in SQLite and served through the API with `X-Content-Type-Options: nosniff`. Validation is a real Pillow decode plus a JPEG/PNG/WebP allow-list, not the client-supplied content type.
- Money is integer **paise** in SQLite and exposed in JSON as whole-rupee `*_inr` fields. No floats, no currency strings.
- All timestamps are naive local wall-clock ISO strings (`2026-12-12T12:38:00`), consistent with the supplied seed data.

## What each screen does

**Customer (`:3000`)**

1. Verify policy number + registration (demo shortcut fills MP-1001 / KA-01-AB-1234), or check any claim by its reference without the policy.
2. See every claim on that policy, newest first, with status, next step, garage estimate and photo count.
3. File a claim: type, incident date, what happened, garage, repair-estimate lines, document checklist, optional photos, declarations. The gross estimate is the sum of lines and is clearly labelled as the garage's estimate, not the approved amount. Theft claims skip the garage and estimate steps because the vehicle is missing.
4. Open a claim: public timeline (internal notes never appear), damage photo gallery, add photos later with retry after a failed upload, document checklist, estimate table, policy/garage/record details.
5. Check a claim by reference: status, next action and public timeline only — no policyholder, vehicle, photo, description or internal data. Theft filers are prompted to upload CCTV, dashcam or doorbell screenshots showing the vehicle being taken.
6. Claim detail shows the estimated payout with a plain-language reason from the engine, next to the garage's gross estimate.
7. Refresh on focus and via a manual button; no websockets, so the demo is honest about when data was last read.

**Ops (`:3001`)**

1. Queue, oldest submission first by default: search claim/policy/registration/holder, filter by status or claim type, switch to newest, see status counts. Dense table on desktop, cards on small screens.
2. Claim detail: declared facts, documents (required vs received vs derived), estimate lines + gross total, uploaded photos, and the full audit trail including internal notes.
3. Review form: change status, set the next action owner/type/text, add a public message, add an internal note. One save creates one `STATUS_CHANGED`/`ACTION_UPDATED`/`MESSAGE_ADDED`/`INTERNAL_NOTE` event; changing status resets reminder counters and sends a default public message when none is given.
4. Engine decision card: the rule that fired (for example `R7`), its reason, the estimated payout, NCB at stake, flags with reasons, and the notifications queued for the customer. Claims filed before automation show that a reviewer set their status by hand.
5. Reset demo (confirmation dialog): restores the 13 seed claims and deletes claims, photos, events and sessions created since. Only available when `DEMO_MODE=true`.

New claims are triaged on filing: the rules engine checks documents, computes flags and the estimated payout, and stores the status, next action, flags and customer notifications in the same transaction. The SLA job (called with a `now`, on demand) sends reminders, auto-closes silent claims and alerts ops on review breaches. Notification delivery stays out of scope: the outbox records what *would* be sent.

## API

Base URL: `http://localhost:8000`. In Docker, the apps call the same paths under `/api` on their own origin (nginx proxies to the backend), so the examples work either way. Interactive schema: `/docs`, raw schema: `/openapi.json`.

All errors use FastAPI's shape: `{"detail": "Human-readable message"}` or `{"detail": [{...validation errors...}]}`. Relevant statuses: `401` session missing/expired, `404` unknown policy/claim/photo, `409` duplicate claim ID or policy mismatch, `413` photo too large, `422` invalid input, `400` general validation.

Money: every `*_inr` value is a whole number of rupees. The database stores paise.

### Shared shapes

```jsonc
// PolicySummary
{
  "policy_no": "MP-1001", "holder_first_name": "Arjun", "city": "Bengaluru",
  "make_model": "Hyundai i20", "reg_no": "KA-01-AB-1234",
  "first_registration_date": "2024-08-10", "idv_inr": 650000,
  "start_date": "2026-08-10", "end_date": "2027-08-09",
  "zero_dep_addon": true, "ncb_percent": 20
}

// GarageSummary
{ "garage_id": "G-01", "name": "Silk Board Motors", "city": "Bengaluru", "network": true }

// NextAction
{ "owner": "ops", "type": "review_claim", "text": "Review the evidence and decide the next step." }

// DocumentStatus
{ "document_type": "RC", "label": "Registration certificate",
  "source": "declared", "submitted": true, "required": true }

// EstimateLine
{ "item": "Rear bumper", "part_type": "plastic", "part_type_label": "Plastic", "amount_inr": 9000 }

// Photo
{ "photo_id": "PH-17f2b41f0534", "filename": "rear-bumper.jpg", "media_type": "image/jpeg",
  "size_bytes": 183402, "uploaded_at": "2026-12-12T12:38:00",
  "url": "/api/customer/claims/CL-0201/photos/PH-17f2b41f0534" }

// TimelineEvent (customer responses always have internal_note: null)
{ "event_id": 12, "occurred_at": "2026-12-12T12:39:00", "actor": "ops",
  "event_type": "STATUS_CHANGED", "from_status": "MANUAL_REVIEW", "to_status": "DOCS_PENDING",
  "public_message": "We still need the registration certificate.", "internal_note": null }
```

`ClaimStatus` is one of: `MANUAL_REVIEW`, `DOCS_PENDING`, `SENIOR_REVIEW`, `CUSTOMER_CONFIRMATION_PENDING`, `FAST_TRACK_APPROVED`, `APPROVED`, `SETTLED`, `REJECTED`, `REJECT_RECOMMENDED`, `AUTO_CLOSED`.

`ClaimType`: `accident`, `theft`, `flood`, `glass`. `PartType`: `metal`, `plastic`, `glass`, `paint`, `labour`, `total`.

### Meta

| Method | Path | Request | Response |
| --- | --- | --- | --- |
| `GET` | `/api/health` | — | `{"status": "ok"}` |
| `GET` | `/api/config` | — | demo flag, `demo_today`, claim types with required documents, document/part/next-action vocabularies, `max_upload_bytes`, `max_photos_per_claim` |

```bash
curl http://localhost:8000/api/health
curl http://localhost:8000/api/config
```

### Customer

| Method | Path | Request | Response |
| --- | --- | --- | --- |
| `POST` | `/api/customer/policy-lookup` | `{"policy_no": "MP-1001", "registration": "KA-01-AB-1234"}` | `{"policy": PolicySummary}` + `claimdesk_session` cookie |
| `GET` | `/api/customer/session` | cookie | `{"policy": PolicySummary}` or `401` |
| `POST` | `/api/customer/logout` | cookie | `204`, cookie cleared |
| `GET` | `/api/garages` | — | `[GarageSummary]` |
| `POST` | `/api/claims` | `ClaimCreate` | `201 FiledClaim` |
| `GET` | `/api/customer/claims` | cookie | `[CustomerClaimSummary]`, newest first |
| `GET` | `/api/customer/claims/{claim_id}` | cookie | `CustomerClaimDetail` or `404` |
| `POST` | `/api/customer/claims/{claim_id}/photos` | `multipart/form-data`, repeated `files` | `201 PhotoUploadResponse` |
| `GET` | `/api/customer/claims/{claim_id}/photos/{photo_id}` | cookie | image bytes |
| `GET` | `/api/claims/{claim_id}/status` | — | `ClaimStatusLookup` or `404`; no session, no personal data |

`ClaimCreate` (both the customer form shape and the supplied practice-claim shape are accepted):

```jsonc
{
  "claim_id": "CL-9001",              // optional; duplicate -> 409
  "policy_no": "MP-1001",             // optional when the session already names a policy
  "garage_id": "G-01",                // required unless claim_type is "theft"; ignored for theft
  "claim_type": "accident",
  "incident_date": "2026-12-01",
  "description": "Rear bumper and boot lid dented while parked.",
  "reported_at": "2026-12-12T10:00:00", // optional; defaults to now
  "declarations": {
    "driver_had_valid_licence": true,
    "alcohol_involved": false,
    "commercial_use": false,
    "cause": "collision"
  },
  "documents_submitted": ["RC", "DRIVING_LICENCE"],
  "estimate": [
    { "item": "Rear bumper", "part_type": "plastic", "amount_inr": 14500 }
  ]
}
```

`PHOTOS` in `documents_submitted` counts as a submitted B1 document; real uploads also count. `FiledClaim` returns `claim_id`, `status`, `flags`, `estimated_payable_inr`, `missing_documents`, `notifications`, `status_label`, `next_action`, `policy_no`, `garage`, `created_at`. The engine picks `FAST_TRACK_APPROVED`, `DOCS_PENDING`, `MANUAL_REVIEW`, `SENIOR_REVIEW`, `CUSTOMER_CONFIRMATION_PENDING` or `REJECT_RECOMMENDED`; a rejection is a recommendation for ops and never sends the customer a rejection message. `notifications` lists the outbox templates queued with the claim. For theft claims `garage` is `null` and any supplied `garage_id` is discarded, because a stolen vehicle has no repairing garage. `ClaimStatusLookup` returns `claim_id`, `claim_type`, `claim_type_label`, `status`, `status_label`, `status_updated_at`, `next_action`, `timeline` (public events without `internal_note`), `created_at` and `updated_at`.

```bash
# 1. Verify the policy and keep the session cookie.
curl -c cookies.txt -X POST http://localhost:8000/api/customer/policy-lookup \
  -H "Content-Type: application/json" \
  -d '{"policy_no":"MP-1001","registration":"KA-01-AB-1234"}'

# 2. File a claim.
curl -b cookies.txt -X POST http://localhost:8000/api/claims \
  -H "Content-Type: application/json" \
  -d '{
    "garage_id":"G-01",
    "claim_type":"accident",
    "incident_date":"2026-12-01",
    "description":"Rear bumper dented while parked outside the office.",
    "declarations":{"driver_had_valid_licence":true,"alcohol_involved":false,"commercial_use":false},
    "documents_submitted":["RC"],
    "estimate":[{"item":"Rear bumper","part_type":"plastic","amount_inr":14500}]
  }'

# 3. Upload a photo and read the tracker.
curl -b cookies.txt -X POST http://localhost:8000/api/customer/claims/CL-0201/photos \
  -F "files=@/path/to/damage.jpg"
curl -b cookies.txt http://localhost:8000/api/customer/claims

# 4. Read the public status without the session.
curl http://localhost:8000/api/claims/CL-0201/status
```

`PhotoUploadResponse` returns `claim_id`, `status`, `status_label`, `next_action`, `photos`. An upload re-checks the B1 document checklist: while documents are still missing the claim stays `DOCS_PENDING` with an updated customer action; once complete it moves to `MANUAL_REVIEW` for ops. Photo rules: JPEG/PNG/WebP only, 5 MB per file, at most 10 per claim, maximum 5 files per request, and every file must actually decode.

### Ops

| Method | Path | Request | Response |
| --- | --- | --- | --- |
| `GET` | `/api/ops/claims` | query: `q`, `status`, `claim_type`, `sort=oldest\|newest` | `OpsQueueResponse` |
| `GET` | `/api/ops/claims/{claim_id}` | — | `OpsClaimDetail` |
| `PATCH` | `/api/ops/claims/{claim_id}` | `ClaimUpdate` | `OpsClaimDetail` |
| `GET` | `/api/ops/claims/{claim_id}/photos/{photo_id}` | — | image bytes |

`OpsQueueResponse` is `{"items": [OpsQueueRow], "total": 13, "counts_by_status": {"SETTLED": 4, ...}}`. Rows carry `claim_id`, `policy_no`, `holder_first_name`, `make_model`, `reg_no`, `claim_type`, `claim_type_label`, `status`, `status_label`, `next_action`, `garage_name`, `submitted_at`, `photo_count`, `garage_repair_estimate_inr`. `garage_name` is `null` for theft claims.

`OpsClaimDetail` adds `policy`, `garage`, `incident_date`, `reported_at`, `description`, `status_updated_at`, `declarations`, `documents`, `estimate_lines`, `garage_repair_estimate_inr`, `approved_amount_inr`, `photos`, `timeline`, `created_at`, `updated_at`.

`ClaimUpdate` — at least one field must actually change, otherwise `422`:

```jsonc
{
  "status": "DOCS_PENDING",
  "next_action_owner": "customer",       // "customer" | "ops" | null
  "next_action_type": "provide_documents",
  "next_action_text": "Upload the registration certificate.",
  "public_message": "We still need the RC to finish the review.",
  "internal_note": "RC missing; customer called, no answer."
}
```

A status change writes a `STATUS_CHANGED` event, resets `reminders_sent`/`last_reminder_at`, and uses the default public wording for that status when `public_message` is omitted. `next_action_owner: null` clears the action; changing status does not compute a new next action for you.

```bash
curl "http://localhost:8000/api/ops/claims?status=DOCS_PENDING&sort=oldest"

curl -X PATCH http://localhost:8000/api/ops/claims/CL-0111 \
  -H "Content-Type: application/json" \
  -d '{
    "status":"SENIOR_REVIEW",
    "next_action_owner":"ops",
    "next_action_type":"review_claim",
    "next_action_text":"Review the estimate before approval.",
    "public_message":"We have what we need and are checking the estimate.",
    "internal_note":"Estimate looks high for a bumper; senior review."
  }'
```

### Admin

| Method | Path | Request | Response |
| --- | --- | --- | --- |
| `POST` | `/api/admin/reset` | optional `{}` | `{"ok": true}`; `404` outside demo mode |
| `POST` | `/api/admin/run-sla` | `{"now": "2026-12-12T18:00:00"}`, `now` optional | `{"actions": [{"claim_id", "action"}]}` |

```bash
curl -X POST http://localhost:8000/api/admin/reset -H "Content-Type: application/json" -d '{}'

curl -X POST http://localhost:8000/api/admin/run-sla -H "Content-Type: application/json" \
  -d '{"now":"2026-12-12T18:00:00"}'
```

Reset restores the 13 seed claims exactly as supplied (statuses, timestamps, reminder counters, approved amounts, seed IDs) and deletes every claim, photo, event and session created in the demo.

`run-sla` applies the B5 playbook for one instant: `REMINDER_SENT` for `DOCS_PENDING` claims due a reminder (72 hours since the last contact, fewer than 3 sent), `AUTO_CLOSED` after 3 reminders plus 15 days of silence, and `SLA_BREACH` to the ops lead when a claim sits in review past 48 hours. Breach alerts fire once per review stint; reminders and auto-close are naturally one-shot. Every action writes its outbox row and audit event in the same transaction.

## Configuration

Copy `.env.example` to `.env` and change what you need. Docker Compose reads it; local runs use the same variable names.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DEMO_MODE` | `true` | Enables `/api/admin/reset` and the reset button |
| `DEMO_TODAY` | `2026-12-12` | Fixed "today" for dates and cover checks |
| `SESSION_TTL_MINUTES` | `240` | Customer session lifetime |
| `TZ` | `Asia/Kolkata` | Timezone for new naive timestamps in Docker |
| `MAX_UPLOAD_BYTES` | `5242880` | Per-photo limit |
| `MAX_PHOTOS_PER_CLAIM` | `10` | Per-claim photo limit |
| `MAX_FILES_PER_UPLOAD` | `5` | Files per upload request |
| `DB_PATH` | `backend/var/claimdesk.db` | SQLite file |
| `DATA_DIR` | `data/` | Seed JSON directory |

## Checks

```bash
cd backend && uv run pytest                 # 79 tests
cd backend && uv run ruff check app tests
cd backend && uv run ruff format --check app tests

cd customer && npm run lint && npm test && npm run build
cd ops && npm run lint && npm test && npm run build
```

The backend suite covers seeding/reset, queue filters and ordering, session scoping, filing (both request shapes), duplicate IDs, photo validation and serving, timeline visibility, PATCH behaviour, the pricing math, the B1/B2/B3 rules, the SLA boundaries, and the seven supplied practice claims end to end. Frontend tests cover filing validation/payload conversion and the ops PATCH builder.

## Scope: Level 1 flows plus Level 2 phases 1–3

Built: two apps, one backend, SQLite persistence, the 13 supplied claims, policy+registration session, filing, photo upload with validation, derived documents, public timeline, internal notes, manual status/next-action updates, audit events, queue search/filter/sort, demo reset. The Level 2 rules engine adds B1 document checks, B2 flags, B3 triage, depreciation/IDV/NCB payout math, persisted flags, a notification outbox and the B5 SLA job, applied to newly filed claims in one transaction. Ops sees the engine's decision and why; customers see the payout estimate.

Deliberately not built yet: notification delivery, claim assignment, reporting, and auth/roles beyond the demo session.

The supplied `check_practice.py` now passes all 7 practice claims, including the `POST /api/admin/run-sla` call. The SLA job runs on demand with a given `now` (the contract's shape); there is no background scheduler, so a cron or the demo operator can poll the endpoint — repeat calls never repeat actions.

## Repository layout

```
backend/
  app/
    config.py          # env + fixed demo today
    db.py              # SQLite connection, schema, migrations, seed import
    domain.py          # statuses, labels, document matrix, vocabularies
    schemas.py         # every request/response model
    features/
      admin/           # demo reset
      automation/      # Level 2 rules: pricing, flags, triage, outbox
      claims/          # filing, photos, queue, serializers, PATCH events
      policies/        # policy and garage lookups
      sessions/        # cookie session lifecycle
    routes/            # customer.py, ops.py, admin.py
  tests/               # pytest suite
  Dockerfile
customer/              # Vite + React customer app
ops/                   # Vite + React ops app
data/                  # supplied policies.json, garages.json, seed_claims.json
compose.yaml           # backend + two static frontends
```
