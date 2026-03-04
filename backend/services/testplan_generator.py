"""
Test Plan Generator Orchestration Service
Implements testplan_generation_sop.md specifications
"""

import time
import uuid
from typing import Dict, Any, Optional, Callable
from datetime import datetime
from enum import Enum
import logging

from .jira_client import JiraClient
from.azure_client import AzureOpenAIClient
from .pdf_parser import PDFParser
from ..db_utils import (
    cache_ticket,
    get_cached_ticket,
    get_active_template,
    get_template_by_id,
    store_test_plan,
    log_generation
)

logger = logging.getLogger(__name__)


class GenerationStatus(str, Enum):
    """Progress states per SOP"""
    VALIDATING = "validating"
    FETCHING_TICKET = "fetching_ticket"
    LOADING_TEMPLATE = "loading_template"
    ANALYZING = "analyzing"
    GENERATING = "generating"
    PROCESSING = "processing"
    SAVING = "saving"
    COMPLETED = "completed"
    FAILED = "failed"


class TestPlanGenerator:
    """Orchestrates end-to-end test plan generation workflow"""
    
    def __init__(
        self,
        jira_client: JiraClient,
        azure_client: AzureOpenAIClient,
        db_session
    ):
        """
        Initialize test plan generator
        
        Args:
            jira_client: Configured JIRA client
            azure_client: Configured Azure OpenAI client
            db_session: Database session for queries
        """
        self.jira_client = jira_client
        self.azure_client = azure_client
        self.db_session = db_session
    
    def generate(
        self,
        ticket_id: str,
        user_id: str,
        template_id: Optional[str] = None,
        user_instructions: Optional[str] = None,
        progress_callback: Optional[Callable[[GenerationStatus, str], None]] = None
    ) -> Dict[str, Any]:
        """
        Generate test plan from JIRA ticket
        
        Implements 8-step workflow per SOP:
        1. Validate inputs
        2. Fetch JIRA ticket (with cache)
        3. Load template
        4. Build LLM context
        5. Generate test plan
        6. Process response
        7. Store result
        8. Return test plan
        
        Args:
            ticket_id: JIRA ticket ID
            user_id: User identifier
            template_id: Optional specific template ID (uses active if None)
            user_instructions: Optional custom instructions
            progress_callback: Optional callback(status, message)
            
        Returns:
            Generated test plan with metadata
            
        Raises:
            ValueError: Validation errors
            Exception: Generation errors
        """
        start_time = time.time()
        
        def update_progress(status: GenerationStatus, message: str):
            """Helper to update progress"""
            logger.info(f"[{status.value}] {message}")
            if progress_callback:
                progress_callback(status, message)
        
        try:
            # Step 1: Validate inputs
            update_progress(GenerationStatus.VALIDATING, "Validating inputs...")
            self._validate_inputs(ticket_id, user_id)
            
            # Step 2: Fetch JIRA ticket
            update_progress(GenerationStatus.FETCHING_TICKET, f"Fetching ticket {ticket_id}...")
            ticket_data = self._fetch_ticket_with_cache(ticket_id, user_id)
            
            # Step 3: Load template
            update_progress(GenerationStatus.LOADING_TEMPLATE, "Loading template...")
            template_data = self._load_template(template_id)
            
            # Step 4: Build context (already done in previous steps)
            update_progress(GenerationStatus.ANALYZING, "Analyzing requirements...")
            time.sleep(0.5)  # Brief pause for UX (shows progress isn't stuck)
            
            # Step 5: Generate test plan
            update_progress(GenerationStatus.GENERATING, "Generating test plan with AI...")
            generation_result = self.azure_client.generate_test_plan(
                ticket_data=ticket_data,
                template_sections=template_data['sections'],
                user_instructions=user_instructions
            )
            
            # Step 6: Process response
            update_progress(GenerationStatus.PROCESSING, "Processing generated content...")
            processed_content = self._process_response(generation_result, ticket_data, template_data)
            
            # Step 7: Store result
            update_progress(GenerationStatus.SAVING, "Saving test plan...")
            test_plan_id = self._store_test_plan(
                user_id=user_id,
                ticket_id=ticket_id,
                template_id=template_data['id'],
                content=processed_content['content'],
                sections=processed_content['sections'],
                metadata=processed_content['metadata']
            )
            
            # Log generation metrics
            duration = time.time() - start_time
            tokens_used = generation_result['metadata'].get('tokens_used', 0)
            log_generation(
                db=self.db_session,
                user_id=user_id,
                ticket_id=ticket_id,
                status='completed',
                error_message=None,
                duration=duration,
                tokens=tokens_used
            )
            
            # Step 8: Return result
            update_progress(GenerationStatus.COMPLETED, "Test plan generated successfully!")
            
            return {
                'success': True,
                'test_plan_id': test_plan_id,
                'ticket_id': ticket_id,
                'content': processed_content['content'],
                'sections': processed_content['sections'],
                'metadata': {
                    **processed_content['metadata'],
                    'generation_time_seconds': duration,
                    'template_used': template_data['filename']
                }
            }
        
        except Exception as e:
            # Error handling per SOP
            duration = time.time() - start_time
            error_message = str(e)
            
            # Log failure
            log_generation(
                db=self.db_session,
                user_id=user_id,
                ticket_id=ticket_id,
                status='failed',
                error_message=error_message,
                duration=duration,
                tokens=0
            )
            
            update_progress(GenerationStatus.FAILED, f"Generation failed: {error_message}")
            
            # Map errors to user-friendly messages per SOP
            friendly_error = self._map_error_to_message(e)
            
            return {
                'success': False,
                'error': friendly_error,
                'error_type': type(e).__name__,
                'details': error_message,
                'duration_seconds': duration
            }
    
    def _validate_inputs(self, ticket_id: str, user_id: str):
        """Validate inputs per SOP"""
        if not ticket_id or not ticket_id.strip():
            raise ValueError("Ticket ID is required")
        
        if not user_id or not user_id.strip():
            raise ValueError("User ID is required")
        
        # JIRA client handles ticket ID format validation
    
    def _fetch_ticket_with_cache(self, ticket_id: str, user_id: str) -> Dict[str, Any]:
        """
        Fetch JIRA ticket with caching per SOP
        
        Cache TTL: 300 seconds (5 minutes) default
        """
        # Try cache first
        cached = get_cached_ticket(
            db=self.db_session,
            ticket_id=ticket_id
        )
        
        if cached:
            logger.info(f"Using cached ticket data for {ticket_id}")
            return cached
        
        # Fetch from JIRA
        ticket_data = self.jira_client.fetch_ticket(ticket_id)
        
        # Cache the result
        cache_ticket(
            db=self.db_session,
            ticket_id=ticket_id,
            ticket_data=ticket_data,
            user=user_id
        )
        
        return ticket_data
    
    def _load_template(self, template_id: Optional[str]) -> Dict[str, Any]:
        """
        Load template data
        
        Uses active template if template_id is None
        """
        if template_id:
            template = get_template_by_id(db=self.db_session, template_id=template_id)
        else:
            template = get_active_template(db=self.db_session)
        
        if not template:
            raise ValueError(
                "No template found. Please upload a test plan template first."
            )
        
        return {
            'id': template.id,
            'filename': template.filename,
            'sections': template.sections or [],
            'metadata': template.template_metadata or {}
        }
    
    def _process_response(
        self,
        generation_result: Dict[str, Any],
        ticket_data: Dict[str, Any],
        template_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Process AI-generated response
        
        Adds metadata and formatting
        """
        content = generation_result['content']
        sections = generation_result['sections']
        
        # Add header with context
        header_lines = [
            f"# Test Plan: {ticket_data.get('ticket_id', 'N/A')}",
            f"**Summary:** {ticket_data.get('summary', 'N/A')}",
            f"**Generated:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}",
            f"**Template:** {template_data['filename']}",
            "",
            "---",
            ""
        ]
        
        full_content = '\n'.join(header_lines) + content
        
        return {
            'content': full_content,
            'sections': sections,
            'metadata': {
                **generation_result['metadata'],
                'ticket_summary': ticket_data.get('summary', ''),
                'ticket_type': ticket_data.get('issue_type', ''),
                'template_filename': template_data['filename']
            }
        }
    
    def _store_test_plan(
        self,
        user_id: str,
        ticket_id: str,
        template_id: str,
        content: str,
        sections: list,
        metadata: dict
    ) -> str:
        """Store test plan in database"""
        testplan_id = str(uuid.uuid4())
        
        plan_data = {
            'ticketId': ticket_id,
            'templateId': template_id,
            'content': {
                'markdown': content,
                'sections': sections
            },
            'metadata': metadata
        }
        
        store_test_plan(
            db=self.db_session,
            plan_data=plan_data,
            user=user_id
        )
        
        return testplan_id
    
    def _map_error_to_message(self, error: Exception) -> str:
        """
        Map technical errors to user-friendly messages per SOP
        
        Error Scenarios:
        1. Ticket not found (404) → Don't retry
        2. No template → Suggest upload
        3. Rate limit (429) → Retry with backoff
        4. Content filtered → Suggest different approach
        5. Timeout → Cancel and retry
        """
        error_type = type(error).__name__
        error_msg = str(error)
        
        # Scenario 1: Ticket not found
        if '404' in error_msg or 'not found' in error_msg.lower():
            return (
                "Ticket not found. Please check the ticket ID and ensure you have access to it. "
                "This error won't be retried automatically."
            )
        
        # Scenario 2: No template
        if 'template' in error_msg.lower():
            return (
                "No test plan template found. "
                "Please upload a template in Settings before generating test plans."
            )
        
        # Scenario 3: Rate limit
        if '429' in error_msg or 'rate limit' in error_msg.lower():
            return (
                "AI service rate limit exceeded. "
                "The system will automatically retry in a few moments. "
                "If this persists, please try again later."
            )
        
        # Scenario 4: Content filtered
        if 'content' in error_msg.lower() and 'filter' in error_msg.lower():
            return (
                "Content was filtered by AI safety systems. "
                "Try rephrasing the ticket description or removing sensitive information."
            )
        
        # Scenario 5: Timeout
        if 'timeout' in error_msg.lower():
            return (
                "Request timed out. The test plan generation took too long. "
                "Try simplifying the ticket or reducing template complexity."
            )
        
        # Auth errors
        if '401' in error_msg or 'authentication' in error_msg.lower():
            return (
                "Authentication failed. Please check your API credentials in Settings."
            )
        
        # Generic fallback
        return f"Generation failed: {error_msg}"
