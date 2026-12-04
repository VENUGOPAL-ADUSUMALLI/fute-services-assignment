"""Serve the built React app (frontend/dist) from Django in production so one Railway service hosts everything."""
from django.conf import settings
from django.http import HttpResponse
from django.views.decorators.cache import never_cache

INDEX_FILE = settings.FRONTEND_DIST / "index.html"


@never_cache
def spa_index(request, path=""):
    if not INDEX_FILE.exists():
        return HttpResponse(
            "Frontend build not found. Run `npm run build` in frontend/ or use the Vite dev server on port 5173.",
            status=404, content_type="text/plain",
        )
    return HttpResponse(INDEX_FILE.read_bytes(), content_type="text/html")
