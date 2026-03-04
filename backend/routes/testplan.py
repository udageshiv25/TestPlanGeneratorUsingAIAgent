"""
Test Plan Generation API Routes
Main orchestration endpoint for test plan generation
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
import logging

from ..database import get_db
from ..db_utils import get_setting, get_user_history, get_ticket_history
from ..services.jira_client import JiraClient
from ..services.azure_client import AzureOpenAIClient
from ..services.testplan_generator import TestPlanGenerator, GenerationStatus
from ..models import TestPlan

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/testplan", tags=["testplan"])


# Request/Response Models
class GenerateRequest(BaseModel):
    """Request to generate test plan"""
    ticketId: str = Field(..., description="JIRA ticket ID")
    userId: str = Field(..., description="User ID")
    templateId: Optional[str] = Field(None, description="Specific template ID (uses active if None)")
    userInstructions: Optional[str] = Field(None, description="Custom generation instructions")


class GenerateResponse(BaseModel):
    """Test plan generation response"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None


class HistoryResponse(BaseModel):
    """History response"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None


# Helper Functions
def create_generator(db: Session) -> TestPlanGenerator:
    """
    Create configured TestPlanGenerator
    
    Loads JIRA and LLM settings from database
    
    Raises:
        HTTPException: If services not configured
    """
    # Get JIRA settings
    jira_settings = get_setting(db=db, key="jira_config")
    if not jira_settings:
        raise HTTPException(
            status_code=400,
            detail="JIRA not configured. Please configure JIRA settings first."
        )
    
    # Get LLM settings
    llm_settings = get_setting(db=db, key="llm_config")
    if not llm_settings:
        raise HTTPException(
            status_code=400,
            detail="LLM provider not configured. Please configure LLM settings first."
        )
    
    # Create JIRA client
    try:
        # Debug logging
        base_url_val = jira_settings.get('baseUrl', '')
        username_val = jira_settings.get('username', '')
        api_token_val = jira_settings.get('apiToken', '')
        timeout_val = jira_settings.get('timeout', 30)
        
        logger.info(f"Creating JiraClient with:")
        logger.info(f"  base_url type: {type(base_url_val)}, value: {base_url_val}")
        logger.info(f"  username type: {type(username_val)}, value: {username_val}")
        logger.info(f"  api_token type: {type(api_token_val)}, value: {api_token_val[:50] if isinstance(api_token_val, str) else api_token_val}")
        logger.info(f"  timeout type: {type(timeout_val)}, value: {timeout_val}")
        
        jira_client = JiraClient(
            base_url=base_url_val,
            username=username_val,
            api_token=api_token_val,
            timeout=timeout_val
        )
    except Exception as e:
        logger.error(f"Failed to initialize JIRA client: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Failed to initialize JIRA client: {str(e)}"
        )
    
    # Create LLM client (Azure OpenAI primary)
    provider = llm_settings.get('provider', 'azure')
    
    try:
        if provider == 'azure':
            # Debug logging
            endpoint_val = llm_settings.get('endpoint', '')
            api_key_val = llm_settings.get('apiKey', '')
            deployment_val = llm_settings.get('deploymentName', '')
            api_version_val = llm_settings.get('apiVersion', '2024-08-01-preview')
            timeout_val = llm_settings.get('timeout', 60)
            max_retries_val = llm_settings.get('maxRetries', 3)
            
            logger.info(f"Creating AzureOpenAIClient with:")
            logger.info(f"  endpoint type: {type(endpoint_val)}, value: {endpoint_val}")
            logger.info(f"  api_key type: {type(api_key_val)}, value: {api_key_val[:20] if isinstance(api_key_val, str) else api_key_val}...")
            logger.info(f"  deployment_name type: {type(deployment_val)}, value: {deployment_val}")
            logger.info(f"  api_version type: {type(api_version_val)}, value: {api_version_val}")
            
            llm_client = AzureOpenAIClient(
                endpoint=endpoint_val,
                api_key=api_key_val,
                deployment_name=deployment_val,
                api_version=api_version_val,
                timeout=timeout_val,
                max_retries=max_retries_val
            )
        else:
            # Future: Add support for Groq/Ollama
            raise HTTPException(
                status_code=501,
                detail=f"Provider '{provider}' not yet implemented. Currently supports: azure"
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to initialize LLM client: {str(e)}"
        )
    
    # Create generator
    generator = TestPlanGenerator(
        jira_client=jira_client,
        azure_client=llm_client,
        db_session=db
    )
    
    return generator


# Route Handlers
@router.post("/generate", response_model=GenerateResponse)
async def generate_test_plan(
    request: GenerateRequest,
    db: Session = Depends(get_db)
):
    """
    Generate test plan from JIRA ticket
    
    Orchestrates full workflow:
    1. Validate inputs
    2. Fetch JIRA ticket (with cache)
    3. Load template
    4. Generate with AI
    5. Store result
    6. Return test plan
    """
    try:
        logger.info(f"=== Starting test plan generation for ticket: {request.ticketId} ===")
        
        # Create generator with configured services
        logger.info("Creating generator...")
        generator = create_generator(db)
        logger.info("Generator created successfully")
        
        # Progress callback (optional - could be used for SSE streaming)
        def progress_callback(status: GenerationStatus, message: str):
            logger.info(f"Progress: [{status.value}] {message}")
            # Future: Send SSE event for real-time UI updates
        
        # Generate test plan
        logger.info(f"Calling generator.generate() with ticketId={request.ticketId}, userId={request.userId}")
        try:
            result = generator.generate(
                ticket_id=request.ticketId,
                user_id=request.userId,
                template_id=request.templateId,
                user_instructions=request.userInstructions,
                progress_callback=progress_callback
            )
            logger.info("generator.generate() completed successfully")
        except Exception as gen_error:
            logger.error(f"generator.generate() failed: {gen_error}", exc_info=True)
            raise
        
        if result['success']:
            return {
                "success": True,
                "message": "Test plan generated successfully",
                "data": result
            }
        else:
            # Generation failed - return error details
            raise HTTPException(
                status_code=500,
                detail=result.get('error', 'Generation failed')
            )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Test plan generation failed: {str(e)}", exc_info=True)
        
        # Get the full traceback
        import traceback
        tb_str = ''.join(traceback.format_exception(type(e), e, e.__traceback__))
        logger.error(f"Full traceback:\n{tb_str}")
        
        raise HTTPException(
            status_code=500,
            detail=f"Generation failed: {str(e)}"
        )


@router.get("/history/user/{user_id}", response_model=HistoryResponse)
async def get_user_test_plans(
    user_id: str,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """
    Get user's test plan history
    
    Returns recent test plans with metadata
    """
    try:
        history = get_user_history(session=db, user_id=user_id, limit=limit)
        
        plans = []
        for plan in history:
            plans.append({
                "id": plan.id,
                "ticket_id": plan.ticket_id,
                "template_id": plan.template_id,
                "status": plan.status,
                "created_at": plan.created_at.isoformat() if plan.created_at else None,
                "metadata": plan.plan_metadata or {}
            })
        
        return {
            "success": True,
            "message": f"Retrieved {len(plans)} test plan(s)",
            "data": {
                "plans": plans,
                "count": len(plans)
            }
        }
    
    except Exception as e:
        logger.error(f"Failed to get user history: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve history: {str(e)}")


@router.get("/history/ticket/{ticket_id}", response_model=HistoryResponse)
async def get_ticket_test_plans(
    ticket_id: str,
    limit: int = 5,
    db: Session = Depends(get_db)
):
    """
    Get test plan history for a specific ticket
    
    Returns all test plans generated for this ticket
    """
    try:
        history = get_ticket_history(session=db, ticket_id=ticket_id, limit=limit)
        
        plans = []
        for plan in history:
            plans.append({
                "id": plan.id,
                "ticket_id": plan.ticket_id,
                "user_id": plan.user_id,
                "template_id": plan.template_id,
                "status": plan.status,
                "created_at": plan.created_at.isoformat() if plan.created_at else None,
                "metadata": plan.plan_metadata or {}
            })
        
        return {
            "success": True,
            "message": f"Retrieved {len(plans)} test plan(s) for {ticket_id}",
            "data": {
                "ticket_id": ticket_id,
                "plans": plans,
                "count": len(plans)
            }
        }
    
    except Exception as e:
        logger.error(f"Failed to get ticket history: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve history: {str(e)}")


@router.get("/{test_plan_id}", response_model=GenerateResponse)
async def get_test_plan(
    test_plan_id: str,
    db: Session = Depends(get_db)
):
    """
    Get specific test plan by ID
    
    Returns full content and metadata
    """
    try:
        plan = db.query(TestPlan).filter(TestPlan.id == test_plan_id).first()
        
        if not plan:
            raise HTTPException(status_code=404, detail="Test plan not found")
        
        return {
            "success": True,
            "message": "Test plan retrieved",
            "data": {
                "id": plan.id,
                "ticket_id": plan.ticket_id,
                "template_id": plan.template_id,
                "user_id": plan.user_id,
                "content": plan.content_markdown,
                "sections": plan.content_sections,
                "metadata": plan.plan_metadata,
                "status": plan.status,
                "created_at": plan.created_at.isoformat() if plan.created_at else None
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get test plan: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve test plan: {str(e)}")


@router.delete("/{test_plan_id}", response_model=GenerateResponse)
async def delete_test_plan(
    test_plan_id: str,
    db: Session = Depends(get_db)
):
    """
    Delete a test plan
    
    Removes from database
    """
    try:
        plan = db.query(TestPlan).filter(TestPlan.id == test_plan_id).first()
        
        if not plan:
            raise HTTPException(status_code=404, detail="Test plan not found")
        
        db.delete(plan)
        db.commit()
        
        return {
            "success": True,
            "message": "Test plan deleted",
            "data": None
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete test plan: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete test plan: {str(e)}")


@router.get("/stats/recent", response_model=GenerateResponse)
async def get_generation_stats(db: Session = Depends(get_db)):
    """
    Get generation statistics
    
    Returns success rate, average duration, token usage
    """
    try:
        from ..db_utils import get_generation_stats
        
        stats = get_generation_stats(session=db, days=30)
        
        return {
            "success": True,
            "message": "Statistics retrieved",
            "data": stats
        }
    
    except Exception as e:
        logger.error(f"Failed to get stats: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve statistics: {str(e)}")
