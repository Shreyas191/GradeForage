"""
DRF serializers for assignments, submissions, and grade results.
Handles file validation, security checks, and nested response formatting.
"""
import os
from rest_framework import serializers
from django.conf import settings
from .models import Assignment, ReferenceFile, Submission, GradeResult


class ReferenceFileSerializer(serializers.ModelSerializer):
    """Serializer for reference files (instructor-only)."""
    class Meta:
        model = ReferenceFile
        fields = ('id', 'file', 'expected_output', 'test_cases', 'uploaded_at')


class AssignmentSerializer(serializers.ModelSerializer):
    """Read serializer for assignments — includes reference file info for instructors."""
    created_by_name = serializers.CharField(source='created_by.username', read_only=True)
    has_reference = serializers.SerializerMethodField()

    class Meta:
        model = Assignment
        fields = (
            'id', 'title', 'description', 'assignment_type',
            'created_by', 'created_by_name', 'due_date',
            'max_file_size_mb', 'has_reference', 'created_at',
        )
        read_only_fields = ('created_by', 'created_by_name', 'created_at')

    def get_has_reference(self, obj):
        return hasattr(obj, 'reference_file')


class AssignmentCreateSerializer(serializers.ModelSerializer):
    """
    Create serializer for assignments.
    Accepts an optional reference file upload along with the assignment.
    """
    reference_file = serializers.FileField(write_only=True, required=False)
    expected_output = serializers.CharField(write_only=True, required=False, default='')
    test_cases = serializers.JSONField(write_only=True, required=False, default=list)

    class Meta:
        model = Assignment
        fields = (
            'id', 'title', 'description', 'assignment_type',
            'due_date', 'max_file_size_mb',
            'reference_file', 'expected_output', 'test_cases',
        )

    def validate_reference_file(self, value):
        """Validate file extension and size for security."""
        allowed = settings.GRADING['ALLOWED_FILE_EXTENSIONS']
        ext = os.path.splitext(value.name)[1].lower()
        if ext not in allowed:
            raise serializers.ValidationError(
                f"File type '{ext}' not allowed. Accepted: {', '.join(allowed)}"
            )
        max_size = settings.GRADING['MAX_FILE_SIZE_MB'] * 1024 * 1024
        if value.size > max_size:
            raise serializers.ValidationError(
                f"File too large ({value.size // (1024*1024)}MB). "
                f"Maximum allowed: {settings.GRADING['MAX_FILE_SIZE_MB']}MB."
            )
        return value

    def create(self, validated_data):
        ref_file = validated_data.pop('reference_file', None)
        expected_output = validated_data.pop('expected_output', '')
        test_cases = validated_data.pop('test_cases', [])

        assignment = Assignment.objects.create(**validated_data)

        if ref_file:
            ReferenceFile.objects.create(
                assignment=assignment,
                file=ref_file,
                expected_output=expected_output,
                test_cases=test_cases,
            )

        return assignment


class GradeResultSerializer(serializers.ModelSerializer):
    """Serializer for grading results — detailed breakdown."""
    class Meta:
        model = GradeResult
        fields = (
            'similarity_score', 'plagiarism_flag', 'test_case_score',
            'structural_score', 'final_grade', 'letter_grade',
            'feedback', 'processing_time', 'graded_at',
        )


class SubmissionSerializer(serializers.ModelSerializer):
    """Read serializer with nested grade result."""
    grade_result = GradeResultSerializer(read_only=True)
    assignment_title = serializers.CharField(source='assignment.title', read_only=True)
    assignment_type = serializers.CharField(source='assignment.assignment_type', read_only=True)
    student_email = serializers.CharField(source='student.email', read_only=True)

    class Meta:
        model = Submission
        fields = (
            'id', 'student', 'student_email', 'assignment', 'assignment_title',
            'assignment_type', 'file', 'status', 'celery_task_id',
            'error_message', 'submitted_at', 'grade_result',
        )
        read_only_fields = (
            'student', 'status', 'celery_task_id',
            'error_message', 'submitted_at',
        )


class SubmissionCreateSerializer(serializers.ModelSerializer):
    """
    Create serializer for file upload.
    Validates file type and size before accepting the submission.
    """
    class Meta:
        model = Submission
        fields = ('id', 'assignment', 'file')

    def validate_file(self, value):
        """Security: validate file extension and enforce size limits."""
        allowed = settings.GRADING['ALLOWED_FILE_EXTENSIONS']
        ext = os.path.splitext(value.name)[1].lower()
        if ext not in allowed:
            raise serializers.ValidationError(
                f"File type '{ext}' not allowed. Accepted: {', '.join(allowed)}"
            )
        max_size = settings.GRADING['MAX_FILE_SIZE_MB'] * 1024 * 1024
        if value.size > max_size:
            raise serializers.ValidationError(
                f"File too large. Maximum: {settings.GRADING['MAX_FILE_SIZE_MB']}MB."
            )
        return value

    def validate_assignment(self, value):
        """Ensure the assignment has a reference file for grading."""
        if not hasattr(value, 'reference_file'):
            raise serializers.ValidationError(
                "This assignment does not have a reference file configured. "
                "Please contact your instructor."
            )
        return value
