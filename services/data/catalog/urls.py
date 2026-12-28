from django.urls import path

from . import views

urlpatterns = [
    path("health", views.health),
    path("api/catalog/", views.catalog),
    path("api/catalog/reload/", views.reload_catalog),
]
