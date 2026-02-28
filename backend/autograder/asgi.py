"""
ASGI config for AutoGrader project.

Configures Django Channels to handle both HTTP and WebSocket protocols.
WebSocket connections are used to push real-time grading status updates
to the frontend without polling.
"""
import os
from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'autograder.settings')

# Initialize Django ASGI application early to ensure the AppRegistry
# is populated before importing code that may depend on ORM models.
django_asgi_app = get_asgi_application()

# Import WebSocket URL routing after Django setup
from assignments.routing import websocket_urlpatterns  # noqa: E402

application = ProtocolTypeRouter({
    # HTTP requests handled by standard Django views
    'http': django_asgi_app,
    # WebSocket connections for real-time grading status updates
    'websocket': AllowedHostsOriginValidator(
        AuthMiddlewareStack(
            URLRouter(websocket_urlpatterns)
        )
    ),
})
