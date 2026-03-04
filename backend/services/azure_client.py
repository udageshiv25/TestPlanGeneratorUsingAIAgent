"""
Azure OpenAI Integration Client
Implements azure_openai_integration_sop.md specifications
"""

import openai
from openai import AzureOpenAI
import time
import json
import re
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)


class AzureOpenAIClient:
    """Client for Azure OpenAI API integration"""
    
    def __init__(
        self,
        endpoint: str,
        api_key: str,
        deployment_name: str,
        api_version: str = "2024-08-01-preview",
        timeout: int = 60,
        max_retries: int = 3
    ):
        """
        Initialize Azure OpenAI client
        
        Args:
            endpoint: Azure OpenAI endpoint URL
            api_key: Azure OpenAI API key
            deployment_name: Deployment name (e.g., gpt-4o-mini)
            api_version: API version
            timeout: Request timeout in seconds
            max_retries: Maximum retry attempts
        """
        # Debug: Log types before operations
        import logging
        logger = logging.getLogger(__name__)
        logger.info(f"AzureOpenAIClient.__init__ called with:")
        logger.info(f"  endpoint: type={type(endpoint)}, value={endpoint}")
        logger.info(f"  api_key: type={type(api_key)}, value={api_key[:20] if isinstance(api_key, str) else api_key}...")
        logger.info(f"  deployment_name: type={type(deployment_name)}, value={deployment_name}")
        
        self.endpoint = endpoint.rstrip('/')
        self.api_key = api_key
        self.deployment_name = deployment_name
        self.api_version = api_version
        self.timeout = timeout
        self.max_retries = max_retries
        
        logger.info(f"About to initialize AzureOpenAI client...")
        # Initialize Azure OpenAI client
        self.client = AzureOpenAI(
            azure_endpoint=self.endpoint,
            api_key=self.api_key,
            api_version=self.api_version,
            timeout=self.timeout
        )
        logger.info(f"AzureOpenAI client initialized successfully")
    
    def generate_test_plan(
        self,
        ticket_data: Dict[str, Any],
        template_sections: List[Dict[str, Any]],
        user_instructions: Optional[str] = None,
        temperature: float = 0.3,
        max_tokens: int = 4000
    ) -> Dict[str, Any]:
        """
        Generate test plan using Azure OpenAI
        
        Implements: POST /openai/deployments/{deployment}/chat/completions
        Per SOP: Constructs prompt, calls API, validates response quality
        
        Args:
            ticket_data: JIRA ticket data (from JiraClient)
            template_sections: Parsed PDF template structure
            user_instructions: Optional custom instructions
            temperature: Generation temperature (0.0-1.0)
            max_tokens: Maximum response tokens
            
        Returns:
            Generated test plan with metadata
            
        Raises:
            openai.AuthenticationError: Invalid API key (401)
            openai.NotFoundError: Deployment not found (404)
            openai.RateLimitError: Rate limit exceeded (429)
            openai.BadRequestError: Invalid request (400)
            openai.APITimeoutError: Request timeout
        """
        # Build prompt per SOP specifications
        prompt = self._build_prompt(ticket_data, template_sections, user_instructions)
        
        # Attempt generation with retry logic
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(f"Generating test plan (attempt {attempt}/{self.max_retries})")
                
                response = self.client.chat.completions.create(
                    model=self.deployment_name,
                    messages=[
                        {
                            "role": "system",
                            "content": self._get_system_prompt()
                        },
                        {
                            "role": "user",
                            "content": prompt
                        }
                    ],
                    temperature=temperature,
                    max_tokens=max_tokens,
                    top_p=0.95,
                    frequency_penalty=0,
                    presence_penalty=0
                )
                
                # Extract and process response
                generated_content = response.choices[0].message.content
                
                # Validate response quality
                validation_result = self._validate_response_quality(
                    generated_content,
                    template_sections,
                    ticket_data.get('acceptance_criteria', [])
                )
                
                if not validation_result['is_valid']:
                    if attempt < self.max_retries:
                        logger.warning(f"Quality validation failed: {validation_result['issues']}. Retrying...")
                        time.sleep(2 ** attempt)  # Exponential backoff
                        continue
                    else:
                        logger.warning(f"Quality validation failed after {self.max_retries} attempts")
                        # Return anyway with warning
                
                # Build result
                result = {
                    'content': generated_content,
                    'sections': self._parse_sections(generated_content, template_sections),
                    'metadata': {
                        'model': self.deployment_name,
                        'tokens_used': response.usage.total_tokens,
                        'prompt_tokens': response.usage.prompt_tokens,
                        'completion_tokens': response.usage.completion_tokens,
                        'finish_reason': response.choices[0].finish_reason,
                        'quality_score': validation_result.get('quality_score', 0),
                        'validation_issues': validation_result.get('issues', []),
                        'attempt_number': attempt
                    }
                }
                
                logger.info(f"Test plan generated successfully (tokens: {response.usage.total_tokens})")
                return result
                
            except openai.AuthenticationError as e:
                logger.error(f"Authentication failed: {str(e)}")
                raise openai.AuthenticationError(
                    "Azure OpenAI authentication failed. Check endpoint and API key.",
                    response=e.response,
                    body=e.body
                )
            
            except openai.NotFoundError as e:
                logger.error(f"Deployment not found: {str(e)}")
                raise openai.NotFoundError(
                    f"Deployment '{self.deployment_name}' not found. Check deployment name.",
                    response=e.response,
                    body=e.body
                )
            
            except openai.RateLimitError as e:
                if attempt < self.max_retries:
                    wait_time = 2 ** attempt
                    logger.warning(f"Rate limit hit. Waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                    continue
                else:
                    logger.error("Rate limit exceeded after all retries")
                    raise openai.RateLimitError(
                        "Azure OpenAI rate limit exceeded. Try again later.",
                        response=e.response,
                        body=e.body
                    )
            
            except openai.BadRequestError as e:
                logger.error(f"Bad request: {str(e)}")
                raise openai.BadRequestError(
                    f"Invalid request to Azure OpenAI: {str(e)}",
                    response=e.response,
                    body=e.body
                )
            
            except openai.APITimeoutError as e:
                if attempt < self.max_retries:
                    logger.warning(f"Request timeout. Retrying (attempt {attempt + 1}/{self.max_retries})...")
                    time.sleep(2 ** attempt)
                    continue
                else:
                    logger.error("Request timeout after all retries")
                    raise openai.APITimeoutError(
                        f"Request timeout after {self.timeout}s. Try again or reduce complexity.",
                        request=e.request
                    )
    
    def _get_system_prompt(self) -> str:
        """
        Get system prompt per SOP
        
        Defines AI role as Senior QA Engineer
        """
        return """You are a Senior QA Engineer with expertise in creating comprehensive test plans.

Your task is to generate detailed, professional test plans based on JIRA ticket requirements and follow the provided template structure exactly.

Guidelines:
- Write clear, actionable test scenarios
- Cover positive, negative, and edge cases
- Include specific test data examples
- Follow the template structure precisely
- Use professional QA terminology
- Ensure all acceptance criteria are thoroughly tested
- Output in clean Markdown format"""
    
    def _build_prompt(
        self,
        ticket_data: Dict[str, Any],
        template_sections: List[Dict[str, Any]],
        user_instructions: Optional[str] = None
    ) -> str:
        """
        Build user prompt per SOP
        
        Combines ticket data + template structure + optional instructions
        """
        prompt_parts = []
        
        # Ticket information
        prompt_parts.append("# JIRA Ticket Information")
        prompt_parts.append(f"**Ticket ID:** {ticket_data.get('ticket_id', 'N/A')}")
        prompt_parts.append(f"**Summary:** {ticket_data.get('summary', 'N/A')}")
        prompt_parts.append(f"**Type:** {ticket_data.get('issue_type', 'N/A')}")
        prompt_parts.append(f"**Priority:** {ticket_data.get('priority', 'N/A')}")
        prompt_parts.append("")
        prompt_parts.append("**Description:**")
        prompt_parts.append(ticket_data.get('description', 'No description provided'))
        prompt_parts.append("")
        
        # Acceptance criteria
        acceptance_criteria = ticket_data.get('acceptance_criteria', [])
        if acceptance_criteria:
            prompt_parts.append("**Acceptance Criteria:**")
            for idx, ac in enumerate(acceptance_criteria, 1):
                prompt_parts.append(f"{idx}. {ac}")
            prompt_parts.append("")
        
        # Template structure
        prompt_parts.append("# Template Structure to Follow")
        prompt_parts.append("")
        for section in template_sections:
            level = section.get('level', 1)
            heading_prefix = '#' * (level + 1)  # +1 because overall structure is already h1
            prompt_parts.append(f"{heading_prefix} {section.get('heading', 'Section')}")
            if section.get('content'):
                prompt_parts.append(section['content'])
            prompt_parts.append("")
        
        # User instructions
        if user_instructions:
            prompt_parts.append("# Additional Instructions")
            prompt_parts.append(user_instructions)
            prompt_parts.append("")
        
        # Final instruction
        prompt_parts.append("# Task")
        prompt_parts.append("Generate a comprehensive test plan following the template structure above. ")
        prompt_parts.append("Ensure all acceptance criteria are thoroughly covered with detailed test scenarios.")
        prompt_parts.append("For each acceptance criterion, provide at least 3 test scenarios (positive, negative, edge case).")
        prompt_parts.append("")
        prompt_parts.append("Output the complete test plan in Markdown format, ready to use.")
        
        return "\n".join(prompt_parts)
    
    def _validate_response_quality(
        self,
        content: str,
        template_sections: List[Dict[str, Any]],
        acceptance_criteria: List[str]
    ) -> Dict[str, Any]:
        """
        Validate generated response quality per SOP
        
        Checks:
        - Valid markdown
        - All sections present
        - Minimum 3 scenarios per AC
        - No placeholder text
        
        Returns:
            Validation result with issues and quality score
        """
        issues = []
        quality_score = 100
        
        # Check 1: Content not empty
        if not content or len(content.strip()) < 100:
            issues.append("Generated content too short")
            quality_score -= 30
        
        # Check 2: Valid markdown structure
        if not re.search(r'^#+\s+', content, re.MULTILINE):
            issues.append("Missing markdown headings")
            quality_score -= 20
        
        # Check 3: All template sections present
        for section in template_sections:
            heading = section.get('heading', '')
            if heading and heading.lower() not in content.lower():
                issues.append(f"Missing section: {heading}")
                quality_score -= 15
        
        # Check 4: Sufficient test scenarios
        # Count test scenario indicators
        scenario_patterns = [
            r'test\s+case',
            r'test\s+scenario',
            r'scenario\s+\d+',
            r'^\s*\d+\.\s+',  # Numbered lists
        ]
        scenario_count = sum(
            len(re.findall(pattern, content, re.IGNORECASE | re.MULTILINE))
            for pattern in scenario_patterns
        )
        
        expected_scenarios = len(acceptance_criteria) * 3 if acceptance_criteria else 5
        if scenario_count < expected_scenarios:
            issues.append(f"Insufficient test scenarios ({scenario_count} < {expected_scenarios})")
            quality_score -= 10
        
        # Check 5: No placeholder text
        placeholders = ['TODO', 'TBD', '[INSERT', 'PLACEHOLDER', 'XXX']
        for placeholder in placeholders:
            if placeholder in content:
                issues.append(f"Contains placeholder: {placeholder}")
                quality_score -= 10
        
        return {
            'is_valid': quality_score >= 60,
            'quality_score': max(0, quality_score),
            'issues': issues
        }
    
    def _parse_sections(
        self,
        content: str,
        template_sections: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Parse generated content into sections
        
        Returns:
            List of sections with heading and content
        """
        sections = []
        
        # Split by markdown headings
        heading_pattern = r'^(#{1,6})\s+(.+)$'
        lines = content.split('\n')
        
        current_section = None
        for line in lines:
            match = re.match(heading_pattern, line)
            if match:
                # Save previous section
                if current_section:
                    sections.append(current_section)
                
                # Start new section
                level = len(match.group(1))
                heading = match.group(2).strip()
                current_section = {
                    'level': level,
                    'heading': heading,
                    'content': ''
                }
            elif current_section:
                current_section['content'] += line + '\n'
        
        # Add last section
        if current_section:
            sections.append(current_section)
        
        return sections
    
    def test_connection(self) -> Dict[str, Any]:
        """
        Test Azure OpenAI connection
        
        Returns:
            Connection test result
        """
        try:
            response = self.client.chat.completions.create(
                model=self.deployment_name,
                messages=[
                    {"role": "user", "content": "Say 'Connection successful'"}
                ],
                max_tokens=10
            )
            
            return {
                'success': True,
                'message': 'Azure OpenAI connection successful',
                'model': self.deployment_name,
                'tokens_used': response.usage.total_tokens
            }
        except Exception as e:
            return {
                'success': False,
                'message': f'Azure OpenAI connection failed: {str(e)}',
                'model': None,
                'tokens_used': 0
            }
