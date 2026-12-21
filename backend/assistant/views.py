import hashlib
import hmac
import json
from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.hashers import check_password, make_password
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_exempt, ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_POST, require_http_methods
from .ai import AIUnavailable, answer_business, classify_question
from .models import Business, KnowledgeEntry, MessageEvent, Product, WhatsAppConnection
from .whatsapp import encrypt_token, send_text

User=get_user_model()

@require_GET
def health(request):
    from django.conf import settings
    from importlib.util import find_spec
    return JsonResponse({"status":"ok","service":"MACEVO Assist API","ai_ready":settings.AI_READY,"ai_provider":settings.AI_PROVIDER,"ml_ready":find_spec("torch") is not None})

def body_json(request):
    try: return json.loads(request.body or b"{}")
    except (json.JSONDecodeError,UnicodeDecodeError): return None

def error(message,status=400): return JsonResponse({"error":message},status=status)

@ensure_csrf_cookie
@require_GET
def csrf(request): return JsonResponse({"csrfToken":get_token(request)})

@require_POST
def register(request):
    data=body_json(request)
    if not isinstance(data,dict): return error("Données de formulaire invalides.")
    name=str(data.get("business_name","")).strip(); email=str(data.get("email","")).strip().lower(); password=str(data.get("password",""))
    if not name or len(name)>160: return error("Le nom du commerce est obligatoire (160 caractères maximum).")
    try: validate_email(email)
    except ValidationError: return error("Saisis une adresse e-mail valide.")
    if len(password)<10: return error("Le mot de passe doit contenir au moins 10 caractères.")
    if User.objects.filter(username=email).exists(): return error("Cette adresse e-mail est déjà utilisée.",409)
    user=User.objects.create_user(username=email,email=email,password=password)
    business=Business.objects.create(owner=user,name=name)
    login(request,user)
    return JsonResponse({"user":{"email":user.email,"business_name":business.name},"ai_ready":settings.AI_READY},status=201)

@require_POST
def sign_in(request):
    data=body_json(request)
    if not isinstance(data,dict): return error("Données de connexion invalides.")
    email=str(data.get("email","")).strip().lower(); user=authenticate(request,username=email,password=str(data.get("password","")))
    if not user: return error("E-mail ou mot de passe incorrect.",401)
    login(request,user)
    business=Business.objects.filter(owner=user).first()
    return JsonResponse({"user":{"email":user.email,"business_name":business.name if business else "Mon commerce"},"ai_ready":settings.AI_READY})

@require_POST
def sign_out(request):
    logout(request); return JsonResponse({"ok":True})

@require_GET
def me(request):
    if not request.user.is_authenticated: return error("Connexion requise.",401)
    business=Business.objects.filter(owner=request.user).first()
    from django.conf import settings
    if not business: return error("Aucun espace de commerce n’est associé à ce compte.",404)
    whatsapp=WhatsAppConnection.objects.filter(business=business).first()
    return JsonResponse({"user":{"email":request.user.email,"business_name":business.name},"ai_ready":settings.AI_READY,"whatsapp":{"configured":bool(whatsapp),"active":bool(whatsapp and whatsapp.active),"phone_number_id":whatsapp.phone_number_id if whatsapp else ""},"business_id":business.id})

@require_GET
def catalog(request):
    business,response=require_business(request)
    if response:return response
    return JsonResponse({"products":list(Product.objects.filter(business=business).values("id","name","description","category","price_fcfa","available")),"knowledge":list(KnowledgeEntry.objects.filter(business=business).values("id","title","category","content","keywords","active"))})

def require_business(request):
    if not request.user.is_authenticated: return None,error("Connexion requise.",401)
    business=Business.objects.filter(owner=request.user).first()
    if not business: return None,error("Espace commerce introuvable.",404)
    return business,None

@require_http_methods(["GET","POST","DELETE"])
def products(request,product_id=None):
    business,response=require_business(request)
    if response:return response
    if request.method=="GET":
        return JsonResponse({"products":list(Product.objects.filter(business=business).values("id","name","description","category","price_fcfa","available"))})
    if request.method=="DELETE":
        Product.objects.filter(id=product_id,business=business).delete(); return JsonResponse({"ok":True})
    data=body_json(request)
    if not isinstance(data,dict):return error("Produit invalide.")
    name=str(data.get("name","")).strip()
    try: price=int(data.get("price_fcfa",0))
    except (ValueError,TypeError): return error("Le prix doit être un nombre entier en FCFA.")
    if not name or price<0:return error("Nom et prix valides obligatoires.")
    product=Product.objects.create(business=business,name=name,description=str(data.get("description",""))[:280],category=str(data.get("category",""))[:80],price_fcfa=price,available=bool(data.get("available",True)))
    return JsonResponse({"product":{"id":product.id,"name":product.name,"description":product.description,"category":product.category,"price_fcfa":product.price_fcfa,"available":product.available}},status=201)

