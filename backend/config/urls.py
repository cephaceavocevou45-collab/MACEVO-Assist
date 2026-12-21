from django.contrib import admin
from django.urls import path
from assistant import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", views.health), path("api/auth/csrf/", views.csrf),
    path("api/auth/register/", views.register), path("api/auth/login/", views.sign_in),
    path("api/auth/logout/", views.sign_out), path("api/me/", views.me),
    path("api/catalog/", views.catalog), path("api/products/", views.products), path("api/products/<int:product_id>/", views.products),
    path("api/knowledge/", views.knowledge), path("api/knowledge/<int:entry_id>/", views.knowledge),
    path("api/chat/", views.chat), path("api/whatsapp/", views.whatsapp_settings),
    path("api/webhooks/whatsapp/", views.whatsapp_webhook),
]
