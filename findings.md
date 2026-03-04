# 🔍 Research & Discoveries - TestPlanGenerator
**Project:** Nice India Technology Solutions India Pvt Ltd  
**Updated:** February 14, 2026

---

## 📚 Research Log

### Project Framework
- **Date:** 2026-02-14
- **Topic:** B.L.A.S.T. Protocol Review
- **Finding:** 5-phase deterministic workflow with mandatory initialization
- **Source:** BLAST.md
- **Impact:** Establishes project execution methodology

### Architecture Pattern
- **Date:** 2026-02-14
- **Topic:** A.N.T. 3-Layer Architecture
- **Finding:** Separation of concerns across Architecture (SOPs), Navigation (AI reasoning), and Tools (Python scripts)
- **Source:** BLAST.md
- **Impact:** Ensures reliability by isolating probabilistic AI from deterministic business logic

### Detailed Requirements Analysis
- **Date:** 2026-03-04
- **Topic:** Full-stack Test Plan Generator Specifications
- **Finding:** Comprehensive requirements document with tech stack, API endpoints, security requirements
- **Source:** prompt.md
- **Impact:** Complete blueprint for implementation
- **Key Components:**
  - Frontend: React + TypeScript + Vite + Tailwind CSS + shadcn/ui
  - Backend: Node.js OR Python (decision pending)
  - Database: SQLite for local storage
  - LLM Providers: Dual support (Groq cloud + Ollama local)
  - JIRA Integration: REST API v3

### Tech Stack Research
- **Date:** 2026-03-04
- **Topic:** LLM Provider Options
- **Finding:** 
  - **Azure OpenAI (PRIMARY):** Enterprise-ready, deployed in Azure, supports GPT-4o-mini, requires endpoint + API key + deployment name
  - Groq: Cloud-based, fast inference, requires API key, models: llama3-70b, mixtral-8x7b (future)
  - Ollama: Self-hosted, no API key, runs locally on http://localhost:11434 (future)
- **Impact:** Using Azure OpenAI as primary provider for enterprise compliance
- **Consideration:** Timeout 60s for Azure, different from Groq (30s) and Ollama (120s)

### Security Requirements
- **Date:** 2026-03-04
- **Topic:** API Key Management
- **Finding:** Multiple security layers required:
  - Never store keys in localStorage
  - Use OS keychain (keytar library)
  - Encrypt before SQLite storage
  - Backend-only .env access
- **Source:** prompt.md Security Requirements
- **Impact:** Architecture must include secure credential management layer

---

## 🎯 Key Constraints Discovered

1. **Data-First Rule:** JSON schemas must be defined in `azure.md` before any coding begins ✅ DONE
2. **Self-Annealing:** All errors must trigger SOP updates to prevent recurrence
3. **Layer Discipline:** Business logic forbidden in Navigation layer; must be in Tools layer
4. **Constitutional Updates:** `azure.md` changes only for schemas, rules, or architecture modifications
5. **File Size Limits:** PDF templates restricted to <5MB
6. **Validation Patterns:** 60s for Azure OpenAI (primary), 30s for JIRA, 30s for Groq (future), 120s for Ollama (future)
8. **Local-First:** No external CDNs in production builds
9. **Desktop-First UI:** Minimum 1024px width optimization
10. **LLM Provider:** Azure OpenAI is primary, Groq/Ollama kept for future flexibility
9. **Desktop-First UI:** Minimum 1024px width optimization

---

## 🔗 External Resources

### Pending Research (Phase 1 Final Step)
- [ ] GitHub repos for JIRA REST API integration patterns
- [ ] GitHub repos for LLM prompt engineering (test plan generation)
- [ ] GitHub repos for PDF text extraction libraries
- [ ] Ollama documentation and model recommendations
- [ ] Groq API documentation and rate limits

---

## ⚠️ Known Limitations
~~**Backend Choice:** Node.js (Express) vs Python (FastAPI) decision pending~~ ✅ RESOLVED: Python (FastAPI)
2. **Azure OpenAI Dependency:** Requires Azure subscription and OpenAI deployment
3. **JIRA API Access:** Requires user to provide credentials
4. **PDF Parsing:** Quality depends on PDF structure/format
5. **Desktop-Only:** Not optimized for mobile/tablet
6. **Future Providers:** Groq and Ollama support code exists but not currently active/format
5. **Desktop-Only:** Not optimized for mobile/tablet

---

## 💡 Insights & Patterns

### LLM Prompt Construction Pattern
```
System: "You are a QA Engineer"
Context:
1. JIRA Ticket Data
2. Template Structure
3. Instructions for mapping
```
This ensures consistent, professional output aligned with template structure.

### Error Handling Pattern
- 3-tier retry with exponential backoff
- Timeout differentiation by provider
- User-facing error messages with actionable suggestions

### Data Flow Pattern
```
JIRA API → Ticket Data → LLM Context Builder → LLM Provider → 
Response Parser → Markdown Generator → Export Handler
```

---

## 📌 Open Questions

1. ~~What is the primary use case for test plan generation?~~ ✅ ANSWERED: JIRA ticket → LLM analysis → Test plan
2. ~~Which testing frameworks/standards are in scope?~~ ✅ ANSWERED: Template-driven (user uploads PDF)
3. ~~What external integrations are required?~~ ✅ ANSWERED: JIRA, Azure OpenAI (primary), Groq/Ollama (future)
4. ~~Where does source data originate?~~ ✅ ANSWERED: JIRA tickets via REST API
5. ~~What is the delivery format and destination?~~ ✅ ANSWERED: Web UI + Markdown/PDF exports
6. ~~Should backend be Node.js (Express) or Python (FastAPI)?~~ ✅ ANSWERED: Python (FastAPI)
7. **NEW:** Default template to bundle with application?
8. **NEW:** Deployment target (Docker, standalone executable, cloud)?
9. **NEW:** Azure OpenAI rate limits and quota management?

**Note:** Questions 1-6 resolved. Questions 7-9 to be addressed in later phases.
