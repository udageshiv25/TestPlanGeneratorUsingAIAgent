"""
JIRA API Integration Client
Implements jira_integration_sop.md specifications
"""

import requests
import re
from typing import Dict, Any, Optional, List
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class JiraClient:
    """Client for JIRA REST API v3 integration"""
    
    def __init__(self, base_url: str, username: str, api_token: str, timeout: int = 30):
        """
        Initialize JIRA client
        
        Args:
            base_url: JIRA instance URL (e.g., https://company.atlassian.net)
            username: JIRA user email
            api_token: JIRA API token
            timeout: Request timeout in seconds
        """
        self.base_url = base_url.rstrip('/')
        self.username = username
        self.api_token = api_token
        self.timeout = timeout
        self.session = requests.Session()
        self.session.auth = (username, api_token)
        self.session.headers.update({
            'Accept': 'application/json',
            'Content-Type': 'application/json',
        })
    
    def validate_ticket_id(self, ticket_id: str) -> bool:
        """
        Validate JIRA ticket ID format
        
        Per SOP: Must match [A-Z]+-\\d+  (e.g., PROJ-123)
        
        Args:
            ticket_id: Ticket ID to validate
            
        Returns:
            True if valid format, False otherwise
        """
        pattern = r'^[A-Z]+-\d+$'
        return bool(re.match(pattern, ticket_id.strip().upper()))
    
    def sanitize_ticket_id(self, ticket_id: str) -> str:
        """Sanitize ticket ID - uppercase and strip whitespace"""
        return ticket_id.strip().upper()
    
    def fetch_ticket(self, ticket_id: str) -> Dict[str, Any]:
        """
        Fetch JIRA ticket data
        
        Implements: GET /rest/api/3/issue/{id}
        Per SOP: Returns structured ticket data or raises error
        
        Args:
            ticket_id: JIRA ticket ID (e.g., PROJ-123)
            
        Returns:
            Structured ticket data per schema
            
        Raises:
            ValueError: Invalid ticket ID format
            requests.exceptions.HTTPError: API error (401/403/404/429/5xx)
            requests.exceptions.Timeout: Request timeout
        """
        # Validate and sanitize
        ticket_id = self.sanitize_ticket_id(ticket_id)
        if not self.validate_ticket_id(ticket_id):
            raise ValueError(
                f"Invalid ticket ID format: '{ticket_id}'. "
                "Expected format: PROJECT-123 (uppercase letters, hyphen, numbers)"
            )
        
        # Construct API endpoint
        url = f"{self.base_url}/rest/api/3/issue/{ticket_id}"
        params = {
            'fields': 'summary,description,issuetype,priority,status,assignee,reporter,created,updated,labels,components'
        }
        
        try:
            logger.info(f"Fetching JIRA ticket: {ticket_id}")
            response = self.session.get(url, params=params, timeout=self.timeout)
            
            # Handle HTTP errors per SOP
            if response.status_code == 401:
                raise requests.exceptions.HTTPError(
                    "Authentication failed. Check JIRA username and API token.",
                    response=response
                )
            elif response.status_code == 403:
                raise requests.exceptions.HTTPError(
                    f"Access denied. You don't have permission to view ticket {ticket_id}.",
                    response=response
                )
            elif response.status_code == 404:
                raise requests.exceptions.HTTPError(
                    f"Ticket not found: {ticket_id}. Check if the ticket exists and you have access.",
                    response=response
                )
            elif response.status_code == 429:
                retry_after = response.headers.get('Retry-After', '60')
                raise requests.exceptions.HTTPError(
                    f"Rate limit exceeded. Retry after {retry_after} seconds.",
                    response=response
                )
            elif response.status_code >= 500:
                raise requests.exceptions.HTTPError(
                    f"JIRA server error ({response.status_code}). Try again later.",
                    response=response
                )
            
            response.raise_for_status()
            data = response.json()
            
            # Transform to standard schema
            ticket_data = self._transform_ticket_data(data)
            logger.info(f"Successfully fetched ticket: {ticket_id}")
            return ticket_data
            
        except requests.exceptions.Timeout:
            logger.error(f"Timeout fetching ticket: {ticket_id}")
            raise requests.exceptions.Timeout(
                f"Request timeout after {self.timeout}s. JIRA server may be slow."
            )
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching ticket {ticket_id}: {str(e)}")
            raise
    
    def _extract_text_from_adf(self, adf_content: Any) -> str:
        """
        Extract plain text from Atlassian Document Format (ADF)
        
        JIRA API v3 returns description as ADF (JSON structure), not plain text.
        This method recursively extracts text content.
        
        Args:
            adf_content: ADF content (dict, string, or None)
            
        Returns:
            Plain text string
        """
        if not adf_content:
            return ''
        
        # If it's already a string, return it
        if isinstance(adf_content, str):
            return adf_content
        
        # If it's not a dict, convert to string
        if not isinstance(adf_content, dict):
            return str(adf_content)
        
        # Extract text from ADF structure
        text_parts = []
        
        # Handle text nodes
        if adf_content.get('type') == 'text':
            return adf_content.get('text', '')
        
        # Handle content array (paragraphs, headings, lists, etc.)
        if 'content' in adf_content and isinstance(adf_content['content'], list):
            for item in adf_content['content']:
                text_parts.append(self._extract_text_from_adf(item))
        
        # Join with newlines for readability
        result = '\n'.join(filter(None, text_parts))
        return result.strip()
    
    def _transform_ticket_data(self, raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform JIRA API response to standard schema
        
        Per SOP: Extract acceptance criteria from description
        Handles edge cases: null assignee, empty description, missing fields
        
        Args:
            raw_data: Raw JIRA API response
            
        Returns:
            Standardized ticket data matching azure.md schema
        """
        fields = raw_data.get('fields', {})
        
        # Parse description (JIRA API v3 returns Atlassian Document Format - ADF)
        description_raw = fields.get('description', '') or ''
        description = self._extract_text_from_adf(description_raw)
        
        # Parse acceptance criteria from description
        acceptance_criteria = self._parse_acceptance_criteria(description)
        
        # Get assignee (handle null case)
        assignee = fields.get('assignee')
        assignee_name = assignee.get('displayName', 'Unassigned') if assignee else 'Unassigned'
        assignee_email = assignee.get('emailAddress', '') if assignee else ''
        
        # Get reporter
        reporter = fields.get('reporter', {})
        reporter_name = reporter.get('displayName', 'Unknown')
        
        # Build standardized structure
        ticket_data = {
            'ticket_id': raw_data.get('key', ''),
            'summary': fields.get('summary', ''),
            'description': description,
            'acceptance_criteria': acceptance_criteria,
            'issue_type': fields.get('issuetype', {}).get('name', 'Task'),
            'priority': fields.get('priority', {}).get('name', 'Medium'),
            'status': fields.get('status', {}).get('name', 'Open'),
            'assignee': assignee_name,
            'assignee_email': assignee_email,
            'reporter': reporter_name,
            'created': fields.get('created', ''),
            'updated': fields.get('updated', ''),
            'labels': fields.get('labels', []),
            'components': [c.get('name', '') for c in fields.get('components', [])],
            'fetched_at': datetime.utcnow().isoformat() + 'Z'
        }
        
        return ticket_data
    
    def _parse_acceptance_criteria(self, description: str) -> List[str]:
        """
        Extract acceptance criteria from ticket description
        
        Per SOP: Look for common patterns:
        - "Acceptance Criteria:" section
        - "AC:" section
        - Numbered/bulleted lists after header
        
        Args:
            description: Ticket description text
            
        Returns:
            List of acceptance criteria strings
        """
        if not description:
            return []
        
        criteria = []
        
        # Pattern 1: Explicit "Acceptance Criteria" or "AC" header
        ac_patterns = [
            r'Acceptance Criteria:?\s*\n(.*?)(?:\n\n|\Z)',
            r'AC:?\s*\n(.*?)(?:\n\n|\Z)',
            r'Acceptance:?\s*\n(.*?)(?:\n\n|\Z)',
        ]
        
        for pattern in ac_patterns:
            match = re.search(pattern, description, re.IGNORECASE | re.DOTALL)
            if match:
                ac_text = match.group(1)
                # Split by bullets or numbers
                items = re.split(r'\n\s*[-*•]\s*|\n\s*\d+\.\s*', ac_text)
                criteria = [item.strip() for item in items if item.strip()]
                break
        
        # Pattern 2: Fallback - extract bullet/numbered lists
        if not criteria:
            bullet_items = re.findall(r'[-*•]\s*(.+)', description)
            numbered_items = re.findall(r'\d+\.\s*(.+)', description)
            criteria = bullet_items or numbered_items
        
        return criteria[:10]  # Limit to 10 most relevant criteria
    
    def test_connection(self) -> Dict[str, Any]:
        """
        Test JIRA connection and authentication
        
        Returns:
            Connection test result
        """
        try:
            url = f"{self.base_url}/rest/api/3/myself"
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            user_data = response.json()
            
            return {
                'success': True,
                'message': 'JIRA connection successful',
                'user': user_data.get('displayName', 'Unknown'),
                'account_id': user_data.get('accountId', '')
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'JIRA connection failed: {str(e)}',
                'user': None,
                'account_id': None
            }
