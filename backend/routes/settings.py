"""
Settings API Routes
Handles configuration management (JIRA, LLM providers)
"""

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional,List
from sqlalchemy.orm import Session

from ..database import get_db
from ..db_utils import get_setting, set_setting

router = APIRouter(prefix="/api/settings", tags=["settings"])


# Request/Response Models
class JiraSettings(BaseModel):
    """JIRA configuration settings"""
    baseUrl: str = Field(..., description="JIRA instance URL")
    username: str = Field(..., description="JIRA user email")
    apiToken: str = Field(..., description="JIRA API token")
    timeout: int = Field(30, description="Request timeout in seconds")


class LLMSettings(BaseModel):
    """LLM provider configuration"""
    provider: str = Field(..., description="Provider name (azure/groq/ollama)")
    endpoint: str = Field(..., description="API endpoint URL")
    apiKey: Optional[str] = Field(None, description="API key (not needed for Ollama)")
    deploymentName: Optional[str] = Field(None, description="Deployment/model name")
    apiVersion: Optional[str] = Field("2024-08-01-preview", description="API version")
    timeout: int = Field(60, description="Request timeout in seconds")
    maxRetries: int = Field(3, description="Maximum retry attempts")


class SettingsResponse(BaseModel):
    """Generic settings response"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None


# JIRA Settings Endpoints
@router.post("/jira", response_model=SettingsResponse)
async def save_jira_settings(
    settings: JiraSettings,
    db: Session = Depends(get_db)
):
    """
    Save JIRA configuration settings
    
    Credentials are encrypted before storage
    """
    try:
        # Store as JSON (encrypted by db_utils)
        settings_dict = settings.dict()
        set_setting(
            db=db,
            key="jira_config",
            value=settings_dict,
            encrypted=True,  # Encrypt sensitive fields
            user="system"
        )
        
        return {
            "success": True,
            "message": "JIRA settings saved successfully",
            "data": None  # Don't return credentials
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save settings: {str(e)}")


@router.get("/jira", response_model=SettingsResponse)
async def get_jira_settings(db: Session = Depends(get_db)):
    """
    Get JIRA configuration settings
    
    Returns decrypted settings (API token masked)
    """
    try:
        settings = get_setting(db=db, key="jira_config")
        
        if not settings:
            return {
                "success": True,
                "message": "No JIRA settings configured",
                "data": None
            }
        
        # Mask API token for security
        if isinstance(settings, dict) and 'apiToken' in settings:
            settings['apiToken'] = '*' * 12 + settings['apiToken'][-4:] if len(settings['apiToken']) > 4 else '****'
        
        return {
            "success": True,
            "message": "JIRA settings retrieved",
            "data": settings
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get settings: {str(e)}")


# LLM Settings Endpoints
@router.post("/llm", response_model=SettingsResponse)
async def save_llm_settings(
    settings: LLMSettings,
    db: Session = Depends(get_db)
):
    """
    Save LLM provider configuration
    
    Credentials are encrypted before storage
    """
    try:
        settings_dict = settings.dict()
        
        # Validate provider
        valid_providers = ['azure', 'groq', 'ollama']
        if settings.provider not in valid_providers:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid provider. Must be one of: {', '.join(valid_providers)}"
            )
        
        # Store configuration
        set_setting(
            db=db,
            key="llm_config",
            value=settings_dict,
            encrypted=True,
            user="system"
        )
        
        return {
            "success": True,
            "message": f"{settings.provider.upper()} settings saved successfully",
            "data": None
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save settings: {str(e)}")


@router.get("/llm", response_model=SettingsResponse)
async def get_llm_settings(db: Session = Depends(get_db)):
    """
    Get LLM provider configuration
    
    Returns decrypted settings (API key masked)
    """
    try:
        settings = get_setting(db=db, key="llm_config")
        
        if not settings:
            return {
                "success": True,
                "message": "No LLM settings configured",
                "data": None
            }
        
        # Mask API key for security
        if isinstance(settings, dict) and 'apiKey' in settings and settings['apiKey']:
            settings['apiKey'] = '*' * 12 + settings['apiKey'][-4:] if len(settings['apiKey']) > 4 else '****'
        
        return {
            "success": True,
            "message": "LLM settings retrieved",
            "data": settings
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get settings: {str(e)}")


@router.get("/llm/models", response_model=SettingsResponse)
async def get_available_models():
    """
    Get list of available LLM models per provider
    
    Static list of known models
    """
    models = {
        "azure": [
            "gpt-4o-mini",
            "gpt-4o",
            "gpt-4-turbo",
            "gpt-4",
            "gpt-35-turbo"
        ],
        "groq": [
            "llama3-70b-8192",
            "llama3-8b-8192",
            "mixtral-8x7b-32768",
            "gemma-7b-it"
        ],
        "ollama": [
            "llama3",
            "mistral",
            "codellama",
            "phi3"
        ]
    }
    
    return {
        "success": True,
        "message": "Available models retrieved",
        "data": models
    }
