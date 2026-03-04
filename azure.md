# 📜 Project Constitution - TestPlanGenerator
**Last Updated:** February 14, 2026  
**Status:** Initialization  
**Owner:** Nice India Technology Solutions India Pvt Ltd

---

## 🗂️ Data Schemas

### Input Schema

#### JIRA Ticket Data (from JIRA REST API v3)
```json
{
  "ticketId": "string (e.g., 'VWO-123')",
  "key": "string",
  "summary": "string",
  "description": "string (markdown/plain text)",
  "priority": "string (e.g., 'High', 'Medium', 'Low')",
  "status": "string (e.g., 'To Do', 'In Progress', 'Done')",
  "assignee": {
    "displayName": "string",
    "emailAddress": "string"
  },
  "labels": ["string"],
  "acceptanceCriteria": "string (parsed from description or custom field)",
  "attachments": [
    {
      "filename": "string",
      "mimeType": "string",
      "size": "number",
      "url": "string"
    }
  ]
}
```

#### Template Data (from PDF upload)
```json
{
  "templateId": "string (UUID)",
  "filename": "string",
  "uploadDate": "ISO8601 timestamp",
  "extractedText": "string (parsed PDF content)",
  "sections": [
    {
      "title": "string",
      "content": "string",
      "order": "number"
    }
  ],
  "isActive": "boolean"
}
```

#### Configuration Data (Settings)
```json
{
  "jira": {
    "baseUrl": "string (e.g., 'https://company.atlassian.net')",
    "username": "string (email)",
    "apiToken": "string (encrypted)",
    "connectionStatus": "boolean"
  },
  "llm": {
    "provider": "string ('azure' | 'groq' | 'ollama')",
    "azure": {
      "endpoint": "string (e.g., 'https://qcaitesting.openai.azure.com/')",
      "apiKey": "string (encrypted)",
      "deploymentName": "string (e.g., 'gpt-4o-mini')",
      "apiVersion": "string (e.g., '2024-08-01-preview')",
      "temperature": "number (0-1)"
    },
    "groq": {
      "apiKey": "string (encrypted)",
      "model": "string (e.g., 'llama3-70b', 'mixtral-8x7b')",
      "temperature": "number (0-1)"
    },
    "ollama": {
      "baseUrl": "string (default: 'http://localhost:11434')",
      "model": "string",
      "availableModels": ["string"]
    }
  }
}
```

### Output Schema

#### Generated Test Plan
```json
{
  "testPlanId": "string (UUID)",
  "ticketId": "string (source JIRA ticket)",
  "templateId": "string (used template)",
  "generatedAt": "ISO8601 timestamp",
  "content": {
    "markdown": "string (full test plan in markdown)",
    "sections": [
      {
        "title": "string",
        "content": "string",
        "source": "string ('template' | 'generated')"
      }
    ]
  },
  "metadata": {
    "llmProvider": "string ('azure' | 'groq' | 'ollama')",
    "model": "string",
    "deployment": "string (for Azure)",
    "generationTime": "number (seconds)",
    "tokenCount": "number (if available)"
  },
  "exports": {
    "markdown": "string (file path)",
    "pdf": "string (file path, optional)"
  }
}
```

#### API Response Envelopes
```json
{
  "success": "boolean",
  "data": "object (varies by endpoint)",
  "error": {
    "code": "string",
    "message": "string",
    "details": "object (optional)"
  },
  "timestamp": "ISO8601 timestamp"
}
```

---

## ⚖️ Behavioral Rules

### Core Principles
- **Deterministic Execution:** All business logic must be predictable and testable
- **Data-First Development:** No coding until schemas are confirmed
- **Self-Healing:** Errors trigger SOP updates to prevent recurrence

### Operational Rules

#### Security & Privacy
- **API Key Storage:** NEVER store in localStorage or frontend build
  - Use backend environment variables (.env)
  - Use OS-specific secure storage (keytar library for Node.js)
  - Encrypt tokens before storing in SQLite
- **Input Validation:** 
  - JIRA IDs: Regex validation `[A-Z]+-\d+`
  - URLs: Validate format before API calls
  - PDF uploads: Scan for malicious content, enforce <5MB limit
- **CORS:** Restrict to localhost only for local deployment

#### LLM Interaction Rules
- **Tone:** Professional QA/Testing technical documentation style
- **Structure Preservation:** Always follow template structure while incorporating JIRA specifics
- **Prompt Construction:**
  - System role: "You are a QA Engineer"
  - Context order: JIRA data → Template structure → Instructions
  - Map ticket details to appropriate template sections
  - Maintain template formatting

#### Error Handling
- **Timeouts:**
  - Azure OpenAI API: 60 seconds (primary)
  - JIRA API: 30 seconds
  - Groq API: 30 seconds (future)
  - Ollama API: 120 seconds (future)
- **Retry Logic:** 3 attempts with exponential backoff
- **Fallback:** Show structured error with actionable suggestions
- **User Feedback:** Toast notifications for all success/error states

#### Data Processing Rules
- **Template Parsing:**
  - Extract text structure from PDF
  - Identify sections and hierarchy
  - Store in normalized format
  - Provide default fallback if none uploaded
