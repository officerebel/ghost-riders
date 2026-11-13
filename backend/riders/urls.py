from django.urls import path
from rest_framework.routers import SimpleRouter

from riders import views

router = SimpleRouter(trailing_slash=True)
router.register("trick-goals", views.TrickGoalViewSet, basename="trick-goal")

urlpatterns = [
    path("profile/", views.OwnProfileView.as_view(), name="own-profile"),
    path("tricks/", views.TrickListView.as_view(), name="trick-list"),
    *router.urls,
]
