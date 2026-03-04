# Backend API Documentation

**Test Plan Generator - FastAPI Backend**  
**Version:** 1.0.0  
**Last Updated:** 2026-03-04

---

## 📋 Overview

Complete FastAPI backend implementation for automated test plan generation from JIRA tickets using Azure OpenAI.

### Architecture

```
backend/
├── main.py                          # FastAPI application entry point
├── database.py                      # Database initialization & sessions
├── db_utils.py                      # Encryption, CRUD operations
├── models.py                        # SQLAlchemy ORM models
├── services/                        # Business logic layer
│   ├── jira_client.py              # JIRA API integration
│   ├── azure_client.py             # Azure OpenAI integration
│   ├── pdf_parser.py               # PDF template parsing
│   └── testplan_generator.py      # Orchestration service
└── routes/                          # HTTP API endpoints
    ├── settings.py                  # Configuration management
    ├── jira.py                      # Ticket operations
    ├── templates.py                 # Template management
    └── testplan.py                  # Test plan generation
```

---

## 🗄️ Database Schema

### Tables

1. **settings** - Configuration key-value store
   - Encrypted fields: API tokens, keys
   - JSON storage for complex configs

2. **templates** - PDF template metadata
   - Active template flag (only one active)
   - Parsed sections stored as JSON

3. **recent_tickets** - JIRA ticket cache
   - TTL: 300 seconds (5 minutes)
   - LRU: Keeps last 50 or 7 days

4. **test_plans** - Generated test plans
   - Full markdown content
   - Parsed sections as JSON
   - Status tracking

5. **generation_history** - Audit log
   - Token usage tracking
   - Duration metrics
   - Error logging

---

## 🔌 API Endpoints

### Base URL
```
http://localhost:8000
```

### 1. Settings Endpoints

#### Save JIRA Settings
```http
POST /api/settings/jira
Content-Type: application/json

{
  "baseUrl": "https://company.atlassian.net",
  "username": "user@company.com",
  "apiToken": "your-jira-api-token",
  "timeout": 30
}
```

#### Get JIRA Settings
```http
GET /api/settings/jira
```
Returns settings with masked API token.

#### Save LLM Settings
```http
POST /api/settings/llm
Content-Type: application/json

{
  "provider": "azure",
  "endpoint": "https://qcaitesting.openai.azure.com/",
  "apiKey": "your-azure-api-key",
  "deploymentName": "gpt-4o-mini",
  "apiVersion": "2024-08-01-preview",
  "timeout": 60,
  "maxRetries": 3
}
```

#### Get LLM Settings
```http
GET /api/settings/llm
```

#### Get Available Models
```http
GET /api/settings/llm/models
```
Returns list of models for Azure, Groq, Ollama.

---

### 2. JIRA Endpoints

#### Fetch Ticket
```http
POST /api/jira/fetch
Content-Type: application/json

{
  "ticketId": "PROJ-123",
  "userId": "user@company.com"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Ticket PROJ-123 retrieved from JIRA",
  "data": {
    "ticket_id": "PROJ-123",
    "summary": "Login page is not working",
    "description": "Description text...",
    "acceptance_criteria": ["AC1", "AC2", "AC3"],
    "issue_type": "Bug",
    "priority": "High",
    "status": "In Progress",
    "assignee": "John Doe",
    "cached": false
  }
}
```

#### Get Recent Tickets
```http
GET /api/jira/recent?limit=10
```

#### Test JIRA Connection
```http
POST /api/jira/test-connection
```

---

### 3. Templates Endpoints

#### Upload Template
```http
POST /api/templates/upload
Content-Type: multipart/form-data

file: <PDF file>
user_id: "system"
```

**Validation:**
- Extension: `.pdf`
- Size: < 5MB
- Magic bytes: `%PDF`

#### Get All Templates
```http
GET /api/templates?active_only=false
```

#### Get Template Details
```http
GET /api/templates/{template_id}
```

#### Activate Template
```http
POST /api/templates/{template_id}/activate
```
Deactivates all other templates.

#### Delete Template
```http
DELETE /api/templates/{template_id}
```

---

### 4. Test Plan Endpoints

#### Generate Test Plan
```http
POST /api/testplan/generate
Content-Type: application/json

{
  "ticketId": "PROJ-123",
  "userId": "user@company.com",
  "templateId": null,
  "userInstructions": "Focus on security testing"
}
```

**Response:**
```json
{
  "success": true,
  "message": "Test plan generated successfully",
  "data": {
    "test_plan_id": "uuid-here",
    "ticket_id": "PROJ-123",
    "content": "# Test Plan: PROJ-123\n...",
    "sections": [...],
    "metadata": {
      "model": "gpt-4o-mini",
      "tokens_used": 1234,
      "generation_time_seconds": 8.5,
      "quality_score": 85
    }
  }
}
```

