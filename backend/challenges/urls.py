from django.urls import path

from challenges import views

urlpatterns = [
    path("challenges/current/", views.CurrentChallengeView.as_view(), name="challenge-current"),
    path("challenges/current/join/", views.JoinChallengeView.as_view(), name="challenge-join"),
    path(
        "challenges/current/landings/",
        views.ChallengeLandingsView.as_view(),
        name="challenge-landings",
    ),
    path("challenges/badges/", views.MyBadgesView.as_view(), name="challenge-badges"),
    path("landings/", views.LandingListView.as_view(), name="landing-list"),
    path("landings/<int:pk>/confirm/", views.ConfirmLandingView.as_view(), name="landing-confirm"),
]
