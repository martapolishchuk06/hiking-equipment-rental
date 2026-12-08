# Lab 4 — Architecture

The model is one text file: [workspace.dsl](workspace.dsl) (Structurizr DSL). Both pictures below are **views of that
one model**, exported from it.

## System context view

![System context view](context.svg)

## Container view

![Container view](containers.svg)

| Container | Technology | What it is responsible for |
|---|---|---|
| **Web App** | HTML, CSS, JavaScript | Renders the equipment catalog, booking forms, and customer/staff dashboards in the browser, and redirects customers to the Payment Provider for deposit checkout. |
| **API** | Python (FastAPI) | Exposes REST endpoints for bookings and returns, enforces the 3-active-rental limit and stock availability inside database transactions, handles 30-minute hold expirations, and processes idempotent payment webhooks. |
| **Database** | PostgreSQL | Persists relational tables (`customers`, `shop_assistants`, `equipment_items`, `rentals`, `rental_items`, `payments`) with foreign keys, unique constraints, and row-level locking to prevent double-booking. |

## ADR-001 — Use PostgreSQL row-level locking and idempotent webhooks for deposit-backed reservations

**Status:** accepted

**Context.** In `UC2 Reserve Equipment` (Lab 1 and Lab 3), two customers can try to book the last tent at the same time, and a customer must not exceed 3 active or pending rentals. Additionally, deposit confirmation arrives asynchronously from the `Payment Provider` (`POST /webhooks/payment` in Lab 3), where network retries can deliver duplicate events or a payment can arrive after the 30-minute `PendingPayment` window has expired (`F1` and `F2` in Lab 3).

**Decision.** The **API** validates the 3-rental limit and locks candidate `equipment_items` rows inside a single **PostgreSQL** transaction (`SELECT ... FOR UPDATE`) when creating a `PendingPayment` rental with an `expires_at` timestamp, and processes `Payment Provider` callbacks via an idempotent webhook endpoint keyed by `provider_ref` (`UK` on `payments` in Lab 2).

**Consequences.**

- ✓ Prevents double-booking race conditions and enforces the 3-rental cap reliably without introducing a separate distributed lock service.
- ✓ Safely ignores duplicate payment webhooks (`Reserved × confirmPayment`) and automatically triggers refunds for late payments (`Cancelled × confirmPayment`).
- ✗ Adds database row-lock contention under heavy concurrent booking spikes and requires a periodic cleanup check in the **API** to transition expired `PendingPayment` rows to `Cancelled`.

**Alternatives that were rejected.** We rejected synchronous blocking calls from the **API** to wait for the customer to finish checkout on the `Payment Provider` page, because holding an HTTP connection and database lock open for up to 30 minutes would exhaust worker threads and lock inventory for other customers. We also rejected adding a separate Redis cache/lock container, as **PostgreSQL** already handles the expected shop load with fewer moving parts.

**Where this decision is visible in the models.** In Lab 2, the `payments` table includes `provider_ref UK` and `rentals` includes `expires_at`. In Lab 3, the `UC2` sequence diagram uses `POST /webhooks/payment` returning `200 OK`, and the state machine handles duplicate and late `confirmPayment` events on `Reserved` and `Cancelled`. In Lab 4, the **Database** container uses `PostgreSQL` and receives `Webhook / HTTPS` notifications into the **API** container.
