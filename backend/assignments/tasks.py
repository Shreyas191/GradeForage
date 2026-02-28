"""
Celery task for asynchronous grading.

WHY ASYNC? Grading involves CPU-intensive operations:
  - Text grading: TF-IDF vectorization, cosine similarity, Levenshtein distance
  - Code grading: subprocess execution, AST parsing, similarity computation

If these ran synchronously in the Django request-response cycle:
  1. The web server thread would be blocked for 5-30+ seconds per submission
  2. Under load (e.g., 100 students submitting at once), all server threads
     would be occupied, making the entire application unresponsive
  3. HTTP timeouts would cause failed requests

By offloading to Celery:
  1. The API returns immediately with a task ID (sub-100ms response)
  2. Multiple Celery workers process grading tasks in parallel
  3. Workers can be scaled horizontally (add more worker containers)
  4. Failed tasks are automatically retried (max 3 attempts)
  5. Task timeouts prevent runaway processes from consuming resources
  6. The web server stays responsive for all users

Architecture flow:
  Student Upload → Django API → Save to DB → Push to Redis Queue → Return task_id
                   Celery Worker ← Pull from Redis Queue
                   Worker: Grade → Update DB → Push WebSocket notification
"""
import time
import logging
from celery import shared_task
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync

logger = logging.getLogger(__name__)


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=30,
    time_limit=120,         # Hard kill after 2 minutes
    soft_time_limit=90,     # Raise exception after 90 seconds
    acks_late=True,         # Don't acknowledge until task completes
    track_started=True,     # Report when task starts processing
)
def grade_submission(self, submission_id: int):
    """
    Main grading task dispatched by the upload API.

    This task:
      1. Loads the Submission and associated ReferenceFile from the database
      2. Updates status to 'processing'
      3. Delegates to the appropriate grader (text or code)
      4. Saves the GradeResult to the database
      5. Updates status to 'completed' (or 'failed' on error)
      6. Sends a WebSocket notification so the frontend updates in real-time

    Retry logic: If a transient error occurs (e.g., database connection drop),
    the task will retry up to 3 times with a 30-second delay between attempts.
    """
    from assignments.models import Submission, GradeResult
    from assignments.grading.text_grader import grade_text_submission
    from assignments.grading.code_grader import grade_code_submission

    start_time = time.time()

    try:
        submission = Submission.objects.select_related(
            'assignment__reference_file'
        ).get(id=submission_id)
    except Submission.DoesNotExist:
        logger.error(f"Submission {submission_id} not found.")
        return

    # ---- Update status to 'processing' ----
    submission.status = 'processing'
    submission.save(update_fields=['status'])
    _send_status_update(submission, 'processing')

    try:
        assignment = submission.assignment
        reference = assignment.reference_file

        student_file_path = submission.file.path
        reference_file_path = reference.file.path

        # ---- Delegate to the appropriate grading engine ----
        if assignment.assignment_type == 'text':
            result = grade_text_submission(student_file_path, reference_file_path)
        elif assignment.assignment_type == 'code':
            result = grade_code_submission(
                student_file_path,
                reference_file_path,
                test_cases=reference.test_cases or [],
                expected_output=reference.expected_output or '',
            )
        else:
            raise ValueError(f"Unknown assignment type: {assignment.assignment_type}")

        processing_time = round(time.time() - start_time, 2)

        # ---- Save the grade result ----
        GradeResult.objects.update_or_create(
            submission=submission,
            defaults={
                'similarity_score': result['similarity_score'],
                'plagiarism_flag': result['plagiarism_flag'],
                'test_case_score': result.get('test_case_score', 0.0),
                'structural_score': result.get('structural_score', 0.0),
                'final_grade': result['final_grade'],
                'letter_grade': result['letter_grade'],
                'feedback': result['feedback'],
                'processing_time': processing_time,
            }
        )

        # ---- Mark submission as completed ----
        submission.status = 'completed'
        submission.save(update_fields=['status'])
        _send_status_update(submission, 'completed', result)

        logger.info(
            f"Submission {submission_id} graded: "
            f"{result['letter_grade']} ({result['final_grade']}%) "
            f"in {processing_time}s"
        )

    except Exception as exc:
        processing_time = round(time.time() - start_time, 2)
        error_msg = str(exc)[:500]

        # ---- Mark submission as failed ----
        submission.status = 'failed'
        submission.error_message = error_msg
        submission.save(update_fields=['status', 'error_message'])
        _send_status_update(submission, 'failed', {'error': error_msg})

        logger.exception(f"Grading failed for submission {submission_id}: {error_msg}")

        # Retry on transient errors (database, file system)
        raise self.retry(exc=exc)


def _send_status_update(submission, status: str, result: dict = None):
    """
    Send a real-time status update to the student's WebSocket channel.
    This allows the frontend to update without polling.
    """
    try:
        channel_layer = get_channel_layer()
        group_name = f'grading_user_{submission.student_id}'

        message = {
            'type': 'grading_update',
            'submission_id': submission.id,
            'assignment_title': submission.assignment.title,
            'status': status,
        }

        if result and status == 'completed':
            message.update({
                'final_grade': result.get('final_grade', 0),
                'letter_grade': result.get('letter_grade', ''),
                'plagiarism_flag': result.get('plagiarism_flag', False),
            })
        elif result and status == 'failed':
            message['error'] = result.get('error', 'Unknown error')

        async_to_sync(channel_layer.group_send)(group_name, message)
    except Exception as e:
        # Don't fail the grading task if WebSocket notification fails
        logger.warning(f"Failed to send WebSocket update: {e}")
