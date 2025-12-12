
from pathlib import Path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.1/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-(w-h)z^z^3e(ia760k$(fz9sjam79o=9*2hfkf9xnpr-fc%!qm'

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

# settings.py

# View names (namespace:name) anonymous users may access
# settings.py
# settings.py
ANON_ALLOWED_VIEWS = [
    'found:search_found',
    'found:paynow_result',
    'found:paynow_return',
    'found:home',
    'found:found_detail',      # allow anonymous to open the detail page
    'found:claim_document',    # allow anonymous to begin the claim flow
    'found:claim_pay',         # allow posting to the pay endpoint (if needed)
]



# Where to send unauthenticated users
LOGIN_URL = '/login/'   # or 'login' if you use named URL reverse in your auth



# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'found'
]

# settings.py (excerpt)
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'found.middleware.RestrictAnonymousMiddleware',  # <- add here
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]


ROOT_URLCONF = 'lost.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'lost.wsgi.application'


# Database
# https://docs.djangoproject.com/en/5.1/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}


# Password validation
# https://docs.djangoproject.com/en/5.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.1/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.1/howto/static-files/

STATIC_URL = 'static/'

# Default primary key field type
# https://docs.djangoproject.com/en/5.1/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
STATIC_URL = '/static/'
STATICFILES_DIRS = [ BASE_DIR / 'static' ]  # dev static files
STATIC_ROOT = BASE_DIR / 'staticfiles'      # collectstatic target

# Media (for uploaded photos)
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Paynow settings
# Paynow settings
PAYNOW_INTEGRATOR_ID = '22657'
PAYNOW_API_KEY = "deca8711-89a7-4f23-8cee-0ffe5162e7f9"

# Public site base (used to build return/result URLs). Use ngrok URL for local testing.
SITE_URL = 'http://localhost:8000'  # change to https://yourdomain.com in production

# Default payment amounts (can be changed per claim if you want)
DEFAULT_FINDER_REWARD = 10.00
DEFAULT_SERVICE_FEE = 5.00

