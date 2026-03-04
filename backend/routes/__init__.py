"""
API Routes Package
Exposes backend services via HTTP endpoints
"""

from .settings import router as settings_router
from .jira import router as jira_router
from .templates import router as templates_router
from .testplan import router as testplan_router

__all__ = [
    'settings_router',
    'jira_router',
    'templates_router',
    'testplan_router'
]
