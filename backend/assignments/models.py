"""
Database models for the grading system.

Models:
  - Assignment: Represents a grading assignment created by an instructor.
  - ReferenceFile: The ground-truth file that student submissions are compared against.
  - Submission: A student's uploaded file linked to an assignment.
  - GradeResult: Detailed grading results computed by the Celery worker.

The Submission model uses a status field to track the async grading pipeline:
  pending → processing → completed (or failed)
"""
import os
from django.db import models
from django.conf import settings
from django.core.validators import FileExtensionValidator


def reference_upload_path(instance, filename):
    """Store reference files in a protected directory not served to students."""
    return f'references/assignment_{instance.assignment.id}/{filename}'


def submission_upload_path(instance, filename):
    """Store student submissions organized by assignment and student."""
    return f'submissions/assignment_{instance.assignment.id}/student_{instance.student.id}/{filename}'


class Assignment(models.Model):
    """
    An assignment created by an instructor. Students submit files against it.
    The assignment_type determines which grading strategy is used.
    """
    TYPE_CHOICES = (
        ('text', 'Text-based (TXT/PDF)'),
        ('code', 'Code-based (Python/Java)'),
    )

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    assignment_type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_assignments'
    )
    due_date = models.DateTimeField(null=True, blank=True)
    max_file_size_mb = models.IntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'assignments'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['assignment_type']),
        ]

    def __str__(self):
        return f"{self.title} ({self.get_assignment_type_display()})"


class ReferenceFile(models.Model):
    """
    The ground-truth file for an assignment. Student submissions are
    compared against this file to compute similarity and correctness.

    For text assignments: contains the ideal/expected text content.
    For code assignments: contains the reference solution plus test cases.

    Security: Reference files are stored in a protected path and are
    never directly accessible to students via the API.
    """
    assignment = models.OneToOneField(
        Assignment,
        on_delete=models.CASCADE,
        related_name='reference_file'
    )
    file = models.FileField(
        upload_to=reference_upload_path,
        validators=[FileExtensionValidator(
            allowed_extensions=['txt', 'pdf', 'py', 'java']
        )]
    )
    # For code assignments: expected stdout output for test cases
    expected_output = models.TextField(
        blank=True,
        help_text='Expected output for code execution test cases'
    )
    # For code assignments: JSON array of test case inputs
    test_cases = models.JSONField(
        default=list,
        blank=True,
        help_text='JSON array of test case input strings, e.g. ["input1", "input2"]'
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'reference_files'

    def __str__(self):
        return f"Reference for: {self.assignment.title}"


class Submission(models.Model):
    """
    A student's file submission for a specific assignment.

    The status field tracks the async grading pipeline:
      - pending: File uploaded, grading task queued in Celery
      - processing: Celery worker picked up the task, grading in progress
      - completed: Grading finished successfully, results available
      - failed: Grading encountered an error (timeout, crash, etc.)

    The celery_task_id stores the Celery task identifier so the frontend
    can poll for status or receive WebSocket updates.
    """
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    )

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submissions'
    )
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='submissions'
    )
    file = models.FileField(
        upload_to=submission_upload_path,
        validators=[FileExtensionValidator(
            allowed_extensions=['txt', 'pdf', 'py', 'java']
        )]
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    celery_task_id = models.CharField(max_length=255, blank=True, null=True)
    error_message = models.TextField(blank=True, null=True)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'submissions'
        ordering = ['-submitted_at']
        indexes = [
            models.Index(fields=['student', '-submitted_at']),
            models.Index(fields=['assignment', 'status']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f"{self.student.email} → {self.assignment.title} [{self.status}]"


class GradeResult(models.Model):
    """
    Detailed grading results for a submission, populated by the Celery worker.

    Contains all computed metrics:
      - similarity_score: Overall similarity percentage (text) or final score (code)
      - plagiarism_flag: True if similarity exceeds the plagiarism threshold
      - test_case_score: Percentage of test cases passed (code only)
      - structural_score: AST structural similarity percentage (code only)
      - final_grade: Numeric score (0-100)
      - letter_grade: A/B/C/D based on the grading scale
      - feedback: JSON object with detailed breakdown and analysis
      - processing_time: How long grading took in seconds
    """
    submission = models.OneToOneField(
        Submission,
        on_delete=models.CASCADE,
        related_name='grade_result'
    )
    similarity_score = models.FloatField(default=0.0)
    plagiarism_flag = models.BooleanField(default=False)
    test_case_score = models.FloatField(default=0.0, help_text='Percentage of test cases passed')
    structural_score = models.FloatField(default=0.0, help_text='AST structural similarity')
    final_grade = models.FloatField(default=0.0, help_text='Final numeric grade (0-100)')
    letter_grade = models.CharField(max_length=2, blank=True)
    feedback = models.JSONField(
        default=dict,
        help_text='Detailed grading breakdown as JSON'
    )
    processing_time = models.FloatField(
        default=0.0,
        help_text='Grading duration in seconds'
    )
    graded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'grade_results'

    def __str__(self):
        return f"Grade: {self.letter_grade} ({self.final_grade}%) for {self.submission}"
