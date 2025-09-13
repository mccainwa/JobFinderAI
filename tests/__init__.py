"""
Test modules for the Auto Job-Finder application.

This package contains testing utilities and test suites for:
- Application engine testing
- Click handler validation
- End-to-end application flow testing
- Performance and reliability testing
"""

from .test_application import QuickFixTest
from .test_bulletproof_engine import BulletproofEngineTest

__all__ = [
    'QuickFixTest',
    'BulletproofEngineTest'
]
