from django.contrib import admin
from django.urls import path, include
from django.http import JsonResponse
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny

from routing.views import HomeView


class GoogleIdTokenLoginView(APIView):
    """Handle Google ID token login from @react-oauth/google (One Tap)."""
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
            from allauth.socialaccount.providers.google.views import GoogleOAuth2Adapter
            from allauth.socialaccount.providers.google.provider import GoogleProvider
            from allauth.socialaccount.internal import jwtkit
            from allauth.socialaccount.models import SocialApp, SocialAccount, SocialToken
            from allauth.socialaccount.helpers import complete_social_login
            from django.contrib.auth import get_user_model
            from rest_framework_simplejwt.tokens import RefreshToken
            from routing.serializers import UserSerializer

            adapter = GoogleOAuth2Adapter(request)
            app = SocialApp.objects.get(provider="google", sites__id=1)

            # DEBUG: Log the token info
            import logging
            logger = logging.getLogger(__name__)
            logger.info(f"Received ID token: {id_token[:50]}...")
            logger.info(f"Client ID: {app.client_id}")

            # Verify the ID token with Google
            token_data = jwtkit.verify_and_decode(
                credential=id_token,
                keys_url="https://www.googleapis.com/oauth2/v1/certs",
                issuer="https://accounts.google.com",
                audience=app.client_id,
                lookup_kid=jwtkit.lookup_kid_pem_x509_certificate,
            )

            logger.info(f"Token data: {token_data}")

            # Get or create user from token data
            User = get_user_model()
            email = token_data.get("email")
            if not email:
                return JsonResponse(
                    {"error": "Email not found in token"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            user, created = User.objects.get_or_create(
                email=email,
                defaults={
                    "username": email,
                    "first_name": token_data.get("given_name", ""),
                    "last_name": token_data.get("family_name", ""),
                }
            )

            if created:
                user.set_unusable_password()
                user.save()

            # Create or get social account
            social_account, _ = SocialAccount.objects.get_or_create(
                user=user,
                provider="google",
                uid=token_data.get("sub"),
                defaults={
                    "extra_data": token_data,
                }
            )

            # Create social token
            SocialToken.objects.update_or_create(
                account=social_account,
                app=app,
                defaults={
                    "token": id_token,
                    "token_secret": "",
                }
            )

            # Generate JWT tokens
            refresh = RefreshToken.for_user(user)
            access_token = str(refresh.access_token)
            refresh_token = str(refresh)

            user_serializer = UserSerializer(user)

            return JsonResponse({
                "access": access_token,
                "refresh": refresh_token,
                "user": user_serializer.data,
            })

        except SocialApp.DoesNotExist:
            return JsonResponse(
                {"error": "Google app not configured"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
        except Exception as e:
            import traceback
            traceback.print_exc()
            return JsonResponse(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )


urlpatterns = [
    path("", HomeView.as_view()),
    path("admin/", admin.site.urls),
    path("api/", include("routing.urls")),
    path("api/auth/", include("dj_rest_auth.urls")),
    path("api/auth/registration/", include("dj_rest_auth.registration.urls")),
    path("api/auth/social/google/", GoogleIdTokenLoginView.as_view(), name="google_id_token_login"),
    path("api/auth/social/", include("allauth.socialaccount.urls")),
    path("accounts/", include("allauth.urls")),
]