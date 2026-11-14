from typing import Any

from django.contrib.auth import authenticate, login, logout
from django.http import HttpRequest, JsonResponse
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from accounts import privacy, services
from accounts.serializers import (
    DeleteAccountSerializer,
    LoginSerializer,
    MeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetSerializer,
    SignupSerializer,
    validate_new_password,
)

# DRF only enforces CSRF for logged-in users. These endpoints are used before login, so
# they enforce it explicitly to block login CSRF and forged sign-ups.
csrf_protected = method_decorator(csrf_protect, name="dispatch")

MODEL_BACKEND = "django.contrib.auth.backends.ModelBackend"
INVALID_LOGIN = "Email or password is incorrect."
RESET_SENT = "If an account exists for this email, we've sent a link to reset the password."
RESET_INVALID = "This reset link is invalid or has expired. Please request a new one."


def axes_username(request: HttpRequest, credentials: dict | None = None, *args: Any) -> str | None:
    """Tell django-axes which account a login attempt is for.

    Axes looks for a form field by default, but the API sends JSON with an ``email``
    field, so LoginView puts the normalised email on the request first.
    """
    username = getattr(request, "axes_username", None)
    if username:
        return username
    if credentials and credentials.get("username"):
        return str(credentials["username"]).strip().lower()
    return None


def lockout_response(request: HttpRequest, *args: Any, **kwargs: Any) -> JsonResponse:
    """Response django-axes returns while an account is locked (Requirement 1.5)."""
    return JsonResponse(
        {"detail": "Too many failed login attempts. Please try again in 15 minutes."},
        status=status.HTTP_429_TOO_MANY_REQUESTS,
    )


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    """Sets the CSRF cookie so the SPA can send the X-CSRFToken header."""

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        return Response(status=status.HTTP_204_NO_CONTENT)


@csrf_protected
class SignupView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "signup"

    def post(self, request: Request) -> Response:
        serializer = SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = services.create_rider(
            email=data["email"], password=data["password"], display_name=data["display_name"]
        )
        login(request._request, user, backend=MODEL_BACKEND)
        return Response(MeSerializer(user).data, status=status.HTTP_201_CREATED)


@csrf_protected
class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        # Pass the Django request: django-axes records failures and lockouts on it.
        request._request.axes_username = email
        user = authenticate(
            request._request,
            username=email,
            password=serializer.validated_data["password"],
        )
        if user is None:
            # While locked out, AxesMiddleware replaces this with lockout_response.
            return Response({"detail": INVALID_LOGIN}, status=status.HTTP_400_BAD_REQUEST)
        login(request._request, user)
        return Response(MeSerializer(user).data)


@csrf_protected
class LogoutView(APIView):
    permission_classes = [AllowAny]

    def post(self, request: Request) -> Response:
        logout(request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)


@csrf_protected
class PasswordResetView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request: Request) -> Response:
        serializer = PasswordResetSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.send_password_reset(serializer.validated_data["email"])
        # Same answer whether or not the account exists.
        return Response({"detail": RESET_SENT})


@csrf_protected
class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request: Request) -> Response:
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = services.user_from_reset_uid(data["uid"])
        if user is None:
            return Response({"detail": RESET_INVALID}, status=status.HTTP_400_BAD_REQUEST)
        validate_new_password(data["new_password"], user)
        if not services.reset_password(user, data["token"], data["new_password"]):
            return Response({"detail": RESET_INVALID}, status=status.HTTP_400_BAD_REQUEST)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        return Response(MeSerializer(request.user).data)

    def delete(self, request: Request) -> Response:
        """Delete the account (Requirement 8.3). The password is asked again."""
        serializer = DeleteAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["password"]):
            return Response(
                {"detail": "Password is incorrect.", "fields": {"password": ["Wrong password."]}},
                status=status.HTTP_400_BAD_REQUEST,
            )
        privacy.delete_account(request.user)
        logout(request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class ExportView(APIView):
    """Download everything stored about the rider as a JSON file (Requirement 8.2)."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "export"

    def get(self, request: Request) -> Response:
        response = Response(privacy.export_data(request.user))
        response["Content-Disposition"] = 'attachment; filename="ghost-riders-my-data.json"'
        response["Cache-Control"] = "no-store"
        return response
