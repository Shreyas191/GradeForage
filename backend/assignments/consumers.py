"""
WebSocket consumer for real-time grading status updates.

When a student connects via WebSocket, they join a channel group
specific to their user ID. When the Celery worker completes grading,
it sends a message to this group, and the consumer pushes it to
the student's browser — no polling required.

Flow:
  Browser → WebSocket connect → Join group 'grading_user_{user_id}'
  Celery Worker → grade_submission completes → Send to group
  Consumer → Receives group message → Push to WebSocket client
"""
import json
import logging
from channels.generic.websocket import AsyncWebsocketConsumer

logger = logging.getLogger(__name__)


class GradingConsumer(AsyncWebsocketConsumer):
    """
    WebSocket consumer for per-user grading updates.

    Connection URL: ws://host/ws/grading/
    The user is identified from the WebSocket scope (via AuthMiddleware).
    """

    async def connect(self):
        """Accept connection and add user to their personal channel group."""
        self.user = self.scope.get('user')

        # Anonymous users can't receive grading updates
        if not self.user or self.user.is_anonymous:
            await self.close()
            return

        self.group_name = f'grading_user_{self.user.id}'

        # Join the user's channel group
        await self.channel_layer.group_add(
            self.group_name,
            self.channel_name
        )

        await self.accept()
        logger.info(f"WebSocket connected: user {self.user.id}")

    async def disconnect(self, close_code):
        """Remove user from their channel group on disconnect."""
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(
                self.group_name,
                self.channel_name
            )
            logger.info(f"WebSocket disconnected: user {self.user.id}")

    async def grading_update(self, event):
        """
        Handler for grading update messages sent from the Celery task.
        Called when a message with type='grading_update' is sent to the group.
        """
        # Forward the message to the WebSocket client
        await self.send(text_data=json.dumps({
            'type': 'grading_update',
            'submission_id': event.get('submission_id'),
            'assignment_title': event.get('assignment_title'),
            'status': event.get('status'),
            'final_grade': event.get('final_grade'),
            'letter_grade': event.get('letter_grade'),
            'plagiarism_flag': event.get('plagiarism_flag'),
            'error': event.get('error'),
        }))
