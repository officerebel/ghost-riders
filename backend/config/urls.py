from django.conf import settings
from django.contrib import admin
from django.urls import include, path

from config.views import health

urlpatterns = [
    path(settings.ADMIN_PATH, admin.site.urls),
    path("api/health/", health, name="health"),
    path("api/", include("accounts.urls")),
    path("api/", include("venues.urls")),
    path("api/", include("riders.urls")),
    path("api/", include("sessions_app.urls")),
    path("api/", include("notifications.urls")),
    path("api/", include("safety.urls")),
    path("api/", include("challenges.urls")),
]
