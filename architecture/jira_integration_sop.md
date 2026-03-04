# JIRA Integration SOP
**Layer:** Architecture (Layer 1)  
**Purpose:** Define how to fetch and process JIRA ticket data  
**Owner:** Backend Service  
**Last Updated:** 2026-03-04

---

## 🎯 Goal

Fetch JIRA ticket data via REST API v3 and transform it into standardized format for test plan generation.

---

## 📥 Inputs

| Field | Type | Required | Example |
|-------|------|----------|---------|
| `ticketId` | string | Yes | "VWO-123" |
| `jiraConfig` | object | Yes | {baseUrl, username, apiToken} |

---

## 📤 Outputs

```json
{
  "ticketId": "VWO-123",
  "key": "VWO-123",
  "summary": "Add user authentication feature",
  "description": "As a user, I want to...",
  "priority": "High",
  "status": "In Progress",
  "assignee": {
    "displayName": "John Doe",
    "emailAddress": "john@company.com"
  },
  "labels": ["feature", "authentication"],
  "acceptanceCriteria": "1. User can login\n2. Password is encrypted",
  "attachments": [
    {
      "filename": "mockup.png",
      "mimeType": "image/png",
      "size": 12345,
      "url": "https://..."
    }
  ],
  "customFields": {},
  "createdAt": "2026-03-01T10:00:00Z",
  "updatedAt": "2026-03-04T14:30:00Z"
}
```

---

## 🔧 Tool Logic

### 1. Validation
- Validate `ticketId` format: `[A-Z]+-\d+` regex
- Verify JIRA credentials exist and are not empty
- Check baseUrl is valid HTTPS URL

### 2. API Call
**Endpoint:** `GET {baseUrl}/rest/api/3/issue/{ticketId}`  
**Authentication:** Basic Auth (username + API token)  
**Headers:** `Accept: application/json`  
**Timeout:** 30 seconds

### 3. Response Processing
- Extract core fields: key, summary, description, priority, status
- Parse assignee object (handle null cases)
- Extract labels array
- **Acceptance Criteria Extraction:**
  - First check for custom field `customfield_xxxxx` (configurable)
  - If not found, parse from description using markers:
    - "Acceptance Criteria:"
    - "AC:"
    - "Acceptance:"
  - Extract numbered or bulleted lists following marker
- Process attachments array (filename, mimeType, size, url)
- Store raw custom fields for extensibility

### 4. Error Handling

| Error Code | Meaning | Action |
|------------|---------|--------|
| 401 | Unauthorized | Return "Invalid JIRA credentials" |
| 404 | Ticket not found | Return "Ticket {ticketId} does not exist" |
| 403 | Forbidden | Return "No permission to access ticket" |
| 429 | Rate limited | Retry after delay (exponential backoff) |
| 5xx | Server error | Retry up to 3 times |

---

## ⚠️ Edge Cases

1. **Null Assignee:** Return `{"displayName": "Unassigned", "emailAddress": null}`
2. **Empty Description:** Use summary as fallback for context
3. **No Acceptance Criteria:** Return empty string, log warning
4. **Large Attachments:** Only fetch metadata, not content (>5MB)
5. **Special Characters:** URL-encode ticketId in API call

---

## 🔒 Security Notes

- Never log API token (mask in logs)
- Use HTTPS only for baseUrl
- Validate certificate (no self-signed in production)
- Sanitize ticketId to prevent injection

---

## 📊 Performance

- Expected response time: 200-500ms
- Cache ticket data for 5 minutes (configurable)
- Store in recent tickets table for quick access

---

## 🧪 Test Cases

1. **Valid ticket:** Fetch VWO-1, verify all fields present
2. **Invalid format:** Reject "invalid123", return validation error
3. **Non-existent ticket:** VWO-99999, return 404 error
4. **No permissions:** Ticket in restricted project, return 403
5. **Network timeout:** Simulate slow connection, verify timeout handling

---

## 📝 Maintenance Notes

- JIRA API version pinned to v3 (2024-08-01)
- Custom field IDs vary by JIRA instance (make configurable)
- Some JIRA Cloud instances use different field names
- Rate limit: 150 requests/minute (monitor usage)

**Last API Change:** None documented  
**Next Review:** 2026-06-01
