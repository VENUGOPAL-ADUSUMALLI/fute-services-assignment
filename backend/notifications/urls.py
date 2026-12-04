from django.urls import path

from .views import AlertListView, AlertMarkReadView

urlpatterns = [
    path("alerts/", AlertListView.as_view(), name="alert-list"),
    path("alerts/<int:pk>/read/", AlertMarkReadView.as_view(), name="alert-read"),
]
