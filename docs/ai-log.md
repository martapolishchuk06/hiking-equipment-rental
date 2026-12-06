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
