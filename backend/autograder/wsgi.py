"""
WSGI config for AutoGrader project.
Used by gunicorn for HTTP-only deployments (without WebSocket support).
For full functionality including WebSockets, use the ASGI config with daphne.
"""
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'autograder.settings')
application = get_wsgi_application()
