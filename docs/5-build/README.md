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