- **Test Plan Generation:**
  - Stream LLM responses in real-time (if supported)
  - Parse acceptance criteria into test scenarios
  - Map JIRA priority to test coverage depth
  - Include metadata (timestamp, model, provider)

#### UI/UX Standards
- **Theme:** Clean, professional QA/Testing aesthetic (blue/gray palette)
- **Responsive:** Desktop-first (minimum 1024px optimized)
- **Loading States:** Skeleton screens during API calls
- **Keyboard Shortcuts:**
  - Ctrl+Enter: Generate test plan
  - Ctrl+Shift+S: Save to history
- **Progress Indicators:** 4-step visualization
  - Fetching Ticket → Analyzing Context → Generating Plan → Complete

#### "Do Not" Rules
- Do NOT expose API keys in frontend JavaScript
- Do NOT proceed with generation if JIRA ticket fetch fails
- Do NOT store passwords/tokens in plain text
- Do NOT allow template uploads >5MB
- Do NOT guess business logic; validate all inputs
- Do NOT use external CDNs for production (bundle all dependencies)

---

## 🏛️ Architectural Invariants

### Tech Stack (Fixed)
**Frontend:**
- React (Vite) + TypeScript
- Tailwind CSS + shadcn/ui components
- Build target: http://localhost:3000

**Backend:**
- **Python (FastAPI)** ✅ APPROVED
- SQLite for persistent storage
- File system for template storage
- Python 3.11+ required

**Integrations:**
- JIRA REST API v3
- Azure OpenAI API (PRIMARY)
- Groq API SDK (future)
- Ollama REST API (future)

### Layer Separation
- **Architecture Layer:** SOPs define "how" and "why"
- **Navigation Layer:** AI reasoning routes between components
- **Tools Layer:** Python scripts execute atomic operations (AFTER backend decision)

### File System Rules
- `.tmp/` for all intermediates (ephemeral)
- `templates/` for PDF template storage
- `data/app.db` for SQLite database (auto-initialized)
- Cloud destinations for final deliverables

### API Architecture
**Required Endpoints:**
```
POST /api/settings/jira        # Save JIRA credentials
GET  /api/settings/jira        # Get connection status
POST /api/settings/llm         # Save LLM config
GET  /api/settings/llm/models  # List available Ollama models

POST /api/jira/fetch           # Fetch ticket by ID
GET  /api/jira/recent          # Get recently fetched tickets

POST /api/testplan/generate    # Generate test plan
GET  /api/testplan/stream      # SSE endpoint for real-time generation

POST /api/templates/upload     # Upload PDF template
GET  /api/templates            # List available templates
```

### Component Structure
```
/intelligent-test-plan-agent
├── /frontend
│   ├── src/
│   │   ├── components/        # UI, forms, JIRA display
│   │   ├── pages/             # Dashboard, Settings, History
│   │   ├── hooks/             # useJira, useLLM, useTemplates
│   │   └── services/          # api.ts, storage.ts
├── /backend
│   ├── src/
│   │   ├── routes/            # jira.ts, llm.ts, templates.ts
│   │   ├── services/          # External API clients
│   │   └── utils/             # Encryption, validators
├── /architecture              # Layer 1: Technical SOPs
├── /tools                     # Layer 3: Atomic scripts
├── /templates                 # PDF template storage
├── /data                      # SQLite database
└── /.tmp                      # Temporary workbench
```

### Change Management
1. Schema changes → Update `azure.md` first
2. Logic changes → Update Architecture SOP first
3. After execution → Update `progress.md`
4. New discoveries → Add to `findings.md`

### Database Schema (SQLite)
**Tables Required:**
- `settings` - JIRA/LLM configuration
- `templates` - Uploaded template metadata
- `tickets` - Recently fetched JIRA tickets
- `test_plans` - Generated test plan history

---

## 📊 Maintenance Log

| Date | Change | Reason |
|------|--------|--------|
| 2026-02-14 | Constitution initialized | Protocol 0 startup |
| 2026-03-04 | Discovery Questions answered | Phase 1 Blueprint started |
| 2026-03-04 | Data schemas defined | Input/Output from prompt.md requirements |
| 2026-03-04 | Behavioral rules established | Security, LLM interaction, error handling |
| 2026-03-04 | Architectural invariants set | Tech stack, API endpoints, component structure |
| 2026-03-04 | Backend technology selected | Python (FastAPI) for alignment with BLAST Tools layer |
| 2026-03-04 | Phase 2 Link initiated | Creating connectivity verification layer |
| 2026-03-04 | LLM provider switched to Azure OpenAI | Using Azure OpenAI endpoint, kept Groq/Ollama for future |
| 2026-03-04 | Phase 2 Link approved | All connections verified, proceeding to Phase 3 |
| 2026-03-04 | Phase 3 Architect initiated | Building 3-layer A.N.T. architecture |
| 2026-03-04 | Phase 3 Backend complete | 17 files created: 5 SOPs, 3 DB files, 4 services, 4 routes, 1 main app (2800+ LOC) |

