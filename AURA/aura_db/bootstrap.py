"""
Idempotent Django bootstrap helper for standalone AURA CLI modules.
Allows existing scripts (run_aura.py, aura_conversation_engine.py,
onboarding.py, emotion_classifier.py) to use Django ORM and persist
directly to AURA_MAJOR_PROJECT/db.sqlite3.
"""

import os
import sys
from pathlib import Path
from threading import Lock

PROJECT_ROOT = Path(__file__).resolve().parent.parent
_INIT_LOCK = Lock()
_INITIALIZED = False


def setup_django() -> bool:
    """Initializes Django settings and app registry once per process."""
    global _INITIALIZED
    if _INITIALIZED:
        return True

    with _INIT_LOCK:
        if _INITIALIZED:
            return True

        root_str = str(PROJECT_ROOT)
        if root_str not in sys.path:
            sys.path.insert(0, root_str)

        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "aura_project.settings")

        import django
        from django.apps import apps

        if not apps.ready:
            django.setup()

        _INITIALIZED = True
        return True
