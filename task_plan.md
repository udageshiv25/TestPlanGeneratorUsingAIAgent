# 📋 Task Plan - TestPlanGenerator
**Project:** Nice India Technology Solutions India Pvt Ltd  
**Framework:** B.L.A.S.T. Protocol  
**Started:** February 14, 2026

---

## 🎯 Project Phases

### ✅ Phase 0: Initialization (COMPLETE)
**Goal:** Establish project memory and constitutional framework

- [x] Create `azure.md` (Project Constitution)
- [x] Create `task_plan.md` (This file)
- [x] Create `findings.md` (Research log)
- [x] Create `progress.md` (Execution log)
- [x] Complete Discovery Questions
- [x] Define Data Schemas in `azure.md`
- [x] Approve Blueprint

**Status:** Complete

---

### ✅ Phase 1: Blueprint (COMPLETE)
**Goal:** Define vision, logic, and data contracts

#### Checklist
- [x] Answer 5 Discovery Questions (from prompt.md)
- [x] Define JSON Data Schema (Input/Output)
- [x] Define Behavioral Rules
- [x] Define Architectural Invariants
- [x] Document tech stack decisions
- [x] Document in `azure.md`
- [x] Backend technology selected (Python FastAPI)

**Answers Documented:**
1. **North Star:** Full-stack test plan generator using JIRA + LLM
2. **Integrations:** JIRA API v3, Azure OpenAI (primary), Groq SDK (future), Ollama REST API (future)
3. **Source of Truth:** JIRA tickets via REST API
4. **Delivery Payload:** Web UI (localhost:3000) + Markdown/PDF exports
5. **Behavioral Rules:** Secure, validated, professional QA tone

**Status:** ✅ Complete

---

### ✅ Phase 2: Link (COMPLETE)
**Goal:** Verify connectivity to external systems

#### Checklist
- [x] Create `.env.example` file with required variables
- [x] Create Python requirements.txt
- [x] Build handshake script for JIRA API (test_jira_connection.py)
- [x] Build handshake script for Azure OpenAI API (test_azure_connection.py)
- [x] Keep Groq/Ollama scripts for future use
- [x] Create all-in-one verification script (verify_all_connections.py)
- [x] Document setup instructions in README.md
- [x] Create .gitignore for security
- [x] **USER ACTION:** Configure .env with actual credentials (JIRA + Azure OpenAI)
- [x] **USER ACTION:** Run verification scripts
- [x] **USER ACTION:** Approve Phase 2 completion

**Status:** ✅ Complete

**User Actions Required:**
1. Copy `.env.example` to `.env`
2. Add JIRA credentials (base URL, username, API token)
3. Add Azure OpenAI credentials (endpoint, API key, deployment name)
4. Run: `pip install -r requirements.txt`
5. Run: `python tools/verify_all_connections.py`
6. Approve to proceed to Phase 3

**Future:** Configure Groq or Ollama when switching LLM providers

---

### 🔄 Phase 3: Architect (IN PROGRESS)
**Goal:** Build 3-layer A.N.T. architecture

#### Checklist - Layer 1: Architecture (SOPs)
- [x] Create `architecture/` directory
- [x] Write JIRA Integration SOP
- [x] Write Azure OpenAI Integration SOP
- [x] Write PDF Template Parser SOP
- [x] Write Test Plan Generation SOP
- [x] Write Database Management SOP

#### Checklist - Layer 3: Backend (FastAPI)
- [x] Create `backend/` directory structure
- [x] Implement database models (SQLAlchemy)
- [x] Implement JIRA service client
- [x] Implement Azure OpenAI service client
- [x] Implement PDF template parser
- [x] Implement test plan generator orchestration service
- [x] Implement API routes (settings, JIRA, templates, testplan)
- [x] Create database initialization script (database.py, db_utils.py)
- [x] Add middleware (CORS, error handling)
- [x] Create main FastAPI application (main.py)

#### Checklist - Frontend (React)
- [ ] Create `frontend/` directory structure
- [ ] Initialize Vite + React + TypeScript project
- [ ] Set up Tailwind CSS + shadcn/ui
- [ ] Create basic layout and routing

#### Checklist - Testing
- [ ] Create `.tmp/` directory for intermediates
- [ ] Test database operations
- [ ] Test API endpoints
- [ ] Test service integrations

**Status:** 🔄 Backend Complete - Frontend Pending

---

### ⏳ Phase 4: Stylize (PENDING)
**Goal:** Refine outputs for professional delivery

#### Checklist
- [ ] Format payload outputs
- [ ] Apply UI/UX design (if applicable)
- [ ] Present results to user for feedback
- [ ] Iterate based on feedback

**Status:** Not Started

---

### ⏳ Phase 5: Trigger (PENDING)
**Goal:** Deploy and automate

#### Checklist
- [ ] Transfer logic to cloud environment
- [ ] Set up automation triggers
- [ ] Finalize maintenance log in `azure.md`
- [ ] Conduct end-to-end test
- [ ] Hand off to production

**Status:** Not Started

---

## 🚨 Blockers
*None at this time*

## 📝 Notes
- Protocol 0 must complete before any `tools/` scripts are created
- Discovery Questions are mandatory gateway to Phase 1
