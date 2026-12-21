from django.contrib import admin
from .models import Business, KnowledgeEntry, Product, WhatsAppConnection

admin.site.register(Business)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "business", "category", "price_fcfa", "available", "updated_at")
    list_filter = ("category", "available")
    search_fields = ("name", "description")

@admin.register(KnowledgeEntry)
class KnowledgeEntryAdmin(admin.ModelAdmin):
    list_display = ("title", "business", "category", "active", "updated_at")
    list_filter = ("category", "active")
    search_fields = ("title", "content", "keywords")

admin.site.register(WhatsAppConnection)
