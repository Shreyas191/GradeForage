"""
Local development settings — uses SQLite and local Redis.
Overrides the main settings for running without Docker.
"""
from .settings import *  # noqa: F401, F403

# Use SQLite for local development (no PostgreSQL needed)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Local Redis (running on default port)
REDIS_URL = 'redis://127.0.0.1:6379/0'

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': REDIS_URL,
    }
}

CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            'hosts': [REDIS_URL],
        },
    },
}

CELERY_BROKER_URL = 'redis://127.0.0.1:6379/1'
CELERY_RESULT_BACKEND = 'redis://127.0.0.1:6379/2'

# Relax CORS for local development
CORS_ALLOW_ALL_ORIGINS = True

ALLOWED_HOSTS = ['*']
DEBUG = True
