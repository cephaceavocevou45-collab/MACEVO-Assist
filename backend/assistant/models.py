from django.conf import settings
from django.db import models

class Business(models.Model):
    owner = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="business")
    name = models.CharField(max_length=160)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self): return self.name

class Product(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="products")
    name = models.CharField(max_length=140)
    description = models.CharField(max_length=280, blank=True)
    category = models.CharField(max_length=80, blank=True)
    price_fcfa = models.PositiveIntegerField()
    available = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["category", "name"]
    def __str__(self): return self.name

class KnowledgeEntry(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="knowledge")
    CATEGORY_CHOICES = [("hours", "Horaires"), ("delivery", "Livraison"), ("policy", "Politique"), ("general", "Informations générales")]
    title = models.CharField(max_length=140)
    category = models.CharField(max_length=24, choices=CATEGORY_CHOICES, default="general")
    content = models.TextField()
    keywords = models.CharField(max_length=280, blank=True, help_text="Mots-clés séparés par des virgules")
    active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        ordering = ["category", "title"]
    def __str__(self): return self.title

class WhatsAppConnection(models.Model):
    business = models.OneToOneField(Business, on_delete=models.CASCADE, related_name="whatsapp")
    phone_number_id = models.CharField(max_length=80)
    waba_id = models.CharField(max_length=80, blank=True)
    access_token_encrypted = models.TextField()
    verify_token_hash = models.CharField(max_length=256)
    active = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

class MessageEvent(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="message_events")
    provider_message_id = models.CharField(max_length=160, unique=True)
    customer_phone = models.CharField(max_length=32)
    inbound_text = models.TextField()
    reply_text = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    answered_at = models.DateTimeField(null=True, blank=True)
