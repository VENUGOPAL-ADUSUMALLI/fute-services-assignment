from django.urls import path

from . import views

urlpatterns = [
    path("projects/<int:project_id>/comparisons/", views.ProjectComparisonsView.as_view(), name="project-comparisons"),
    path("comparisons/<int:pk>/", views.ComparisonDetailView.as_view(), name="comparison-detail"),
    path("comparisons/<int:pk>/retry/", views.ComparisonRetryView.as_view(), name="comparison-retry"),
    path("changes/", views.ChangeListView.as_view(), name="change-list"),
    path("changes/approved/", views.ApprovedChangeFeedView.as_view(), name="change-approved"),
    path("changes/<int:pk>/", views.ChangeDetailView.as_view(), name="change-detail"),
    path("changes/<int:pk>/history/", views.ChangeHistoryView.as_view(), name="change-history"),
    path("changes/<int:pk>/approve/", views.ChangeApproveView.as_view(), name="change-approve"),
    path("changes/<int:pk>/reject/", views.ChangeRejectView.as_view(), name="change-reject"),
]
