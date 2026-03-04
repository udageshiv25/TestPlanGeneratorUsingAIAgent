# Azure OpenAI Integration SOP
**Layer:** Architecture (Layer 1)  
**Purpose:** Define how to interact with Azure OpenAI for test plan generation  
**Owner:** Backend Service  
**Last Updated:** 2026-03-04

---

## 🎯 Goal

Generate professional test plan content by sending JIRA ticket data and template structure to Azure OpenAI API.

---

## 📥 Inputs

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `jiraTicket` | object | Yes | Processed JIRA ticket data |
| `template` | object | Yes | Parsed PDF template structure |
| `azureConfig` | object | Yes | {endpoint, apiKey, deployment, apiVersion} |

---

## 📤 Outputs

```json
{
  "content": "# Test Plan for VWO-123\n\n## Overview\n...",
  "metadata": {
    "model": "gpt-4o-mini",
    "deployment": "gpt-4o-mini",
    "promptTokens": 1234,
    "completionTokens": 2345,
    "totalTokens": 3579,
    "generationTime": 4.5,
    "finishReason": "stop"
  },
  "sections": [
    {
      "title": "Test Objectives",
      "content": "Verify user authentication...",
      "source": "generated"
    }
  ]
}
```

---

## 🔧 Tool Logic

### 1. Prompt Construction

**System Message:**
```
You are a Senior QA Engineer with expertise in test planning. Your task is to generate a comprehensive, professional test plan based on JIRA ticket requirements and following the provided template structure.

Guidelines:
- Maintain the template's section structure and formatting
- Generate specific test scenarios based on acceptance criteria
- Use professional QA terminology
- Include edge cases and negative testing scenarios
- Map JIRA priority to test coverage depth:
  - Critical/High: Exhaustive testing with edge cases
  - Medium: Standard coverage
  - Low: Basic smoke testing
```

**User Message Template:**
```
Generate a test plan for the following JIRA ticket:

TICKET ID: {ticketId}
SUMMARY: {summary}
DESCRIPTION: {description}
PRIORITY: {priority}
ACCEPTANCE CRITERIA:
{acceptanceCriteria}

TEMPLATE STRUCTURE TO FOLLOW:
{templateSections}

Requirements:
1. Follow the template structure exactly
2. Generate specific test cases for each acceptance criterion
3. Include test data examples where applicable
4. Add prerequisite conditions
5. Specify expected results for each test case
6. Maintain markdown formatting
```

### 2. API Call Configuration

**Endpoint:** `{endpoint}/openai/deployments/{deployment}/chat/completions?api-version={apiVersion}`  
**Method:** POST  
**Authentication:** `api-key: {apiKey}` header  
**Timeout:** 60 seconds

**Request Body:**
```json
{
  "messages": [
    {"role": "system", "content": "{systemMessage}"},
    {"role": "user", "content": "{userMessage}"}
  ],
  "temperature": 0.3,
  "max_tokens": 4000,
  "top_p": 0.95,
  "frequency_penalty": 0,
  "presence_penalty": 0
}
```

### 3. Response Processing

1. **Extract completion:** `response.choices[0].message.content`
2. **Parse sections:** Split by markdown headers (`##`)
3. **Validate structure:** Ensure template sections are present
4. **Extract metadata:**
   - Token usage from `response.usage`
   - Model from `response.model`
   - Finish reason from `response.choices[0].finish_reason`
5. **Calculate generation time:** End time - start time

### 4. Error Handling

| Error | Meaning | Action |
|-------|---------|--------|
| 401 | Invalid API key | Return "Azure OpenAI authentication failed" |
| 404 | Deployment not found | Return "Model deployment '{deployment}' not available" |
| 429 | Rate limit | Retry with exponential backoff (max 3 attempts) |
| 400 | Invalid request | Log request payload, return validation error |
| Timeout | >60s | Return "Generation timeout, try again" |
| ContentFilter | Blocked by Azure safety | Return "Content filtered, revise input" |

---

## ⚠️ Edge Cases

1. **Empty Acceptance Criteria:** Use description to infer requirements
2. **Very Long Ticket:** Truncate description to fit token limit (3000 chars max)
3. **Max Tokens Reached:** Log warning, return partial content with note
4. **Template Missing Sections:** Generate with default structure
5. **Non-English Content:** Preserve language, warn if translation needed

---

## 🎨 Response Quality Control

### Validation Checks
- [ ] Markdown formatting is valid
- [ ] All template sections present
- [ ] At least 3 test scenarios per acceptance criterion
- [ ] Test cases have: ID, Description, Steps, Expected Result
- [ ] No placeholder text like "TODO" or "EXAMPLE"

### Quality Metrics
- **Minimum length:** 500 words
- **Maximum length:** 10,000 words
- **Sections coverage:** 100% of template
- **AC mapping:** Each criterion has ≥2 test cases

---

## 🔒 Security Notes

- Never log API key (mask in logs: `****`)
- Sanitize JIRA content before sending (remove PII if present)
- Use HTTPS only
- Validate Azure endpoint URL format
- Monitor for prompt injection attempts in JIRA description

---

## 📊 Performance

- **Average response time:** 3-8 seconds (depends on complexity)
- **Token limits:**
  - Input: ~8000 tokens max (reserve for response)
  - Output: 4000 tokens target
- **Rate limits:** 240 requests/minute (varies by subscription)
- **Cost tracking:** Log tokens per request for billing

---

## 🧪 Test Cases

1. **Standard ticket:** Generate for simple feature, verify structure
2. **Complex ticket:** Multiple ACs, verify all mapped to tests
3. **High priority:** Verify exhaustive coverage
4. **Empty AC:** Verify fallback to description parsing
5. **Token limit:** Very long description, verify truncation
6. **Error recovery:** Invalid API key, verify error message
7. **Timeout simulation:** Long generation, verify timeout handling

---

## 🔄 Retry Logic

```python
max_retries = 3
backoff_factor = 2

for attempt in range(max_retries):
    try:
        response = call_azure_openai()
        return response
    except RateLimitError:
        if attempt < max_retries - 1:
            wait_time = backoff_factor ** attempt
            sleep(wait_time)
        else:
            raise
```

---

## 📝 Maintenance Notes

- **API Version:** 2024-08-01-preview (check for updates quarterly)
- **Model:** gpt-4o-mini (can swap to gpt-4 for higher quality)
- **Temperature:** 0.3 (deterministic but creative enough for variety)
- **Deployment Name:** Configured per Azure resource (qcaitesting)

**Model Capabilities:**
- Context window: 128k tokens
- Output limit: 16k tokens (configured to 4k for cost)
- Supports function calling (future enhancement)

**Last API Change:** 2024-08-01  
**Next Review:** 2026-06-01
