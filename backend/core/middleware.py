"""
Health check that always answers, whatever address it was called on.

Hosting health checkers (such as Render's) call the server directly: over
plain HTTP and often with an internal IP address as the host. Django would
reject that request (ALLOWED_HOSTS → 400, SECURE_SSL_REDIRECT → 301), the
check would fail and the new version would never go live. This middleware
sits first in MIDDLEWARE and answers /api/health/ before those checks run.
It only reveals whether the database is reachable.
"""
from django.db import connection
from django.http import JsonResponse

HEALTH_PATH = "/api/health"


def database_ok():
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        return True
    except Exception:  # noqa: BLE001 – report unhealthy instead of crashing
        return False


def health_payload():
    if database_ok():
        return {"status": "ok", "database": "ok"}, 200
    return {"status": "error", "database": "unavailable"}, 503


class HealthCheckMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method in ("GET", "HEAD") and request.path_info.rstrip("/") == HEALTH_PATH:
            body, status = health_payload()
            return JsonResponse(body, status=status)
        return self.get_response(request)
