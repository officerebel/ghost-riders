from django.urls import path

from safety import views

urlpatterns = [
    path("blocks/", views.BlockListView.as_view(), name="block-list"),
    path("blocks/<int:pk>/", views.BlockDetailView.as_view(), name="block-detail"),
    path("reports/", views.ReportCreateView.as_view(), name="report-create"),
]
