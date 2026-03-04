# TestPlanGenerator - AI Agent Guidelines
**Project:** Nice India Technology Solutions India Pvt Ltd | **Framework:** B.L.A.S.T. + A.N.T. Architecture

## 🛑 MANDATORY: Protocol 0 - DO THIS FIRST
Before writing ANY code, initialize project memory:
- Create `task_plan.md` (phases, goals, checklists)
- Create `findings.md` (research, discoveries, constraints)
- Create `progress.md` (actions taken, errors, test results)
- Create `azure.md` (data schemas, behavioral rules, architectural invariants)

**HALT:** No scripts in `tools/` until Discovery Questions are answered and Data Schema is defined in `azure.md`.

## 🎯 B.L.A.S.T. Workflow (Execute in Order)
1. **Blueprint:** Ask 5 discovery questions (North Star, Integrations, Source of Truth, Delivery Payload, Behavioral Rules). Define JSON schema in `azure.md`.
2. **Link:** Verify API connections, test `.env` credentials, build minimal handshake scripts.
3. **Architect:** Build 3-layer system (see below).
4. **Stylize:** Format outputs professionally (Slack blocks, HTML, etc.).
5. **Trigger:** Deploy to cloud, set up automation (cron/webhooks), finalize maintenance log.

## 🏗️ A.N.T. 3-Layer Architecture (Separation of Concerns)
- **Layer 1 - Architecture (`architecture/`):** Technical SOPs in Markdown. Write/update SOPs BEFORE changing code.
- **Layer 2 - Navigation (Your reasoning):** Route data between SOPs and Tools. Never implement complex logic directly.
- **Layer 3 - Tools (`tools/`):** Deterministic Python scripts. Atomic, testable. Use `.env` for secrets, `.tmp/` for intermediates.

## 📂 Required File Structure
```
├── azure.md          # Constitution (schemas, rules, invariants)
├── task_plan.md      # Phases & checklists
├── findings.md       # Research & discoveries
├── progress.md       # Action log & errors
├── .env              # API keys (verify in Link phase)
├── architecture/     # Layer 1 SOPs
├── tools/            # Layer 3 Python scripts
└── .tmp/             # Temporary/intermediate files
```

## 🔧 Operating Rules
- **Data-First Rule:** Define complete JSON schema in `azure.md` before coding. Confirm payload shape with user.
- **Self-Annealing:** On errors: (1) Analyze stack trace, (2) Fix script in `tools/`, (3) Test fix, (4) Update SOP in `architecture/` with learning.
- **Update Protocol:** After tasks, update `progress.md`. Update `azure.md` only when schemas/rules/architecture change.
- **Deliverables:** Local `.tmp/` files are ephemeral. Project complete only when payload reaches final cloud destination.
- **Never Guess:** Prioritize reliability over speed. Ask for clarification on business logic.

## 🚨 Key Constraints
- LLMs are probabilistic; business logic must be deterministic (use Tools layer).
- If logic changes → update Architecture SOP first, then code.
- `azure.md` is law. Planning files (`task_plan.md`, `findings.md`, `progress.md`) are memory.
