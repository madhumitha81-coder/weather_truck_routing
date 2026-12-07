
from pathlib import Path
import os
from dotenv import load_dotenv
import dj_database_url


# =====================================================
# 1. BASE DIRECTORY AND ENVIRONMENT
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent

# Load backend/.env for local development.
# Vercel environment variables will not be overwritten.
load_dotenv(BASE_DIR / ".env", override=False)

# Environment: local or production
DJANGO_ENV = os.getenv("DJANGO_ENV", "local").lower()

IS_PRODUCTION = DJANGO_ENV == "production"


# =====================================================
# 2. SECURITY SETTINGS
# =====================================================

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")

if not SECRET_KEY:
    raise ValueError("DJANGO_SECRET_KEY is missing")

DEBUG = (
    os.getenv("DEBUG", "True").lower() == "true"
    and not IS_PRODUCTION
)

ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
    ".vercel.app",
]

if IS_PRODUCTION:
    CSRF_TRUSTED_ORIGINS = [
        "https://*.vercel.app",
    ]
else:
    CSRF_TRUSTED_ORIGINS = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]


# =====================================================
# 3. OPENROUTESERVICE / HEIGIT API
# =====================================================

ORS_API_KEY = os.getenv("ORS_API_KEY")

ORS_PROFILE = os.getenv(
    "ORS_PROFILE",
    "driving-hgv"
)

if not ORS_API_KEY:
    raise ValueError("ORS_API_KEY is missing")


# =====================================================
# 4. INSTALLED APPLICATIONS
# =====================================================

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sites",

    "rest_framework",
    "rest_framework.authtoken",
    "rest_framework_simplejwt",

    "corsheaders",

    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",

    "dj_rest_auth",
    "dj_rest_auth.registration",

    "routing",
]


# =====================================================
# 5. MIDDLEWARE
# =====================================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",

    "corsheaders.middleware.CorsMiddleware",

    "django.contrib.sessions.middleware.SessionMiddleware",

    "django.middleware.common.CommonMiddleware",

    "django.middleware.csrf.CsrfViewMiddleware",

    "django.contrib.auth.middleware.AuthenticationMiddleware",

    "django.contrib.messages.middleware.MessageMiddleware",

    "allauth.account.middleware.AccountMiddleware",

    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# =====================================================
# 6. URL CONFIGURATION
# =====================================================

ROOT_URLCONF = "config.urls"

WSGI_APPLICATION = "config.wsgi.application"


# =====================================================
# 7. TEMPLATES
# =====================================================

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",

        "DIRS": [],

        "APP_DIRS": True,

        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# =====================================================
# 8. DJANGO SITES
# =====================================================

# Local database uses Site ID 1.
# Production database uses Site ID 2.
SITE_ID = 2 if IS_PRODUCTION else 1


# =====================================================
# 9. GOOGLE AUTHENTICATION / ALLAUTH
# =====================================================

ACCOUNT_LOGIN_METHODS = {"email"}

ACCOUNT_SIGNUP_FIELDS = [
    "email*",
    "password1*",
    "password2*",
]

ACCOUNT_UNIQUE_EMAIL = True

SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "SCOPE": [
            "profile",
            "email",
        ],

        "AUTH_PARAMS": {
            "access_type": "online",
        },

        "OAUTH_PKCE_ENABLED": True,
    }
}

SOCIALACCOUNT_LOGIN_ON_GET = True

SOCIALACCOUNT_AUTO_SIGNUP = True

SOCIALACCOUNT_STORE_TOKENS = True

GOOGLE_OAUTH_CLIENT_ID = os.getenv(
    "GOOGLE_OAUTH_CLIENT_ID"
)

GOOGLE_OAUTH_CLIENT_SECRET = os.getenv(
    "GOOGLE_OAUTH_CLIENT_SECRET"
)


# =====================================================
# 10. DATABASE CONFIGURATION
# =====================================================

if IS_PRODUCTION:

    # SITE 2: PRODUCTION
    # Neon PostgreSQL database

    DATABASE_URL = os.getenv("DATABASE_URL")

    if not DATABASE_URL:
        raise ValueError(
            "DATABASE_URL is missing in production"
        )

    DATABASES = {
        "default": dj_database_url.parse(
            DATABASE_URL,
            conn_max_age=0,
            ssl_require=True,
        )
    }

    print("DATABASE: PRODUCTION - NEON POSTGRESQL")

else:

    # SITE 1: LOCAL DEVELOPMENT
    # SQLite database

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",

            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

    print("DATABASE: LOCAL - SQLITE")


# =====================================================
# 11. PASSWORD VALIDATION
# =====================================================

AUTH_PASSWORD_VALIDATORS = []


# =====================================================
# 12. LANGUAGE AND TIMEZONE
# =====================================================

LANGUAGE_CODE = "en-us"

TIME_ZONE = "Asia/Kolkata"

USE_I18N = True

USE_TZ = True


# =====================================================
# 13. STATIC FILES
# =====================================================

STATIC_URL = "/static/"

STATIC_ROOT = BASE_DIR / "staticfiles"


# =====================================================
# 14. DEFAULT PRIMARY KEY
# =====================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# =====================================================
# 15. CORS CONFIGURATION
# =====================================================

CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",

    "https://weather-truck-routing-n9oe.vercel.app",
]

CORS_ALLOW_CREDENTIALS = True


# =====================================================
# 16. DJANGO REST FRAMEWORK
# =====================================================

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],

    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}


# =====================================================
# 17. DJ-REST-AUTH CONFIGURATION
# =====================================================

REST_AUTH = {
    "USE_JWT": True,

    "JWT_AUTH_COOKIE": "access_token",

    "JWT_AUTH_REFRESH_COOKIE": "refresh_token",

    "JWT_AUTH_HTTPONLY": False,

    "JWT_AUTH_SECURE": IS_PRODUCTION,

    "JWT_AUTH_SAMESITE": "Lax",

    "SESSION_LOGIN": False,

    "TOKEN_MODEL": None,
}


# =====================================================
# 18. PRODUCTION SECURITY
# =====================================================

if IS_PRODUCTION:

    SECURE_PROXY_SSL_HEADER = (
        "HTTP_X_FORWARDED_PROTO",
        "https",
    )

    SESSION_COOKIE_SECURE = True

    CSRF_COOKIE_SECURE = True
