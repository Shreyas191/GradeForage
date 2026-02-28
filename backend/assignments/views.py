"""
REST API views for assignments and submissions.

Key design decisions:
  - Assignments can only be created by instructors.
  - Students can only view their own submissions.
  - The upload endpoint saves the file, creates a Submission record,
    dispatches a Celery task, and returns immediately with a 202 status.
"""
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from .models import Assignment, Submission
from .serializers import (
    AssignmentSerializer,
    AssignmentCreateSerializer,
    SubmissionSerializer,
    SubmissionCreateSerializer,
)
from .tasks import grade_submission


class IsInstructor(permissions.BasePermission):
    """Only allow instructors to perform this action."""
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'instructor'


class AssignmentListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/assignments/     → List all assignments
    POST /api/assignments/     → Create an assignment (instructor only)
    """
    queryset = Assignment.objects.all()

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return AssignmentCreateSerializer
        return AssignmentSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsInstructor()]
        return [permissions.IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class AssignmentDetailView(generics.RetrieveAPIView):
    """
    GET /api/assignments/<id>/  → Get assignment details
    """
    queryset = Assignment.objects.all()
    serializer_class = AssignmentSerializer
    permission_classes = [permissions.IsAuthenticated]


class SubmissionUploadView(generics.CreateAPIView):
    """
    POST /api/submissions/

    Upload a student's file for grading. This endpoint:
      1. Validates the file (type, size)
      2. Saves the Submission record with status='pending'
      3. Dispatches an async Celery task for grading
      4. Returns immediately with HTTP 202 (Accepted) and the task ID

    The client can then either:
      - Poll GET /api/submissions/<id>/status/ for updates
      - Connect via WebSocket for real-time push notifications

    WHY 202 ACCEPTED? The server has accepted the request but has not
    yet completed processing. This is the appropriate HTTP status for
    async operations. The response includes the submission ID and Celery
    task ID so the client can track progress.
    """
    serializer_class = SubmissionCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        submission = serializer.save(student=request.user)

        # Dispatch grading task to Celery queue
        task = grade_submission.delay(submission.id)

        # Store the Celery task ID for tracking
        submission.celery_task_id = task.id
        submission.save(update_fields=['celery_task_id'])

        return Response(
            {
                'id': submission.id,
                'status': 'pending',
                'celery_task_id': task.id,
                'message': 'File uploaded successfully. Grading has been queued.',
            },
            status=status.HTTP_202_ACCEPTED,
        )


class SubmissionListView(generics.ListAPIView):
    """
    GET /api/submissions/

    List the authenticated student's submissions.
    Instructors can see all submissions.
    """
    serializer_class = SubmissionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Submission.objects.select_related(
            'assignment', 'student', 'grade_result'
        )
        if user.role == 'instructor':
            return qs.all()
        return qs.filter(student=user)


class SubmissionDetailView(generics.RetrieveAPIView):
    """
    GET /api/submissions/<id>/

    Get detailed submission info including grade results.
    Students can only view their own submissions.
    """
    serializer_class = SubmissionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        qs = Submission.objects.select_related('assignment', 'student', 'grade_result')
        if user.role == 'instructor':
            return qs.all()
        return qs.filter(student=user)


class SubmissionStatusView(APIView):
    """
    GET /api/submissions/<id>/status/

    Lightweight endpoint for polling submission status.
    Returns only status and basic grade info (not the full result).
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        try:
            submission = Submission.objects.select_related('grade_result').get(pk=pk)
        except Submission.DoesNotExist:
            return Response(
                {'error': 'Submission not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Security: students can only check their own submissions
        if request.user.role != 'instructor' and submission.student_id != request.user.id:
            return Response(
                {'error': 'Access denied'},
                status=status.HTTP_403_FORBIDDEN
            )

        data = {
            'id': submission.id,
            'status': submission.status,
            'error_message': submission.error_message,
        }

        if submission.status == 'completed' and hasattr(submission, 'grade_result'):
            data.update({
                'final_grade': submission.grade_result.final_grade,
                'letter_grade': submission.grade_result.letter_grade,
                'plagiarism_flag': submission.grade_result.plagiarism_flag,
            })

        return Response(data)
