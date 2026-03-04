# Database Management SOP
**Layer:** Architecture (Layer 1)  
**Purpose:** Define database schema, operations, and maintenance procedures  
**Owner:** Backend Service  
**Last Updated:** 2026-03-04

---

## 🎯 Goal

Maintain persistent storage for settings, templates, tickets, and generated test plans using SQLite with SQLAlchemy ORM.

---

## 📊 Database Schema

### Table: `settings`
Stores JIRA and LLM provider configurations.

```sql
CREATE TABLE settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    key VARCHAR(100) UNIQUE NOT NULL,
    value TEXT,  -- JSON-encoded
    encrypted BOOLEAN DEFAULT FALSE,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_by VARCHAR(100)
);
```

**Key Values:**
- `jira_config`: `{"baseUrl": "...", "username": "...", "apiToken": "encrypted"}`
- `azure_config`: `{"endpoint": "...", "apiKey": "encrypted", "deployment": "...", "apiVersion": "..."}`
- `app_config`: `{"maxUploadSize": 5, "retentionDays": 90, ...}`

### Table: `templates`
Stores uploaded PDF template metadata and parsed content.

```sql
CREATE TABLE templates (
    id VARCHAR(36) PRIMARY KEY,  -- UUID
    filename VARCHAR(255) NOT NULL,
    file_path VARCHAR(500) NOT NULL,
    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    uploaded_by VARCHAR(100),
    extracted_text TEXT,
    sections JSON,  -- Array of section objects
    metadata JSON,   -- {pageCount, fileSize, parseMethod}
    is_active BOOLEAN DEFAULT FALSE,
    INDEX idx_active (is_active)
);
```

### Table: `recent_tickets`
Caches recently fetched JIRA tickets for quick access.

```sql
CREATE TABLE recent_tickets (
    ticket_id VARCHAR(50) PRIMARY KEY,  -- e.g., "VWO-123"
    ticket_data JSON NOT NULL,  -- Full JIRA response
    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    fetched_by VARCHAR(100),
    access_count INTEGER DEFAULT 1,
    INDEX idx_fetched_at (fetched_at DESC)
);
```

**Retention:** Last 50 tickets, or 7 days, whichever comes first

### Table: `test_plans`
Stores generated test plan history.

```sql
CREATE TABLE test_plans (
    id VARCHAR(36) PRIMARY KEY,  -- UUID
    ticket_id VARCHAR(50) NOT NULL,
    template_id VARCHAR(36),
    user_id VARCHAR(100) NOT NULL,
    content_markdown TEXT NOT NULL,
    content_sections JSON,
    metadata JSON,  -- {llmProvider, model, tokens, generationTime}
    status VARCHAR(20) DEFAULT 'completed',  -- completed, failed, in_progress
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_ticket_id (ticket_id),
    INDEX idx_user_created (user_id, created_at DESC),
    FOREIGN KEY (template_id) REFERENCES templates(id)
);
```

### Table: `generation_history`
Audit log for all generation attempts (success and failure).

```sql
CREATE TABLE generation_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id VARCHAR(100) NOT NULL,
    ticket_id VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL,  -- success, error
    error_message TEXT,
    duration_seconds REAL,
    token_count INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_user_date (user_id, created_at DESC)
);
```

---

## 🔧 Common Operations

### 1. Initialize Database

```python
from sqlalchemy import create_engine
from models import Base

def init_db(db_path='data/app.db'):
    engine = create_engine(f'sqlite:///{db_path}')
    Base.metadata.create_all(engine)
    return engine
```

### 2. Get/Set Settings

