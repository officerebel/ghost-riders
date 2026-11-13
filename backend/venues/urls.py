from django.urls import path

from venues import views

urlpatterns = [
    path("venues/", views.VenueListView.as_view(), name="venue-list"),
]
