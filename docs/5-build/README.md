# Lab 5 — Build and check

## What was built

The **UC2 Reserve Equipment** workflow was implemented end-to-end as a FastAPI REST API (`POST /rentals`, `POST /webhooks/payment`, `POST /rentals/{rental_id}/transition`, and `GET /rentals/{rental_id}`) backed by a persistent SQLite database (`trailgear.db`) enforcing the domain rules and state machine transitions.

| File | What it is | Model it follows |
|---|---|---|
| `src/database.py` | SQLite schema creation (`customers`, `shop_assistants`, `equipment_items`, `rentals`, `rental_items`, `payments`) and initial seed data | Lab 2 ERD and Class Diagram |
| `src/state_machine.py` | `RentalStatus` enumeration, transition lookup table, and single `apply_transition` decision function | Lab 3 State Machine and State-Event Table |
| `src/main.py` | FastAPI endpoints for creating rentals, enforcing the 3-rental limit and stock availability, handling idempotent payment webhooks, and inspecting rentals | Lab 1 UC2, Lab 3 Sequence Diagram, Lab 4 Container Diagram (`Web App / API` + `Database`) |
| `tests/test_rentals.py` | Automated `pytest` suite verifying allowed transitions, idempotent duplicate webhooks, refused transitions, and rejected bookings leaving the database untouched | Lab 3 State-Event Table & Test Cases (`TC1`, `TC2`) |

## How to run it

Install **Python 3.11+** (tested on Python 3.14), create and activate a virtual environment, and install the dependencies listed in `requirements.txt`:

```bash
python -m venv .venv
```

```bash
.venv\Scripts\activate
```

```bash
python -m pip install -r requirements.txt
```

Start the program (API server):

```bash
python -m uvicorn src.main:app --reload
```

Run the automated tests:

```bash
python -m pytest -v
```

**Example 1 — Main success scenario (`POST /rentals` followed by `POST /webhooks/payment`):**

Request (`POST http://127.0.0.1:8000/rentals`):
```json
{
  "customer_id": 1,
  "start_date": "2026-07-10",
  "end_date": "2026-07-12",
  "items": [{ "equipment_item_id": 1, "quantity": 1 }]
}
```

Response (`201 Created`):
```json
{
  "rental_id": 1,
  "status": "PendingPayment",
  "expires_at": "2026-07-01T14:30:00+00:00",
  "deposit_amount": 100.0,
  "payment_url": "[https://payments.example.test/checkout/1](https://payments.example.test/checkout/1)"
}
```

Payment confirmation webhook (`POST http://127.0.0.1:8000/webhooks/payment`):
```json
{
  "rental_id": 1,
  "status": "succeeded",
  "provider_reference": "pay_ref_001"
}
```

Response (`200 OK`):
```json
{
  "rental_id": 1,
  "status": "Reserved"
}
```

**Example 2 — Refused extension (customer already has 3 active/upcoming rentals, Extension 4b):**

Request (`POST http://127.0.0.1:8000/rentals`):
```json
{
  "customer_id": 1,
  "start_date": "2026-08-20",
  "end_date": "2026-08-22",
  "items": [{ "equipment_item_id": 2, "quantity": 1 }]
}
```

Response (`409 Conflict` — nothing is written to `rentals` or `rental_items`):
```json
{
  "detail": "Customer already has 3 active or upcoming rentals"
}
```

## The state machine in the code

All state transitions are decided in a single function, `apply_transition`, inside **`src/state_machine.py`**:

```python
TRANSITIONS: dict[tuple[RentalStatus, str], RentalStatus | None] = {
    (RentalStatus.PENDING_PAYMENT, "confirmPayment"): RentalStatus.RESERVED,
    (RentalStatus.PENDING_PAYMENT, "paymentTimeout"): RentalStatus.CANCELLED,
    (RentalStatus.PENDING_PAYMENT, "cancelByCustomer"): RentalStatus.CANCELLED,
    (RentalStatus.RESERVED, "confirmPayment"): None,  # F1: idempotent duplicate webhook
    (RentalStatus.RESERVED, "cancelByCustomer"): RentalStatus.CANCELLED,
    (RentalStatus.RESERVED, "issueGear"): RentalStatus.ACTIVE,
    (RentalStatus.ACTIVE, "dueDatePassed"): RentalStatus.OVERDUE,
    (RentalStatus.ACTIVE, "returnGear"): RentalStatus.RETURNED,
    (RentalStatus.OVERDUE, "returnGear"): RentalStatus.RETURNED,
}

def apply_transition(current: RentalStatus, event: str) -> RentalStatus:
    """Resolve state transition in one place according to the Lab 3 state-event table."""
    if (current, event) not in TRANSITIONS:
        raise ValueError(f"Transition '{event}' is not allowed from state '{current.value}'")
    next_state = TRANSITIONS[(current, event)]
    return current if next_state is None else next_state
```

