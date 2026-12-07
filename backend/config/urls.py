
from django.conf import settings
from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

from routing.views import HomeView


class GoogleIdTokenLoginView(APIView):
    """Handle Google ID token login from @react-oauth/google."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        id_token = request.data.get("id_token")

        if not id_token:
            return JsonResponse(
                {"error": "id_token is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            from allauth.socialaccount.internal import jwtkit
            from allauth.socialaccount.models import (
                SocialApp,
                SocialAccount,
                SocialToken,
            )
            from django.contrib.auth import get_user_model
            from rest_framework_simplejwt.tokens import RefreshToken
            from routing.serializers import UserSerializer

            # Find Google application using configured Django Site ID
            app = SocialApp.objects.get(
                provider="google",
                sites__id=settings.SITE_ID,
            )

            # Verify Google ID token
            token_data = jwtkit.verify_and_decode(
                credential=id_token,
                keys_url="https://www.googleapis.com/oauth2/v1/certs",
                issuer="https://accounts.google.com",
                audience=app.client_id,
                lookup_kid=jwtkit.lookup_kid_pem_x509_certificate,
            )

            # Verify email is present and Google has verified it
            email = token_data.get("email")

            if not email or not token_data.get("email_verified"):
                return JsonResponse(
                    {"error": "Google email is missing or not verified"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            User = get_user_model()

            # Get or create user
            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "username": email,
                    "first_name": token_data.get("given_name", ""),
                    "last_name": token_data.get("family_name", ""),
                },
            )

            if created:
                user.set_unusable_password()
                user.save()

            # Check existing Google account ownership
            google_account = SocialAccount.objects.filter(
                provider="google",
                uid=token_data.get("sub"),
            ).first()

            if google_account and google_account.user_id != user.id:
                return JsonResponse(
                    {"error": "Google account is linked to another user"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            # Create or retrieve Google social account
            social_account, _ = SocialAccount.objects.get_or_create(
                user=user,
                provider="google",
                uid=token_data.get("sub"),
                defaults={
                    "extra_data": token_data,
                },
            )

            # Save Google token
            SocialToken.objects.update_or_create(
                account=social_account,
                app=app,
                defaults={
                    "token": id_token,
                    "token_secret": "",
                },
            )

            # Generate JWT tokens
            refresh = RefreshToken.for_user(user)

            user_serializer = UserSerializer(user)

            return JsonResponse({
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": user_serializer.data,
            })

        except SocialApp.DoesNotExist:
            return JsonResponse(
                {"error": "Google app not configured. Check Django Social Applications and Sites."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        except Exception:
            import logging

            logger = logging.getLogger(__name__)
            logger.exception("Google login failed")

            return JsonResponse(
                {"error": "Google login failed. Check backend deployment logs."},
                status=status.HTTP_400_BAD_REQUEST,
            )


urlpatterns = [
    path("", HomeView.as_view()),
    path("admin/", admin.site.urls),

    path("api/", include("routing.urls")),

    path("api/auth/", include("dj_rest_auth.urls")),
    path(
        "api/auth/registration/",
        include("dj_rest_auth.registration.urls"),
    ),

    path(
        "api/auth/social/google/",
        GoogleIdTokenLoginView.as_view(),
        name="google_id_token_login",
    ),

    path("api/auth/social/", include("allauth.socialaccount.urls")),
    path("accounts/", include("allauth.urls")),
]
