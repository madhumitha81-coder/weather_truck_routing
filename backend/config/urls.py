
import logging

from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import transaction
from django.http import JsonResponse
from django.urls import path, include

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

from routing.views import HomeView

logger = logging.getLogger(__name__)


class GoogleIdTokenLoginView(APIView):
    """
    Handle Google ID token login from @react-oauth/google.
    """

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
            )
            from rest_framework_simplejwt.tokens import RefreshToken
            from routing.serializers import UserSerializer

            # -----------------------------------------
            # 1. GET GOOGLE SOCIAL APPLICATION
            # -----------------------------------------

            app = SocialApp.objects.get(
                provider="google",
                sites__id=settings.SITE_ID,
            )

            if not app.client_id:
                return JsonResponse(
                    {"error": "Google Client ID is missing"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR,
                )

            # -----------------------------------------
            # 2. VERIFY GOOGLE ID TOKEN
            # -----------------------------------------

            token_data = jwtkit.verify_and_decode(
                credential=id_token,
                keys_url="https://www.googleapis.com/oauth2/v1/certs",
                issuer="https://accounts.google.com",
                audience=app.client_id,
                lookup_kid=jwtkit.lookup_kid_pem_x509_certificate,
            )

            # -----------------------------------------
            # 3. VALIDATE GOOGLE EMAIL
            # -----------------------------------------

            email = token_data.get("email")
            google_uid = token_data.get("sub")

            if not email or not google_uid:
                return JsonResponse(
                    {"error": "Google email or user ID is missing"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            if token_data.get("email_verified") not in (True, "true"):
                return JsonResponse(
                    {"error": "Google email is not verified"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            email = email.strip().lower()

            # -----------------------------------------
            # 4. CREATE OR GET USER
            # -----------------------------------------

            User = get_user_model()

            with transaction.atomic():

                user = User.objects.filter(
                    email__iexact=email
                ).first()

                if user is None:

                    username = email

                    user = User(
                        username=username,
                        email=email,
                        first_name=token_data.get("given_name", ""),
                        last_name=token_data.get("family_name", ""),
                    )

                    user.set_unusable_password()
                    user.save()

                # -------------------------------------
                # 5. CHECK GOOGLE ACCOUNT OWNERSHIP
                # -------------------------------------

                google_account = SocialAccount.objects.filter(
                    provider="google",
                    uid=google_uid,
                ).first()

                if google_account and google_account.user_id != user.id:
                    return JsonResponse(
                        {
                            "error": "Google account is linked to another user"
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                # -------------------------------------
                # 6. CREATE OR GET SOCIAL ACCOUNT
                # -------------------------------------

                social_account, created = (
                    SocialAccount.objects.get_or_create(
                        provider="google",
                        uid=google_uid,
                        defaults={
                            "user": user,
                            "extra_data": token_data,
                        },
                    )
                )

                if not created and social_account.user_id != user.id:
                    return JsonResponse(
                        {
                            "error": "Google account ownership mismatch"
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                # -------------------------------------
                # 7. GENERATE JWT TOKENS
                # -------------------------------------

                refresh = RefreshToken.for_user(user)

                user_serializer = UserSerializer(user)

                return JsonResponse({
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                    "user": user_serializer.data,
                })

        except SocialApp.DoesNotExist:
            logger.exception(
                "Google Social Application not found for SITE_ID=%s",
                settings.SITE_ID,
            )

            return JsonResponse(
                {
                    "error": (
                        "Google app not configured. "
                        "Check Django Social Applications and Sites."
                    )
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        except Exception:
            logger.exception("Google login failed")

            return JsonResponse(
                {
                    "error": "Google login failed. Check backend deployment logs."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )


urlpatterns = [
    path("", HomeView.as_view()),

    path("admin/", admin.site.urls),

    # Routing APIs
    path("api/", include("routing.urls")),

    # Authentication APIs
    path("api/auth/", include("dj_rest_auth.urls")),

    path(
        "api/auth/registration/",
        include("dj_rest_auth.registration.urls"),
    ),

    # Google ID token login
    path(
        "api/auth/social/google/",
        GoogleIdTokenLoginView.as_view(),
        name="google_id_token_login",
    ),

    # Allauth URLs
    path(
        "api/auth/social/",
        include("allauth.socialaccount.urls"),
    ),

    path("accounts/", include("allauth.urls")),
]