## Code against the models

Each row compares one thing in the models with the code. **Convergence** — the code is as designed.
**Divergence** — the code has something the models do not. **Absence** — the models have something the code does not.
Every difference has a decision: fix the code, fix the model, or accept it with a reason.

| # | In the models | In the code | Verdict | Decision |
|---|---|---|---|---|
| 1 | **Lab 1 (`UC2 Reserve Equipment`):** Customer selects gear and dates, system enforces the 3-rental limit and stock availability, creates a `PendingPayment` rental, and confirms deposit payment to reach `Reserved`. | `POST /rentals` validates stock and the 3-rental limit (`409 Conflict` on violation) and inserts `PendingPayment`; `POST /webhooks/payment` records `payments` and transitions to `Reserved`. | **Convergence** | Keep as implemented — matches the main flow and Extensions 4a/4b of UC2. |
| 2 | **Lab 2 (ERD):** Six tables (`customers`, `shop_assistants`, `equipment_items`, `rentals`, `rental_items`, `payments`) with exact snake_case column names and `RentalStatus` values. | `src/database.py` defines all six tables with identical table and column names and enforces foreign keys (`PRAGMA foreign_keys = ON`). | **Convergence** | Keep as implemented — schema and identifiers match Lab 2 1-to-1. |
| 3 | **Lab 3 (State Machine & Table):** `PendingPayment` $\rightarrow$ `Reserved` on `confirmPayment`, `Reserved` $\rightarrow$ `Active` on `issueGear`, `Active` $\rightarrow$ `Returned` on `returnGear`, and idempotent ignore on duplicate `confirmPayment` in `Reserved` (F1). | `TRANSITIONS` and `apply_transition` in `src/state_machine.py` implement these exact state-event transitions and raise `ValueError` (mapped to `409 Conflict`) on forbidden transitions. | **Convergence** | Keep as implemented — single decision point matches Lab 3. |
| 4 | **Lab 3 (Sequence Diagram):** API calls an external Payment Provider (`POST /sessions`) to obtain a checkout `paymentUrl` and later receives an asynchronous webhook. | `POST /rentals` returns a simulated `payment_url` string without making an outbound HTTP request to an external payment gateway. | **Absence** | **Accept with reason:** integrating a real external payment gateway requires merchant credentials and public callback URLs; returning a deterministic checkout URL and exposing `POST /webhooks/payment` preserves the exact contract for local testing. |
| 5 | **Lab 3 (State Machine guards):** `confirmPayment` checks `[within 30 min]`, `issueGear` checks `[on or after startDate]`, and `Cancelled × confirmPayment` triggers an automatic refund. | `apply_transition` checks `(current, event)` pairs without evaluating `expires_at` or `start_date` timestamps, and raises `409 Conflict` on late payment without calling a refund endpoint. | **Absence** | **Accept with reason:** keeping `apply_transition` as a pure `(state, event)` lookup keeps the state machine compact and deterministic; scheduled background expiration and refund payouts are out of scope for the core booking slice. |
| 6 | **Lab 4 (C4 Container Diagram):** Container architecture specifies a `Web App / API` container connected to a relational `Database` container (PostgreSQL). | Implemented as a Python FastAPI application connected to a file-based SQLite database (`trailgear.db`) via standard SQL queries. | **Divergence** | **Accept with reason:** SQLite requires zero external server setup so anyone cloning the repository can run the API and persistent database immediately, while keeping standard relational SQL compatible with PostgreSQL. |
| 7 | **Lab 3 & 4 (Additional endpoints):** Lab 3 shows `POST /rentals`, `POST /webhooks/payment`, and `GET /rentals/{rentalId}`. | `src/main.py` also exposes `POST /rentals/{rental_id}/transition` to trigger `issueGear`, `returnGear`, `cancelByCustomer`, and `paymentTimeout`. | **Divergence** | **Accept with reason:** added so automated tests and manual verification can exercise the full lifecycle (`Reserved` $\rightarrow$ `Active` $\rightarrow$ `Returned`) without building a separate staff UI. |

**What the comparison showed.** The core domain schema, business rules, and state transitions in `src/` converge closely with the models from Labs 1–4. The few differences are intentional simplifications for a self-contained runnable prototype—specifically using SQLite instead of a standalone PostgreSQL server, mocking the outbound payment session URL, and adding a transition endpoint to test the full rental lifecycle.
