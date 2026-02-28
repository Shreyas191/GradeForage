#!/bin/bash
# Backend startup script
# Runs migrations, creates superuser, and starts the ASGI server

set -e

echo "⏳ Waiting for PostgreSQL..."
while ! nc -z db 5432; do
  sleep 1
done
echo "✅ PostgreSQL is ready"

echo "⏳ Waiting for Redis..."
while ! nc -z redis 6379; do
  sleep 1
done
echo "✅ Redis is ready"

echo "🔄 Running migrations..."
python manage.py migrate --noinput

echo "📦 Collecting static files..."
python manage.py collectstatic --noinput

echo "👤 Creating superuser (if not exists)..."
python manage.py shell -c "
from django.contrib.auth import get_user_model
User = get_user_model()
if not User.objects.filter(email='admin@autograder.com').exists():
    User.objects.create_superuser(
        username='admin',
        email='admin@autograder.com',
        password='admin123',
        role='instructor'
    )
    print('Superuser created: admin@autograder.com / admin123')
else:
    print('Superuser already exists')
"

echo "🚀 Starting Daphne ASGI server..."
daphne -b 0.0.0.0 -p 8000 autograder.asgi:application
