# Backend Database Models
from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP, ForeignKey, JSON, Float
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime

Base = declarative_base()

class Settings(Base):
    """Application settings and configurations"""
    __tablename__ = 'settings'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(100), unique=True, nullable=False, index=True)
    value = Column(Text)  # JSON-encoded
    encrypted = Column(Boolean, default=False)
    updated_at = Column(TIMESTAMP, default=func.now(), onupdate=func.now())
    updated_by = Column(String(100))
    
    def __repr__(self):
        return f"<Settings(key='{self.key}')>"


class Template(Base):
    """PDF template metadata and parsed content"""
    __tablename__ = 'templates'
    
    id = Column(String(36), primary_key=True)  # UUID
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    uploaded_at = Column(TIMESTAMP, default=func.now())
    uploaded_by = Column(String(100))
    extracted_text = Column(Text)
    sections = Column(JSON)  # Array of section objects
    template_metadata = Column(JSON)  # {pageCount, fileSize, parseMethod}
    is_active = Column(Boolean, default=False, index=True)
    
    def __repr__(self):
        return f"<Template(id='{self.id}', filename='{self.filename}', active={self.is_active})>"


class RecentTicket(Base):
    """Cached JIRA tickets for quick access"""
    __tablename__ = 'recent_tickets'
    
    ticket_id = Column(String(50), primary_key=True)  # e.g., "VWO-123"
    ticket_data = Column(JSON, nullable=False)  # Full JIRA response
    fetched_at = Column(TIMESTAMP, default=func.now(), index=True)
    fetched_by = Column(String(100))
    access_count = Column(Integer, default=1)
    
    def __repr__(self):
        return f"<RecentTicket(ticket_id='{self.ticket_id}', accessed={self.access_count})>"


class TestPlan(Base):
    """Generated test plan history"""
    __tablename__ = 'test_plans'
    
    id = Column(String(36), primary_key=True)  # UUID
    ticket_id = Column(String(50), nullable=False, index=True)
    template_id = Column(String(36), ForeignKey('templates.id'))
    user_id = Column(String(100), nullable=False, index=True)
    content_markdown = Column(Text, nullable=False)
    content_sections = Column(JSON)
    plan_metadata = Column(JSON)  # {llmProvider, model, tokens, generationTime}
    status = Column(String(20), default='completed')  # completed, failed, in_progress
    created_at = Column(TIMESTAMP, default=func.now(), index=True)
    
    def __repr__(self):
        return f"<TestPlan(id='{self.id}', ticket='{self.ticket_id}', status='{self.status}')>"


class GenerationHistory(Base):
    """Audit log for all generation attempts"""
    __tablename__ = 'generation_history'
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(100), nullable=False, index=True)
    ticket_id = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False)  # success, error
    error_message = Column(Text)
    duration_seconds = Column(Float)
    token_count = Column(Integer)
    created_at = Column(TIMESTAMP, default=func.now(), index=True)
    
    def __repr__(self):
        return f"<GenerationHistory(ticket='{self.ticket_id}', status='{self.status}')>"
