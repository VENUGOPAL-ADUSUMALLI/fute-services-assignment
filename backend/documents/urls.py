from django.urls import path

from .views import ProjectDocumentsView

urlpatterns = [
    path("projects/<int:project_id>/documents/", ProjectDocumentsView.as_view(), name="project-documents"),
]
