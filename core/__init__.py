"""
Core application modules for the Auto Job-Finder application.

This package contains the main application logic including:
- Application engine for job applications
- Click handler for robust UI interactions
- Database and model management
- Utility functions
"""

from .application_engine import BulletproofApplicationEngine
from .click_handler import RobustClickHandler
from .database import get_session, init_db
from .models import Job, Profile, ApplicationReport

__all__ = [
    'BulletproofApplicationEngine',
    'RobustClickHandler', 
    'get_session',
    'init_db',
    'Job',
    'Profile',
    'ApplicationReport'
]
