# Intelligent Test Plan Generator

Full-stack web application that automates test plan creation by integrating JIRA ticket data with LLM-powered analysis using customizable templates.

**Project:** Nice India Technology Solutions India Pvt Ltd  
**Framework:** B.L.A.S.T. Protocol + A.N.T. Architecture

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+ 
- Node.js 18+ (for frontend)
- JIRA account with API access
- Azure OpenAI API access with deployment

**Optional (Future):**
- Groq API key OR Ollama installed locally

### Phase 2 Setup (Current)

#### 1. **Clone and Navigate**
```bash
cd TestPlanGenerator
```

#### 2. **Backend Setup**
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

#### 3. **Configure Environment**
```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your credentials
# Required:
#   - JIRA_BASE_URL, JIRA_USERNAME, JIRA_API_TOKEN
#   - AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_DEPLOYMENT_NAME
# Optional (Future):
#   - GROQ_API_KEY (for Groq cloud LLM)
#   - Ollama configuration (if using local LLM)
```

#### 4. **Verify Connections (Phase 2)**
```bash
# Test all connections
python tools/verify_all_connections.py

# Or test individually:
python tools/test_azure_connection.py
# Future providers:
# python tools/test_groq_connection.py
# python tools/test_groq_connection.py
python tools/test_ollama_connection.py
```

---

## 📋 Getting API Credentials

### JIRA API Token
1. Go to https://id.atlassian.com/manage-profile/security/api-tokens
2. Click "Create API token"
3. CAzure OpenAI API Key (Primary LLM)
1. Go to Azure Portal: https://portal.azure.com
2. Navigate to your Azure OpenAI resource (e.g., "qcaitesting")
3. Go to "Keys and Endpoint" section
4. Copy:
   - **Endpoint** → `AZURE_OPENAI_ENDPOINT` (e.g., https://qcaitesting.openai.azure.com/)
   - **Key 1** → `AZURE_OPENAI_API_KEY`
5. Go to "Model deployments" to get your deployment name → `AZURE_OPENAI_DEPLOYMENT_NAME`

### Future Providers (Optional)

#### Groq API Key
1. Visit https://console.groq.com/keys
2. Create new API key
3. Copy to `.env` as `GROQ_API_KEY`

#3. Copy to `.env` as `GROQ_API_KEY`

### Ollama (Local LLM)
```bash
# Install Ollama
# Visit: https://ollama.ai

# Pull a model (e.g., llama3)
ollama pull llama3

# Start Ollama server (if not auto-started)
ollama serve
```

---

## 🏗️ Project Status

| Phase | Status | Description |
|-------|--------|-------------|
| **0. Initialization** | ✅ Complete | Project memory established |
| **1. Blueprint** | ✅ Complete | Data schemas & architecture defined |
| **2. Link** | 🔄 Awaiting Approval | Connection verification ready |
| **3. Architect** | ⏳ Pending | Backend & frontend build |
| **4. Stylize** | ⏳ Pending | UI/UX refinement |
| **5. Trigger** | ⏳ Pending | Deployment & automation |

---

## 📁 Project Structure

```
TestPlanGenerator/
├── .github/
│   ├── copilot-instructions.md    # AI agent guidelines
│   └── Prompts/
│       └── prompt.md               # Original requirements
├── tools/                          # Layer 3: Atomic Python scripts
│   ├── test_jira_connection.py
│   ├── test_groq_connection.py
│   ├── test_ollama_connection.py
│   └── verify_all_connections.py
├── azure.md                        # Project Constitution
├── task_plan.md                    # Phase tracking
├── findings.md                     # Research log
├── progress.md                     # Execution log
├── .env.example                    # Environment template
├── requirements.txt                # Python dependencies
└── README.md                       # This file

Planned (Phase 3):
├── backend/                        # FastAPI application
├── frontend/                       # React + Vite + TypeScript
├── architecture/                   # Layer 1: Technical SOPs
├── templates/                      # PDF template storage
├── data/                          # SQLite database
└── .tmp/                          # Temporary workbench
```

---

## 🔧 Tech Stack

**Backend:**
- Azure OpenAI API (primary)
- Groq Cloud LLM (future)
- Ollama Local LLM (future)eb framework)
- SQLite (local database)
- Pydantic (data validation)

**Frontend:**
- React 18+
- TypeScript
- Vite (build tool)
- Tailwind CSS + shadcn/ui

**Integrations:**
- JIRA REST API v3
- Groq Cloud LLM
- Ollama Local LLM

---

## 📖 Documentation (JIRA + Azure OpenAI)

- **[azure.md](azure.md)** - Full data schemas, behavioral rules, architecture
- **[task_plan.md](task_plan.md)** - Detailed phase checklists
- **[findings.md](findings.md)** - Research and discoveries
- **[progress.md](progress.md)** - Execution history

---

## ⚠️ Current Phase: Link (Phase 2)

**Goal:** Verify all API connections before building core application.

**Action Required:**
1. Configure `.env` with your credentials
2. Run `python tools/verify_all_connections.py`
3. Ensure all tests pass ✅
4. Approve Phase 2 to proceed to Phase 3 (Architecture build)

---

## 📞 Support

For issues or questions, refer to the project constitution: [azure.md](azure.md)

**Organization:** Nice India Technology Solutions India Pvt Ltd