@require_http_methods(["GET","POST","DELETE"])
def knowledge(request,entry_id=None):
    business,response=require_business(request)
    if response:return response
    if request.method=="GET":return JsonResponse({"knowledge":list(KnowledgeEntry.objects.filter(business=business).values("id","title","category","content","keywords","active"))})
    if request.method=="DELETE":KnowledgeEntry.objects.filter(id=entry_id,business=business).delete(); return JsonResponse({"ok":True})
    data=body_json(request)
    if not isinstance(data,dict):return error("Entrée de FAQ invalide.")
    title=str(data.get("title","")).strip(); content=str(data.get("content","")).strip(); category=str(data.get("category","general"))
    if not title or not content:return error("Titre et réponse sont obligatoires.")
    if category not in {choice[0] for choice in KnowledgeEntry.CATEGORY_CHOICES}:category="general"
    entry=KnowledgeEntry.objects.create(business=business,title=title,content=content,category=category,keywords=str(data.get("keywords",""))[:280])
    return JsonResponse({"entry":{"id":entry.id,"title":entry.title,"category":entry.category,"content":entry.content,"keywords":entry.keywords,"active":entry.active}},status=201)

@require_POST
def chat(request):
    business,response=require_business(request)
    if response:return response
    data=body_json(request)
    if not isinstance(data,dict):return error("Question invalide.")
    message=str(data.get("message","")).strip()
    if not message or len(message)>1500:return error("La question doit contenir entre 1 et 1 500 caractères.")
    intent=classify_question(message)
    try: answer=answer_business(business,message,intent)
    except AIUnavailable as exc:return error(str(exc),503)
    return JsonResponse({"answer":answer,"source":"Catalogue et informations de votre commerce","intent":intent,"handoff":False})

@require_http_methods(["GET","POST"])
def whatsapp_settings(request):
    business,response=require_business(request)
    if response:return response
    existing=WhatsAppConnection.objects.filter(business=business).first()
    if request.method=="GET":return JsonResponse({"configured":bool(existing),"active":bool(existing and existing.active),"phone_number_id":existing.phone_number_id if existing else "","waba_id":existing.waba_id if existing else "","webhook_url":request.build_absolute_uri("/api/webhooks/whatsapp/")})
    data=body_json(request)
    if not isinstance(data,dict):return error("Configuration WhatsApp invalide.")
    phone_id=str(data.get("phone_number_id","")).strip(); token=str(data.get("access_token","")).strip(); verify_token=str(data.get("verify_token","")).strip(); waba_id=str(data.get("waba_id","")).strip()
    if not phone_id or not token or len(verify_token)<16:return error("Phone Number ID, jeton d’accès et jeton de vérification (16 caractères minimum) sont requis.")
    try: encrypted=encrypt_token(token)
    except ValueError as exc:return error(str(exc),503)
    WhatsAppConnection.objects.update_or_create(business=business,defaults={"phone_number_id":phone_id,"waba_id":waba_id,"access_token_encrypted":encrypted,"verify_token_hash":make_password(verify_token),"active":False})
    return JsonResponse({"ok":True,"active":False,"webhook_url":request.build_absolute_uri("/api/webhooks/whatsapp/"),"message":"Identifiants enregistrés chiffrés. Termine la vérification du webhook dans Meta."})

@csrf_exempt
@require_http_methods(["GET","POST"])
def whatsapp_webhook(request):
    if request.method=="GET":
        mode=request.GET.get("hub.mode",""); supplied=request.GET.get("hub.verify_token",""); challenge=request.GET.get("hub.challenge","")
        if mode!="subscribe" or not supplied:return HttpResponse(status=403)
        connection=next((c for c in WhatsAppConnection.objects.select_related("business") if check_password(supplied,c.verify_token_hash)),None)
        if not connection:return HttpResponse(status=403)
        connection.active=True; connection.save(update_fields=["active","updated_at"])
        return HttpResponse(challenge,content_type="text/plain")
    from django.conf import settings
    if not settings.WHATSAPP_APP_SECRET:return HttpResponse(status=503)
    signature=request.headers.get("X-Hub-Signature-256","").removeprefix("sha256=")
    expected=hmac.new(settings.WHATSAPP_APP_SECRET.encode(),request.body,hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature,expected):return HttpResponse(status=403)
    try: payload=json.loads(request.body)
    except (json.JSONDecodeError,UnicodeDecodeError):return HttpResponse(status=400)
    for entry in payload.get("entry",[]):
        for change in entry.get("changes",[]):
            value=change.get("value",{}); phone_id=value.get("metadata",{}).get("phone_number_id")
            connection=WhatsAppConnection.objects.select_related("business").filter(phone_number_id=phone_id,active=True).first()
            if not connection:continue
            for message in value.get("messages",[]):
                if message.get("type")!="text":continue
                if not message.get("id") or not message.get("from") or not message.get("text",{}).get("body"):continue
                event,created=MessageEvent.objects.get_or_create(provider_message_id=message.get("id",""),defaults={"business":connection.business,"customer_phone":message.get("from",""),"inbound_text":message.get("text",{}).get("body","")})
                if not created and event.answered_at:continue
                intent=classify_question(event.inbound_text)
                try:reply=answer_business(connection.business,event.inbound_text,intent)
                except AIUnavailable:reply="Merci pour votre message. L’assistant ne peut pas répondre pour le moment; votre demande est transmise au commerçant."
                try:
                    send_text(connection,event.customer_phone,reply)
                    event.reply_text=reply
                    from django.utils import timezone
                    event.answered_at=timezone.now();event.save(update_fields=["reply_text","answered_at"])
                except Exception:
                    continue
    return HttpResponse("EVENT_RECEIVED",status=200)
