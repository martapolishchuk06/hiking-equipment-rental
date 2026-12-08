# AI log

One short entry per lab — a few honest lines are enough.
If you did not use AI in a lab, write one line instead: "Lab 2 — AI not used."
Never give an AI tool passwords, keys or other people's personal data.

## Lab 1 — 2026-12-06

| | |
|---|---|
| **Tool** | Gemini |
| **What I asked** | Shared the starter templates (`README.md`, `docs/1-requirements/README.md`, `docs/ai-log.md`) and the lab checklist; asked to translate and explain the task requirements in Ukrainian and create a step-by-step plan for modeling the TrailGear hiking equipment rental system. |
| **What I accepted** | The step-by-step workflow, the two human roles (`Customer`, `Shop Assistant`), the external `Payment Provider` system, the 6 user-goal use cases, and the 8-step main scenario with extensions `4a`, `4b`, and `6a`, which I verified by rendering the `.svg` diagram in PlantUML and checking every point of the Lab 1 checklist. |
| **What I rejected, and why** | Rejected an earlier version of the root `README.md` that replaced the starter's relative links (`docs/1-requirements/README.md`), and refined the rental lifecycle to start with `PendingPayment` so the 30-minute payment timeout (`BR-3`) is accurately modeled. |

## Lab 2 — 2026-12-06

| | |
|---|---|
| **Tool** | Gemini |
| **What I asked** | Shared the Lab 2 starter `README.md` template and checklist; asked for a simpler explanation of how to write the Mermaid class diagram and ERD code, as well as the mapping rules for the TrailGear system. |
| **What I accepted** | The domain classes (`Customer`, `ShopAssistant`, `EquipmentItem`, `Rental`, `RentalItem`, `Payment`, `RentalStatus`), their associations, the relational ERD with PK/FK/UK constraints, and the mapping table, which I verified against every point of the Lab 2 checklist and by rendering both Mermaid diagrams on GitHub. |
| **What I rejected, and why** | Rejected storing derived attributes (`totalPrice`, `totalDeposit`) and replaced a composition line with a standard association after checking the Lab 2 checklist rules, and adjusted the ERD cardinality on `shop_assistants` to `|o--o{` to match `0..1`. |

## Lab 3 — 2026-12-08

| | |
|---|---|
| **Tool** | Gemini |
| **What I asked** | Shared the Lab 3 template and checklist; asked for a step-by-step plan and clear rules to structure the sequence diagram, state machine, and state-event table for `UC2 Reserve Equipment` and `Rental`. |
| **What I accepted** | The structural approach and Mermaid syntax templates for building the `UC2` sequence diagram, the 6-state `Rental` state machine, the state-event table layout, and the findings format, which I adapted to my domain and verified on GitHub. |
| **What I rejected, and why** | Rejected sequence shortcuts without `200 OK` replies or skipping `Web App`, and added a self-transition on `Cancelled` for late payments (`F2`) to match the checklist. |

## Lab 4 — 2026-12-08

| | |
|---|---|
| **Tool** | Gemini |
| **What I asked** | Shared the Lab 4 template, `workspace.dsl`, and checklist; asked for guidance on Structurizr DSL syntax and ADR structure to build the C4 diagrams and architecture decision for TrailGear. |
| **What I accepted** | Explanations of Structurizr DSL syntax rules and the ADR-001 section structure, which I used to write the `workspace.dsl` code, render the views in Structurizr Playground, and export `context.svg` and `containers.svg`. |
| **What I rejected, and why** | Rejected adding a separate Redis container to keep the 3 core containers from Lab 3 while enforcing concurrency and expiry rules inside PostgreSQL and FastAPI. |

## Lab 5 — 2026-12-08

| | |
|---|---|
| **Tool** | Gemini |
| **What I asked** | Asked for explanations of FastAPI + SQLite setup, centralized state machine design, `pytest` structure, and the model-vs-code comparison table. |
| **What I accepted** | Explanations of FastAPI routing, SQLite schema, `apply_transition` logic, and `pytest` patterns, which I used to write and verify the code and Lab 5 report. |
| **What I rejected, and why** | Rejected a separate PostgreSQL server and real payment gateway integration, using SQLite and a simulated checkout URL so the app runs locally without extra setup. |