```python
from cryptography.fernet import Fernet

def get_setting(session, key):
    setting = session.query(Settings).filter_by(key=key).first()
    if not setting:
        return None
    value = json.loads(setting.value)
    if setting.encrypted:
        value = decrypt_sensitive_fields(value)
    return value

def set_setting(session, key, value, encrypted=False, user='system'):
    if encrypted:
        value = encrypt_sensitive_fields(value)
    
    setting = session.query(Settings).filter_by(key=key).first()
    if setting:
        setting.value = json.dumps(value)
        setting.updated_at = datetime.utcnow()
        setting.updated_by = user
    else:
        setting = Settings(
            key=key,
            value=json.dumps(value),
            encrypted=encrypted,
            updated_by=user
        )
        session.add(setting)
    session.commit()
```

### 3. Store/Retrieve Template

```python
def store_template(session, template_data, user):
    # Deactivate previous templates
    session.query(Template).update({'is_active': False})
    
    # Create new template
    template = Template(
        id=str(uuid.uuid4()),
        filename=template_data['filename'],
        file_path=template_data['file_path'],
        uploaded_by=user,
        extracted_text=template_data['extracted_text'],
        sections=json.dumps(template_data['sections']),
        metadata=json.dumps(template_data['metadata']),
        is_active=True
    )
    session.add(template)
    session.commit()
    return template.id

def get_active_template(session):
    return session.query(Template).filter_by(is_active=True).first()
```

### 4. Cache/Fetch Ticket

```python
def cache_ticket(session, ticket_id, ticket_data, user):
    # Check if exists
    cached = session.query(RecentTicket).filter_by(ticket_id=ticket_id).first()
    
    if cached:
        # Update existing
        cached.ticket_data = json.dumps(ticket_data)
        cached.fetched_at = datetime.utcnow()
        cached.access_count += 1
    else:
        # Insert new
        cached = RecentTicket(
            ticket_id=ticket_id,
            ticket_data=json.dumps(ticket_data),
            fetched_by=user,
            access_count=1
        )
        session.add(cached)
    
    session.commit()
    
    # Prune old entries (keep last 50)
    prune_old_tickets(session)

def get_cached_ticket(session, ticket_id, max_age_seconds=3600):
    cached = session.query(RecentTicket).filter_by(ticket_id=ticket_id).first()
    if not cached:
        return None
    
    # Check age
    age = (datetime.utcnow() - cached.fetched_at).total_seconds()
    if age > max_age_seconds:
        return None
    
    cached.access_count += 1
    session.commit()
    return json.loads(cached.ticket_data)
```

### 5. Store Test Plan

```python
def store_test_plan(session, plan_data, user):
    test_plan = TestPlan(
        id=str(uuid.uuid4()),
        ticket_id=plan_data['ticketId'],
        template_id=plan_data.get('templateId'),
        user_id=user,
        content_markdown=plan_data['content']['markdown'],
        content_sections=json.dumps(plan_data['content']['sections']),
        metadata=json.dumps(plan_data['metadata']),
        status='completed'
    )
    session.add(test_plan)
    
    # Log to history
    log_generation(session, user, plan_data['ticketId'], 'success',
                   duration=plan_data['metadata'].get('generationTime'),
                   tokens=plan_data['metadata'].get('tokenCount'))
    
    session.commit()
    return test_plan.id
```

### 6. Query Test Plan History

```python
def get_user_history(session, user_id, limit=10):
    return session.query(TestPlan)\
        .filter_by(user_id=user_id)\
        .order_by(TestPlan.created_at.desc())\
        .limit(limit)\
        .all()

def get_ticket_history(session, ticket_id):
    return session.query(TestPlan)\
        .filter_by(ticket_id=ticket_id)\
        .order_by(TestPlan.created_at.desc())\
        .all()
```

---

## 🔒 Security

### Encryption for Sensitive Fields

