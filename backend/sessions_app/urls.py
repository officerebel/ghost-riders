from django.urls import path
from rest_framework.routers import SimpleRouter

from sessions_app import views

router = SimpleRouter(trailing_slash=True)
router.register("checkins", views.CheckInViewSet, basename="checkin")
router.register("ride-requests", views.RideRequestViewSet, basename="ride-request")

urlpatterns = [
    path("venues/<slug:slug>/timeline/", views.VenueTimelineView.as_view(), name="venue-timeline"),
    *router.urls,
]
