"""URL routing for assignment and submission endpoints."""
from django.urls import path
from .views import (
    AssignmentListCreateView,
    AssignmentDetailView,
    SubmissionUploadView,
    SubmissionListView,
    SubmissionDetailView,
    SubmissionStatusView,
)

urlpatterns = [
    path('assignments/', AssignmentListCreateView.as_view(), name='assignment-list-create'),
    path('assignments/<int:pk>/', AssignmentDetailView.as_view(), name='assignment-detail'),
    path('submissions/', SubmissionUploadView.as_view(), name='submission-upload'),
    path('submissions/list/', SubmissionListView.as_view(), name='submission-list'),
    path('submissions/<int:pk>/', SubmissionDetailView.as_view(), name='submission-detail'),
    path('submissions/<int:pk>/status/', SubmissionStatusView.as_view(), name='submission-status'),
]