```python
from cryptography.fernet import Fernet
import os

def get_cipher():
    key = os.getenv('SECRET_KEY').encode()
    return Fernet(key)

def encrypt_sensitive_fields(data):
    cipher = get_cipher()
    if 'apiToken' in data:
        data['apiToken'] = cipher.encrypt(data['apiToken'].encode()).decode()
    if 'apiKey' in data:
        data['apiKey'] = cipher.encrypt(data['apiKey'].encode()).decode()
    return data

def decrypt_sensitive_fields(data):
    cipher = get_cipher()
    if 'apiToken' in data:
        data['apiToken'] = cipher.decrypt(data['apiToken'].encode()).decode()
    if 'apiKey' in data:
        data['apiKey'] = cipher.decrypt(data['apiKey'].encode()).decode()
    return data
```

**Secret Key Generation:**
```python
import secrets
print(secrets.token_urlsafe(32))
```

---

## 🧹 Maintenance Tasks

### Cleanup Old Tickets (Daily Cron)
```python
def prune_old_tickets(session, keep_count=50, max_age_days=7):
    # Delete by age
    cutoff = datetime.utcnow() - timedelta(days=max_age_days)
    session.query(RecentTicket)\
        .filter(RecentTicket.fetched_at < cutoff)\
        .delete()
    
    # Keep only last N
    subquery = session.query(RecentTicket.ticket_id)\
        .order_by(RecentTicket.fetched_at.desc())\
        .limit(keep_count)\
        .subquery()
    
    session.query(RecentTicket)\
        .filter(~RecentTicket.ticket_id.in_(subquery))\
        .delete(synchronize_session=False)
    
    session.commit()
```

### Archive Old Test Plans (Monthly)
```python
def archive_old_plans(session, retention_days=90):
    cutoff = datetime.utcnow() - timedelta(days=retention_days)
    
    # Export to archive file
    old_plans = session.query(TestPlan)\
        .filter(TestPlan.created_at < cutoff)\
        .all()
    
    archive_path = f'archives/testplans_{datetime.now().strftime("%Y%m")}.json'
    export_to_archive(old_plans, archive_path)
    
    # Delete from database
    session.query(TestPlan)\
        .filter(TestPlan.created_at < cutoff)\
        .delete()
    
    session.commit()
```

### Database Backup
```bash
# Daily backup script
sqlite3 data/app.db ".backup 'backups/app_$(date +%Y%m%d).db'"

# Weekly backup with compression
tar -czf backups/app_weekly_$(date +%Y%m%d).tar.gz data/app.db
```

---

## 📊 Monitoring

### Health Checks
```python
def check_db_health(session):
    checks = {
        'connection': False,
        'settings_count': 0,
        'templates_count': 0,
        'recent_plans_count': 0
    }
    
    try:
        # Test connection
        session.execute('SELECT 1')
        checks['connection'] = True
        
        # Count records
        checks['settings_count'] = session.query(Settings).count()
        checks['templates_count'] = session.query(Template).count()
        checks['recent_plans_count'] = session.query(TestPlan)\
            .filter(TestPlan.created_at > datetime.utcnow() - timedelta(days=7))\
            .count()
        
        return {'status': 'healthy', 'checks': checks}
    except Exception as e:
        return {'status': 'unhealthy', 'error': str(e)}
```

### Performance Metrics
- Query execution time (log slow queries >100ms)
- Database size growth
- Table row counts
- Index usage stats

---

## 📝 Migration Strategy

**Version Control:**
- Use Alembic for schema migrations
- Store migration scripts in `backend/migrations/`
- Test migrations on copy before production

**Example Migration:**
```python
# migrations/versions/001_add_embedding_column.py
def upgrade():
    op.add_column('templates', 
        sa.Column('embedding', sa.JSON(), nullable=True))

def downgrade():
    op.drop_column('templates', 'embedding')
```

---

## 🧪 Test Database

**Setup:**
```python
@pytest.fixture
def test_db():
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()
```

**Teardown:** In-memory DB auto-clears after test

---

## 📚 References

- SQLAlchemy ORM: https://docs.sqlalchemy.org/
- SQLite JSON support: https://www.sqlite.org/json1.html
- Cryptography (Fernet): https://cryptography.io/

**Last Update:** 2026-03-04  
**Next Review:** 2026-06-01
