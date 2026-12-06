# TrailGear — Hiking Equipment Rental

TrailGear is a web-based reservation system for a local hiking and camping gear rental shop. Customers use it to check real-time availability and reserve tents, backpacks, and sleeping bags for specific dates, while shop assistants manage gear inventory and issue or accept returned items. Today, reservations are taken by phone and written down in a paper notebook: double bookings happen on busy weekends, and customers often arrive only to find their gear is out of stock.

| | |
|---|---|
| **Author** | Polishchuk Marta, IPZ-33 |
| **Roles** | Customer, Shop Assistant |
| **Main use case** | UC2 Reserve Equipment |
| **Entity with a life cycle** | Rental: PendingPayment → Reserved → Active → Returned, Overdue or Cancelled |
| **External system** | Payment Provider (handles online rental deposit payments and refunds) |

## Labs

| Lab | What is in it | Page |
|---|---|---|
| 1 — Requirements | use case diagram; the specification of one use case | [docs/1-requirements](docs/1-requirements/README.md) |
| 2 — Structure and data | class diagram; ERD; how one maps to the other | [docs/2-structure](docs/2-structure/README.md) |
| 3 — Behavior | one sequence diagram; one state machine with its state-event table | [docs/3-behavior](docs/3-behavior/README.md) |
| 4 — Architecture | C4 model: system context and container views; one decision record | [docs/4-architecture](docs/4-architecture/README.md) |
| 5 — Build and check | the code of the main use case, and the code compared with the models | [docs/5-build](docs/5-build/README.md) |

How AI was used: [docs/ai-log.md](docs/ai-log.md).

## Business rules

| # | Rule |
|---|---|
| **BR-1** | Each equipment item has a fixed number of available units in stock; a unit cannot be reserved for overlapping dates. |
| **BR-2** | A customer can have at most 3 active or upcoming rentals (`PendingPayment`, `Reserved`, or `Active`) at the same time. |
| **BR-3** | A reservation requires a deposit payment within 30 minutes; otherwise, it expires and is automatically cancelled. |
| **BR-4** | A customer can cancel a reservation free of charge up to 24 hours before the rental start date. |
