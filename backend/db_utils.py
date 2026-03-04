# Utility functions for database operations
import json
import uuid
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from backend.models import Settings, Template, RecentTicket, TestPlan, GenerationHistory
from cryptography.fernet import Fernet
import os
import logging

logger = logging.getLogger(__name__)

# ============================================================
# Encryption Utilities
# ============================================================

def get_cipher():
    """Get Fernet cipher instance using SECRET_KEY from environment"""
    secret_key = os.getenv('SECRET_KEY')
    if not secret_key:
        raise ValueError("SECRET_KEY not set in environment")
    # Ensure key is properly formatted
    return Fernet(secret_key.encode())

def encrypt_sensitive_fields(data: dict) -> dict:
    """Encrypt sensitive fields in configuration data"""
    cipher = get_cipher()
    encrypted_data = data.copy()
    
    sensitive_fields = ['apiToken', 'apiKey', 'api_key', 'token']
    for field in sensitive_fields:
        if field in encrypted_data and encrypted_data[field]:
            encrypted_data[field] = cipher.encrypt(
                encrypted_data[field].encode()
            ).decode()
    
    return encrypted_data

def decrypt_sensitive_fields(data: dict) -> dict:
    """Decrypt sensitive fields in configuration data"""
    cipher = get_cipher()
    decrypted_data = data.copy()
    
    sensitive_fields = ['apiToken', 'apiKey', 'api_key', 'token']
    for field in sensitive_fields:
        if field in decrypted_data and decrypted_data[field]:
            try:
                decrypted_data[field] = cipher.decrypt(
                    decrypted_data[field].encode()
                ).decode()
            except Exception as e:
                logger.warning(f"Failed to decrypt field {field}: {e}")
    
    return decrypted_data

# ============================================================
# Settings Operations
# ============================================================

def get_setting(db: Session, key: str):
    """Get a setting by key, decrypt if encrypted"""
    setting = db.query(Settings).filter(Settings.key == key).first()
    if not setting:
        return None
    
    value = json.loads(setting.value)
    if setting.encrypted:
        value = decrypt_sensitive_fields(value)
    
    return value

def set_setting(db: Session, key: str, value: dict, encrypted: bool = False, user: str = 'system'):
    """Set or update a setting"""
    if encrypted:
        value = encrypt_sensitive_fields(value)
    
    setting = db.query(Settings).filter(Settings.key == key).first()
    
    if setting:
        setting.value = json.dumps(value)
        setting.encrypted = encrypted
        setting.updated_at = datetime.utcnow()
        setting.updated_by = user
    else:
        setting = Settings(
            key=key,
            value=json.dumps(value),
            encrypted=encrypted,
            updated_by=user
        )
        db.add(setting)
    
    db.commit()
    db.refresh(setting)
    logger.info(f"Setting '{key}' updated by {user}")
    return setting

# ============================================================
# Template Operations
# ============================================================

def store_template(db: Session, template_data: dict, user: str):
    """Store new template and deactivate previous ones"""
    # Deactivate all existing templates
    db.query(Template).update({'is_active': False})
    
    # Create new template
    template = Template(
        id=str(uuid.uuid4()),
        filename=template_data['filename'],
        file_path=template_data['file_path'],
        uploaded_by=user,
        extracted_text=template_data.get('extracted_text', ''),
        sections=template_data.get('sections'),
        template_metadata=template_data.get('metadata'),
        is_active=True
    )
    
    db.add(template)
    db.commit()
    db.refresh(template)
    
    logger.info(f"Template {template.id} stored by {user}")
    return template.id

def get_active_template(db: Session):
    """Get the currently active template"""
    return db.query(Template).filter(Template.is_active == True).first()

def get_template_by_id(db: Session, template_id: str):
    """Get template by ID"""
    return db.query(Template).filter(Template.id == template_id).first()

def list_templates(db: Session, limit: int = 10):
    """List recent templates"""
    return db.query(Template).order_by(Template.uploaded_at.desc()).limit(limit).all()

# ============================================================
# Ticket Cache Operations
# ============================================================

def cache_ticket(db: Session, ticket_id: str, ticket_data: dict, user: str):
    """Cache or update JIRA ticket data"""
    cached = db.query(RecentTicket).filter(RecentTicket.ticket_id == ticket_id).first()
    
    if cached:
        cached.ticket_data = ticket_data
        cached.fetched_at = datetime.utcnow()
        cached.access_count += 1
    else:
        cached = RecentTicket(
            ticket_id=ticket_id,
            ticket_data=ticket_data,
            fetched_by=user,
            access_count=1
        )
        db.add(cached)
    
    db.commit()
    prune_old_tickets(db)
    
    logger.info(f"Ticket {ticket_id} cached")
    return cached

