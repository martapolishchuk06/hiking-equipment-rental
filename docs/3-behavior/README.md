# Lab 3 — Behavior

## Sequence diagram: UC2 Reserve Equipment

```mermaid
sequenceDiagram
    actor Customer
    participant Web as Web App
    participant API
    participant DB as Database
    participant Pay as Payment Provider

    Customer->>Web: select gear, dates, and submit booking
    Web->>API: POST /rentals (items, startDate, endDate)
    API->>DB: count active/pending rentals & check stock availability
    DB-->>API: rentalCount, availableStock

    alt rentalCount >= 3 or requestedQty > availableStock
        API-->>Web: 409 Conflict (limit exceeded or insufficient stock)
        Web-->>Customer: display availability or limit error
    else eligible and stock available
        API->>DB: insert Rental (status = PendingPayment, expiresAt = +30m) & RentalItems
        DB-->>API: rentalId
        API->>Pay: POST /sessions (rentalId, depositAmount)
        Pay-->>API: paymentUrl
        API-->>Web: 201 Created (rentalId, paymentUrl)
        Web-->>Customer: redirect to Payment Provider

        Customer->>Pay: enter payment details
        alt payment declined or timed out
            Pay-->>Customer: redirect back (payment failed)
            Pay->>API: POST /webhooks/payment (status = failed)
            API->>DB: update Rental status = Cancelled
            DB-->>API: updated
            API-->>Pay: 200 OK
            Customer->>Web: view booking status
            Web->>API: GET /rentals/{rentalId}
            API-->>Web: 200 OK (status = Cancelled)
            Web-->>Customer: show payment failed / reservation cancelled
        else payment confirmed within 30 min
            Pay-->>Customer: redirect back (payment submitted)
            Pay->>API: POST /webhooks/payment (status = succeeded, providerRef)
            API->>DB: insert Payment (isConfirmed = true) & update Rental status = Reserved
            DB-->>API: saved
            API-->>Pay: 200 OK
            Customer->>Web: view booking status
            Web->>API: GET /rentals/{rentalId}
            API-->>Web: 200 OK (status = Reserved)
            Web-->>Customer: show reservation confirmation
        end
    end
```

How it follows the use case:

| Use case | In the diagram |
|---|---|
| Steps 1–4 (select gear, dates, check 3-rental limit & stock availability) | `Customer->>Web`, `Web->>API: POST /rentals`, `API->>DB: count... & check stock` |
| Extensions 4a & 4b (insufficient stock or > 3 active rentals) | First `alt` branch (`rentalCount >= 3 or requestedQty > availableStock` → `409 Conflict`) |
| Steps 5–6 (create `PendingPayment` rental with 30-min expiry and request deposit) | `API->>DB: insert Rental`, `API->>Pay: POST /sessions`, redirect to `Pay` |
| Extension 6a (payment failed or 30-minute timer expired) | Nested `alt` branch (`payment declined or timed out` → webhook updates status to `Cancelled`) |
| Steps 7–8 (deposit confirmed, `Payment` recorded, status becomes `Reserved`) | Nested `else` branch (`payment confirmed within 30 min` → webhook inserts `Payment` & sets `Reserved`) |

## State machine: Rental

```mermaid
stateDiagram-v2
    direction LR
    [*] --> PendingPayment : createBooking [stock available & activeRentals < 3]
    PendingPayment --> Reserved : confirmPayment [within 30 min] / record Payment
    PendingPayment --> Cancelled : paymentTimeout [30 min elapsed] / release hold
    PendingPayment --> Cancelled : cancelByCustomer
    Reserved --> Active : issueGear [on or after startDate] / assign ShopAssistant
    Reserved --> Cancelled : cancelByCustomer / initiate deposit refund
    Active --> Returned : returnGear [no damage] / release deposit
    Active --> Overdue : dueDatePassed [currentDate > endDate] / flag late fee
    Overdue --> Returned : returnGear / settle late fee & deposit
    Cancelled --> Cancelled : confirmPayment / reject & refund late payment
    Returned --> [*]
    Cancelled --> [*]
```

The states are the values of the enumeration `RentalStatus` in the [class diagram](../2-structure/README.md).

## State-event table

Every state meets every event. A cell says what happens: **→ State** (a transition), **reject** (the user gets an
error, nothing changes), **ignore** (nothing changes, no error) or **n/a** (the event cannot occur in this state).
No cell stays empty.

| State \ Event | `confirmPayment` | `paymentTimeout` | `cancelByCustomer` | `issueGear` | `dueDatePassed` | `returnGear` |
|---|---|---|---|---|---|---|
| **PendingPayment** | → **Reserved** (if within 30 min); else reject | → **Cancelled** | → **Cancelled** | reject | n/a | reject |
| **Reserved** | ignore (duplicate webhook) | n/a | → **Cancelled** | → **Active** (if on/after `startDate`); else reject | n/a | reject |
| **Active** | ignore | n/a | reject | reject | → **Overdue** | → **Returned** |
| **Overdue** | ignore | n/a | reject | reject | ignore | → **Returned** |
| **Returned** | ignore | n/a | reject | reject | n/a | reject |
| **Cancelled** | reject (trigger refund) | ignore | ignore | reject | n/a | reject |

## Findings

| # | Cell | What the table showed | Decision |
|---|---|---|---|
| **F1** | **Reserved × `confirmPayment`** | Payment gateways often retry webhook notifications, which could trigger an error if treated as invalid. | Set the cell to **ignore** (idempotent handling) so duplicate payment confirmations leave the `Reserved` rental untouched without raising an error. |
| **F2** | **Cancelled × `confirmPayment`** | A customer might complete payment right after the 30-minute window expired and the rental transitioned to `Cancelled`. | Set the cell to **reject (trigger refund)** and added a self-transition on `Cancelled` in the state machine so late payments do not reactivate expired bookings and are refunded automatically. |
| **F3** | **Active × `cancelByCustomer`** | Once gear has been physically handed over (`Active`), self-service cancellation in the web app would leave inventory unaccounted for. | Set the cell to **reject**; the customer must physically return the gear (`returnGear`) to close the rental. |

## Tests that follow from the model (optional now — you automate at least one in Lab 5)

| Test | Events | Expected | Covers |
|---|---|---|---|
| TC1 | `createBooking` → `confirmPayment` → `issueGear` → `returnGear` | Rental transitions `PendingPayment` → `Reserved` → `Active` → `Returned` | the main path |
| TC2 | `createBooking` → `issueGear` (while still `PendingPayment`) | Action is rejected with an error; rental stays in `PendingPayment` | a "reject" cell |
| TC3 | `createBooking` → `paymentTimeout` → `confirmPayment` | Rental becomes `Cancelled` on timeout; late `confirmPayment` is rejected and refunded | F2 boundary case |
