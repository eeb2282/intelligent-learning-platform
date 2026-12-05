import os
import sys
from pathlib import Path

_vendor = Path(__file__).resolve().parents[1] / ".vendor"
if _vendor.is_dir():
    sys.path.insert(0, str(_vendor))
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ilp_site.settings")
application = get_wsgi_application()