#### Get User History
```http
GET /api/testplan/history/user/{user_id}?limit=10
```

#### Get Ticket History
```http
GET /api/testplan/history/ticket/{ticket_id}?limit=5
```

#### Get Test Plan
```http
GET /api/testplan/{test_plan_id}
```

#### Delete Test Plan
```http
DELETE /api/testplan/{test_plan_id}
```

#### Get Statistics
```http
GET /api/testplan/stats/recent
```
Returns success rate, average duration, token usage (last 30 days).

---

### 5. Health Endpoints

#### Root
```http
GET /
```
Returns API info and docs link.

#### Health Check
```http
GET /health
```
Checks database connectivity.

---

## 🔒 Security Features

### 1. Encryption
- **Method:** Fernet symmetric encryption
- **Fields:** API tokens, API keys, sensitive credentials
- **Key:** Stored in `SECRET_KEY` environment variable

### 2. Input Validation
- **Ticket ID:** Regex `[A-Z]+-\d+`
- **PDF Files:** Magic bytes verification
- **File Size:** 5MB limit
- **Pydantic Models:** Type validation on all requests

### 3. Error Handling
- **Sensitive Data:** Never logged
- **HTTP Errors:** Mapped to user-friendly messages
- **Stack Traces:** Only in DEBUG mode

---

## ⚡ Performance

### Caching
- **JIRA Tickets:** 5-minute TTL, LRU (50 or 7 days)
- **Database Queries:** Session-scoped

### Timeouts
- **JIRA API:** 30 seconds default
- **Azure OpenAI:** 60 seconds default
- **Retries:** 3 attempts with exponential backoff

### Expected Response Times
- **Settings:** < 100ms
- **JIRA Fetch:** < 2s (cache) / < 5s (API)
- **Template Upload:** < 3s (5MB file)
- **Test Plan Generation:** < 15s (P95)

---

## 🧪 Testing Strategy

### 1. Unit Tests (Pending)
```python
# tests/test_jira_client.py
def test_validate_ticket_id():
    assert jira_client.validate_ticket_id("PROJ-123") == True
    assert jira_client.validate_ticket_id("invalid") == False
```

### 2. Integration Tests (Pending)
```python
# tests/test_api.py
def test_generate_testplan_e2e(test_client):
    # Configure settings
    # Upload template
    # Fetch ticket
    # Generate test plan
    # Assert success
```

### 3. Manual Testing
See `tools/test_*_connection.py` scripts for connection validation.

---

## 🚀 Running the Backend

### 1. Install Dependencies
```bash
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env with credentials
```

### 3. Start Server
```bash
# Development
uvicorn backend.main:app --reload --port 8000

# Production
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### 4. Access API Docs
- **Swagger UI:** http://localhost:8000/api/docs
- **ReDoc:** http://localhost:8000/api/redoc

---

## 📖 Service Client Usage

### Example: Direct Service Usage
```python
from backend.services.jira_client import JiraClient
from backend.services.azure_client import AzureOpenAIClient
from backend.services.pdf_parser import PDFParser

# JIRA Client
jira = JiraClient(
    base_url="https://company.atlassian.net",
    username="user@company.com",
    api_token="token",
    timeout=30
)

ticket_data = jira.fetch_ticket("PROJ-123")
print(ticket_data['summary'])

# Azure OpenAI Client
azure = AzureOpenAIClient(
    endpoint="https://endpoint.openai.azure.com/",
    api_key="key",
    deployment_name="gpt-4o-mini"
)

result = azure.generate_test_plan(
    ticket_data=ticket_data,
    template_sections=sections
)

# PDF Parser
parser = PDFParser(storage_dir="./data/templates")
template_data = parser.parse_template("template.pdf", "template.pdf")
```

---

## 🔧 Troubleshooting

### Database Issues
```bash
# Recreate database
rm data/app.db
python -c "from backend.database import init_database; init_database()"
```

### JIRA Connection Fails
- Verify base URL (no trailing slash)
- Check API token (not password)
- Ensure user has ticket access

### Azure OpenAI Errors
- Verify endpoint format
- Check deployment name matches
- API version compatibility

### PDF Upload Fails
- Check file size (< 5MB)
- Verify PDF not encrypted
- Ensure text is extractable (not scanned)

---

## 📚 Related Documentation
- **Architecture SOPs:** `architecture/*.md`
- **Project Constitution:** `azure.md`
- **Setup Guide:** `README.md`
- **API Reference:** http://localhost:8000/api/docs

---

**Built with B.L.A.S.T. Protocol | Phase 3: Architect**