def get_cached_ticket(db: Session, ticket_id: str, max_age_seconds: int = 300):
    """Get cached ticket if not expired"""
    cached = db.query(RecentTicket).filter(RecentTicket.ticket_id == ticket_id).first()
    
    if not cached:
        return None
    
    age = (datetime.utcnow() - cached.fetched_at).total_seconds()
    if age > max_age_seconds:
        logger.info(f"Cached ticket {ticket_id} expired (age: {age}s)")
        return None
    
    cached.access_count += 1
    db.commit()
    
    return cached.ticket_data

def prune_old_tickets(db: Session, keep_count: int = 50, max_age_days: int = 7):
    """Remove old cached tickets"""
    # Delete by age
    cutoff = datetime.utcnow() - timedelta(days=max_age_days)
    deleted_by_age = db.query(RecentTicket).filter(
        RecentTicket.fetched_at < cutoff
    ).delete()
    
    # Keep only last N
    total = db.query(RecentTicket).count()
    if total > keep_count:
        tickets_to_keep = db.query(RecentTicket.ticket_id).order_by(
            RecentTicket.fetched_at.desc()
        ).limit(keep_count).all()
        
        keep_ids = [t[0] for t in tickets_to_keep]
        deleted_by_count = db.query(RecentTicket).filter(
            ~RecentTicket.ticket_id.in_(keep_ids)
        ).delete(synchronize_session=False)
    else:
        deleted_by_count = 0
    
    db.commit()
    
    if deleted_by_age or deleted_by_count:
        logger.info(f"Pruned tickets: {deleted_by_age} by age, {deleted_by_count} by count")

# ============================================================
# Test Plan Operations
# ============================================================

def store_test_plan(db: Session, plan_data: dict, user: str):
    """Store generated test plan"""
    test_plan = TestPlan(
        id=str(uuid.uuid4()),
        ticket_id=plan_data['ticketId'],
        template_id=plan_data.get('templateId'),
        user_id=user,
        content_markdown=plan_data['content']['markdown'],
        content_sections=plan_data['content'].get('sections'),
        plan_metadata=plan_data.get('metadata'),
        status='completed'
    )
    
    db.add(test_plan)
    
    # Log to generation history
    log_generation(
        db, user, plan_data['ticketId'], 'success',
        duration=plan_data.get('metadata', {}).get('generationTime'),
        tokens=plan_data.get('metadata', {}).get('tokenCount')
    )
    
    db.commit()
    db.refresh(test_plan)
    
    logger.info(f"Test plan {test_plan.id} stored for ticket {test_plan.ticket_id}")
    return test_plan.id

def get_test_plan(db: Session, test_plan_id: str):
    """Get test plan by ID"""
    return db.query(TestPlan).filter(TestPlan.id == test_plan_id).first()

def get_user_history(db: Session, user_id: str, limit: int = 10):
    """Get user's test plan generation history"""
    return db.query(TestPlan).filter(
        TestPlan.user_id == user_id
    ).order_by(TestPlan.created_at.desc()).limit(limit).all()

def get_ticket_history(db: Session, ticket_id: str):
    """Get all test plans for a specific ticket"""
    return db.query(TestPlan).filter(
        TestPlan.ticket_id == ticket_id
    ).order_by(TestPlan.created_at.desc()).all()

# ============================================================
# Generation History & Logging
# ============================================================

def log_generation(db: Session, user_id: str, ticket_id: str, status: str,
                  error_message: str = None, duration: float = None, tokens: int = None):
    """Log generation attempt to audit history"""
    history = GenerationHistory(
        user_id=user_id,
        ticket_id=ticket_id,
        status=status,
        error_message=error_message,
        duration_seconds=duration,
        token_count=tokens
    )
    
    db.add(history)
    db.commit()
    
    logger.info(f"Logged generation: {ticket_id} - {status}")

def get_generation_stats(db: Session, user_id: str = None, days: int = 30):
    """Get generation statistics"""
    cutoff = datetime.utcnow() - timedelta(days=days)
    
    query = db.query(GenerationHistory).filter(
        GenerationHistory.created_at >= cutoff
    )
    
    if user_id:
        query = query.filter(GenerationHistory.user_id == user_id)
    
    all_generations = query.all()
    
    total = len(all_generations)
    successful = len([g for g in all_generations if g.status == 'success'])
    failed = total - successful
    
    avg_duration = sum([g.duration_seconds for g in all_generations if g.duration_seconds]) / total if total > 0 else 0
    total_tokens = sum([g.token_count for g in all_generations if g.token_count])
    
    return {
        'total': total,
        'successful': successful,
        'failed': failed,
        'success_rate': (successful / total * 100) if total > 0 else 0,
        'avg_duration_seconds': round(avg_duration, 2),
        'total_tokens': total_tokens
    }
