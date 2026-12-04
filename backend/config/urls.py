from django.contrib import admin
from django.urls import include, path, re_path

from config.spa import spa_index

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("config.api_urls")),
    # Everything else is the React single-page app (production build served by WhiteNoise + this view).
    re_path(r"^(?!api/|admin/|static/|assets/).*$", spa_index, name="spa"),
]
