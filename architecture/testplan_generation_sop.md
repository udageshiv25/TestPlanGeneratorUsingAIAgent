# Test Plan Generation SOP
**Layer:** Architecture (Layer 1)  
**Purpose:** Orchestrate end-to-end test plan generation workflow  
**Owner:** Backend Service  
**Last Updated:** 2026-03-04

---

## 🎯 Goal

Coordinate JIRA data fetching, template loading, LLM generation, and result storage to produce complete test plans.

---

## 📥 Inputs

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `ticketId` | string | Yes | JIRA ticket identifier |
| `templateId` | string | No | UUID of template (uses active if omitted) |
| `provider` | string | No | LLM provider ('azure' default) |
| `userId` | string | Yes | User making request (for history) |

---

## 📤 Outputs

```json
{
  "testPlanId": "uuid-v4",
  "ticketId": "VWO-123",
  "templateId": "uuid-xxx",
  "generatedAt": "2026-03-04T15:30:00Z",
  "content": {
    "markdown": "# Test Plan\n\n...",
    "sections": [...]
  },
  "metadata": {
    "llmProvider": "azure",
    "model": "gpt-4o-mini",
    "deployment": "gpt-4o-mini",
    "generationTime": 5.2,
    "tokenCount": 3579
  },
  "status": "completed"
}
```

---

## 🔧 Workflow Steps

### Step 1: Validate Inputs
```
1.1 Validate ticketId format (regex: [A-Z]+-\d+)
1.2 Check user authentication
1.3 Verify template exists (or use active template)
1.4 Validate provider is supported
```

### Step 2: Fetch JIRA Ticket
```
2.1 Get JIRA config from settings table
2.2 Call JIRA Integration Tool (see jira_integration_sop.md)
2.3 Handle errors:
    - 401/403: Return "JIRA auth failed"
    - 404: Return "Ticket not found"
    - Timeout: Retry once, then fail
2.4 Store ticket in recent_tickets table
2.5 Log fetch success
```

### Step 3: Load Template
```
3.1 Query templates table for templateId (or active=true)
3.2 If not found, return "No template configured"
3.3 Load sections and structure
3.4 Format for LLM context
```

### Step 4: Build LLM Context
```
4.1 Construct system prompt (see azure_openai_integration_sop.md)
4.2 Format user message with:
    - Ticket: id, summary, description, priority, AC
    - Template: sections structure
    - Instructions: specific requirements
4.3 Validate token count (<8000)
    - If exceeded, truncate description
4.4 Log context size
```

### Step 5: Generate Test Plan (Azure OpenAI)
```
5.1 Get Azure OpenAI config from settings
5.2 Call Azure OpenAI Integration Tool
5.3 Handle errors:
    - 429: Retry with backoff (max 3 attempts)
    - 400: Log prompt, return validation error
    - Timeout: Return "Generation timeout"
    - ContentFilter: Return "Content filtered"
5.4 Stream response to client (if supported)
5.5 Log generation metrics (time, tokens)
```

### Step 6: Process Response
```
6.1 Parse markdown content
6.2 Extract sections
6.3 Validate quality (see Response Quality Control)
6.4 If validation fails, log warning but continue
6.5 Format for storage
```

### Step 7: Store Result
```
7.1 Generate testPlanId (UUID v4)
7.2 Insert into test_plans table:
    - testPlanId, ticketId, templateId, userId
    - content (markdown + sections JSON)
    - metadata (provider, model, tokens, time)
    - status='completed'
    - createdAt timestamp
7.3 Update user's generation history
7.4 Store in .tmp/ for exports
```

### Step 8: Return Response
```
8.1 Build response object
8.2 Include download links (markdown, PDF)
8.3 Return HTTP 200 with payload
8.4 Log completion
```

---

## 📊 Progress States

| State | Description | Client Display |
|-------|-------------|----------------|
| `validating` | Input validation | "Validating ticket ID..." |
| `fetching_ticket` | JIRA API call | "Fetching JIRA ticket..." |
| `loading_template` | Template retrieval | "Loading template..." |
| `analyzing` | Context building | "Analyzing requirements..." |
| `generating` | LLM generation | "Generating test plan..." |
| `processing` | Response parsing | "Processing results..." |
| `saving` | Database storage | "Saving test plan..." |
| `completed` | Success | "Test plan ready!" |
| `failed` | Error occurred | "Generation failed: {error}" |

---

## ⚠️ Error Scenarios

### Scenario 1: JIRA Ticket Not Found
```
User Input: ticketId="VWO-99999"
JIRA Response: 404 Not Found
Action:
  - Return 404 with message "Ticket VWO-99999 not found"
  - Suggest: "Verify ticket ID and permissions"
  - Do NOT retry
```

### Scenario 2: No Template Available
```
User Input: templateId=null
Database Query: No active template
Action:
  - Return 400 with message "No template configured"
  - Suggest: "Upload a template in Settings"
  - Do NOT proceed to generation
```

### Scenario 3: LLM Rate Limit
```
Azure Response: 429 Too Many Requests
Action:
  - Wait 2 seconds, retry (attempt 1)
  - Wait 4 seconds, retry (attempt 2)
  - Wait 8 seconds, retry (attempt 3)
  - If still failing, return 503 with message "Service busy, try again"
```

### Scenario 4: Content Filtered
```
Azure Response: ContentFilterError
Action:
  - Log original JIRA content for review
  - Return 400 with message "Content blocked by safety filter"
  - Suggest: "Revise ticket description, avoid sensitive terms"
```

### Scenario 5: Generation Timeout
```
Execution Time: >60 seconds
Action:
  - Cancel Azure request
  - Return 504 with message "Generation timeout"
  - Suggest: "Simplify ticket or try again"
  - Log incident for investigation
```

---

## 🔒 Security & Privacy

- **Audit Trail:** Log all generations (user, ticket, timestamp)
- **Access Control:** Only authenticated users can generate
- **Data Retention:** Test plans stored for 90 days, then archived
- **PII Handling:** Sanitize JIRA data before LLM (remove emails, SSNs)
- **Rate Limiting:** Max 50 generations per user per day

---

## 📊 Performance Targets

| Metric | Target | Monitoring |
|--------|--------|------------|
| Total time | <15 seconds | P95 |
| JIRA fetch | <2 seconds | Average |
| LLM generation | <10 seconds | P90 |
| Quality score | >80% | Manual review |
| Error rate | <2% | Daily |

---

## 🧪 Integration Test

**Test Case: Happy Path**
```
Given:
  - ticketId = "VWO-1" (valid)
  - Active template exists
  - JIRA credentials configured
  - Azure OpenAI configured

When:
  - POST /api/testplan/generate
  - Body: {"ticketId": "VWO-1"}

Then:
  - HTTP 200
  - Response contains testPlanId
  - Markdown content >500 words
  - All template sections present
  - Database record created
  - Generation time <15s
```

---

## 📝 Maintenance Notes

**Dependencies:**
- JIRA Integration Tool (jira_integration_sop.md)
- Azure OpenAI Integration Tool (azure_openai_integration_sop.md)
- Template Parser (template_parser_sop.md)
- Database (settings, templates, test_plans, recent_tickets)

**Monitoring:**
- Track generation success rate
- Monitor LLM token usage (cost)
- Alert on high error rates (>5%)
- Review quality feedback from users

**Future Enhancements:**
- Real-time streaming (SSE)
- Parallel generation for multiple tickets
- Custom prompt templates per project
- A/B testing different LLM strategies
- Export to JIRA (create test cases in Xray/Zephyr)

**Last Update:** 2026-03-04  
**Next Review:** 2026-06-01
