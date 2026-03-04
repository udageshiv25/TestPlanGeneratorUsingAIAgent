"""
Templates API Routes
Handles PDF template upload and management
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
import tempfile
import os
import logging

from ..database import get_db
from ..db_utils import store_template, get_active_template
from ..services.pdf_parser import PDFParser
from ..models import Template

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/templates", tags=["templates"])


# Response Models
class TemplateResponse(BaseModel):
    """Template operation response"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None


class TemplateInfo(BaseModel):
    """Template metadata"""
    id: str
    filename: str
    section_count: int
    character_count: int
    file_size: int
    uploaded_at: str
    uploaded_by: str
    is_active: bool


# Route Handlers
@router.post("/upload", response_model=TemplateResponse)
async def upload_template(
    file: UploadFile = File(...),
    user_id: str = "system",
    db: Session = Depends(get_db)
):
    """
    Upload and parse PDF template
    
    File is validated, text extracted, sections identified, then stored
    """
    # Validate file type
    if not file.filename.endswith('.pdf'):
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Only PDF files are allowed."
        )
    
    # Create temporary file
    temp_file = None
    try:
        # Save uploaded file to temp location
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_path = temp_file.name
        
        # Parse PDF
        parser = PDFParser(storage_dir='./data/templates')
        
        try:
            parsed_data = parser.parse_template(temp_path, file.filename)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))
        
        # Store in database
        template_id = store_template(
            db=db,
            template_data=parsed_data,
            user=user_id
        )
        
        return {
            "success": True,
            "message": f"Template '{file.filename}' uploaded successfully",
            "data": {
                "id": template_id,
                "filename": parsed_data['filename'],
                "section_count": len(parsed_data.get('sections', [])),
                "sections": parsed_data.get('sections', [])
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Template upload failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")
    finally:
        # Cleanup temp file
        if temp_file and os.path.exists(temp_path):
            try:
                os.unlink(temp_path)
            except:
                pass


@router.get("/", response_model=TemplateResponse)
async def get_templates(
    active_only: bool = False,
    db: Session = Depends(get_db)
):
    """
    Get all templates
    
    Optionally filter to active template only
    """
    try:
        query = db.query(Template)
        
        if active_only:
            query = query.filter(Template.is_active == True)
        
        templates = query.order_by(Template.uploaded_at.desc()).all()
        
        template_list = []
        for template in templates:
            metadata = template.template_metadata or {}
            template_list.append({
                "id": template.id,
                "filename": template.filename,
                "section_count": metadata.get('section_count', 0),
                "character_count": metadata.get('character_count', 0),
                "file_size": metadata.get('file_size', 0),
                "uploaded_at": template.uploaded_at.isoformat() if template.uploaded_at else None,
                "uploaded_by": template.uploaded_by,
                "is_active": template.is_active
            })
        
        return {
            "success": True,
            "message": f"Retrieved {len(template_list)} template(s)",
            "data": {
                "templates": template_list,
                "count": len(template_list)
            }
        }
    
    except Exception as e:
        logger.error(f"Failed to get templates: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve templates: {str(e)}")


@router.get("/{template_id}", response_model=TemplateResponse)
async def get_template_details(
    template_id: str,
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific template
    
    Includes sections and extracted text
    """
    try:
        template = db.query(Template).filter(Template.id == template_id).first()
        
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")
        
        return {
            "success": True,
            "message": "Template details retrieved",
            "data": {
                "id": template.id,
                "filename": template.filename,
                "file_path": template.file_path,
                "extracted_text": template.extracted_text,
                "sections": template.sections,
                "metadata": template.template_metadata,
                "uploaded_at": template.uploaded_at.isoformat() if template.uploaded_at else None,
                "uploaded_by": template.uploaded_by,
                "is_active": template.is_active
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get template details: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrieve template: {str(e)}")


@router.post("/{template_id}/activate", response_model=TemplateResponse)
async def activate_template(
    template_id: str,
    db: Session = Depends(get_db)
):
    """
    Set a template as active
    
    Deactivates all other templates
    """
    try:
        template = db.query(Template).filter(Template.id == template_id).first()
        
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")
        
        # Deactivate all templates
        db.query(Template).update({"is_active": False})
        
        # Activate this template
        template.is_active = True
        db.commit()
        
        return {
            "success": True,
            "message": f"Template '{template.filename}' activated",
            "data": {
                "id": template.id,
                "filename": template.filename,
                "is_active": True
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to activate template: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to activate template: {str(e)}")


@router.delete("/{template_id}", response_model=TemplateResponse)
async def delete_template(
    template_id: str,
    db: Session = Depends(get_db)
):
    """
    Delete a template
    
    Removes from database and deletes file
    """
    try:
        template = db.query(Template).filter(Template.id == template_id).first()
        
        if not template:
            raise HTTPException(status_code=404, detail="Template not found")
        
        # Delete file if exists
        if template.file_path and os.path.exists(template.file_path):
            try:
                os.unlink(template.file_path)
            except Exception as e:
                logger.warning(f"Failed to delete template file: {str(e)}")
        
        # Delete from database
        db.delete(template)
        db.commit()
        
        return {
            "success": True,
            "message": f"Template '{template.filename}' deleted",
            "data": None
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete template: {str(e)}")
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to delete template: {str(e)}")
