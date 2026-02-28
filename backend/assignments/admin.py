from django.contrib import admin
from .models import Assignment, ReferenceFile, Submission, GradeResult


class ReferenceFileInline(admin.StackedInline):
    model = ReferenceFile
    extra = 0


@admin.register(Assignment)
class AssignmentAdmin(admin.ModelAdmin):
    list_display = ('title', 'assignment_type', 'created_by', 'due_date', 'created_at')
    list_filter = ('assignment_type',)
    search_fields = ('title',)
    inlines = [ReferenceFileInline]


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ('student', 'assignment', 'status', 'submitted_at')
    list_filter = ('status', 'assignment')
    search_fields = ('student__email',)


@admin.register(GradeResult)
class GradeResultAdmin(admin.ModelAdmin):
    list_display = ('submission', 'final_grade', 'letter_grade', 'plagiarism_flag', 'processing_time')
    list_filter = ('letter_grade', 'plagiarism_flag')
