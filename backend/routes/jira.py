"""
JIRA API Routes
Handles ticket fetching and recent tickets
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
import logging

from ..database import get_db
from ..db_utils import get_setting, get_cached_ticket
from ..services.jira_client import JiraClient
from ..models import RecentTicket

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/jira", tags=["jira"])


# Request/Response Models
class FetchTicketRequest(BaseModel):
    """Request to fetch JIRA ticket"""
    ticketId: str = Field(..., description="JIRA ticket ID (e.g., PROJ-123)")
    userId: str = Field(..., description="User requesting the ticket")


class TicketResponse(BaseModel):
    """JIRA ticket response"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None


# Helper Functions
def get_jira_client(db: Session) -> JiraClient:
    """
    Create JIRA client from stored settings
    
    Raises:
        HTTPException: If JIRA not configured
    """
    settings = get_setting(db=db, key="jira_config")
    
    if not settings:
        raise HTTPException(
            status_code=400,
            detail="JIRA not configured. Please configure JIRA settings first."
        )
    
    try:
        client = JiraClient(
            base_url=settings.get('baseUrl', ''),
            username=settings.get('username', ''),
            api_token=settings.get('apiToken', ''),
            timeout=settings.get('timeout', 30)
        )
        return client
    except Exception as e:
        logger.error(f"Failed to create JIRA client: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to initialize JIRA client: {str(e)}"
        )


# Route Handlers
@router.post("/fetch", response_model=TicketResponse)
async def fetch_ticket(
    request: FetchTicketRequest,
    db: Session = Depends(get_db)
):
    """
    Fetch JIRA ticket data
    
    Uses cache if available (5 min TTL), otherwise fetches from JIRA API
    """
    try:
        # Try cache first
        cached_data = get_cached_ticket(db=db, ticket_id=request.ticketId)
        
        if cached_data:
            logger.info(f"Returning cached ticket: {request.ticketId}")
            return {
                "success": True,
                "message": f"Ticket {request.ticketId} retrieved (cached)",
                "data": {
                    **cached_data,
                    "cached": True
                }
            }
        
        # Fetch from JIRA
        jira_client = get_jira_client(db)
        
        try:
            ticket_data = jira_client.fetch_ticket(request.ticketId)
            
            # Cache the result (done in JiraClient)
            from ..db_utils import cache_ticket
            cache_ticket(
                db=db,
                ticket_id=request.ticketId,
                ticket_data=ticket_data,
                user=request.userId
            )
            
            return {
                "success": True,
                "message": f"Ticket {request.ticketId} retrieved from JIRA",
                "data": {
                    **ticket_data,
                    "cached": False
                }
            }
            
        except ValueError as e:
            # Invalid ticket ID format
            raise HTTPException(status_code=400, detail=str(e))
        
        except Exception as e:
            error_msg = str(e)
            
            # Map JIRA errors to HTTP status codes
            if '401' in error_msg:
                raise HTTPException(status_code=401, detail="JIRA authentication failed")
            elif '403' in error_msg:
                raise HTTPException(status_code=403, detail="Access denied to ticket")
            elif '404' in error_msg:
                raise HTTPException(status_code=404, detail=f"Ticket {request.ticketId} not found")
            elif '429' in error_msg:
                raise HTTPException(status_code=429, detail="JIRA rate limit exceeded")
            else:
                raise HTTPException(status_code=500, detail=f"Failed to fetch ticket: {error_msg}")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error fetching ticket: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Internal error: {str(e)}")


@router.get("/recent", response_model=TicketResponse)
async def get_recent_tickets(
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """
    Get recently fetched tickets
    
    Returns cached tickets sorted by most recent
    """
    try:
        # Query recent tickets from database
        recent = db.query(RecentTicket)\
            .order_by(RecentTicket.fetched_at.desc())\
            .limit(limit)\
            .all()
        
        tickets = []
        for ticket in recent:
            ticket_data = ticket.ticket_data or {}
            tickets.append({
                "ticket_id": ticket.ticket_id,
                "summary": ticket_data.get('summary', ''),
                "status": ticket_data.get('status', ''),
                "fetched_at": ticket.fetched_at.isoformat() if ticket.fetched_at else None,
                "access_count": ticket.access_count
            })
        
        return {
            "success": True,
            "message": f"Retrieved {len(tickets)} recent tickets",
            "data": {
                "tickets": tickets,
                "count": len(tickets)
            }
        }
    
    except Exception as e:
        logger.error(f"Failed to get recent tickets: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve recent tickets: {str(e)}")


@router.post("/test-connection", response_model=TicketResponse)
async def test_jira_connection(db: Session = Depends(get_db)):
    """
    Test JIRA connection with stored credentials
    
    Returns connection status and user info
    """
    try:
        jira_client = get_jira_client(db)
        result = jira_client.test_connection()
        
        if result['success']:
            return {
                "success": True,
                "message": "JIRA connection successful",
                "data": result
}
        else:
            raise HTTPException(status_code=500, detail=result['message'])
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Connection test failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Connection test failed: {str(e)}")
