import json
from urllib.request import Request, urlopen
from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings

def encrypt_token(value):
    if not settings.WHATSAPP_ENCRYPTION_KEY: raise ValueError("WHATSAPP_ENCRYPTION_KEY doit être configurée sur le serveur.")
    return Fernet(settings.WHATSAPP_ENCRYPTION_KEY.encode()).encrypt(value.encode()).decode()

def decrypt_token(value):
    try: return Fernet(settings.WHATSAPP_ENCRYPTION_KEY.encode()).decrypt(value.encode()).decode()
    except (InvalidToken,ValueError) as error: raise ValueError("La clé de chiffrement WhatsApp est invalide.") from error

def send_text(connection, recipient, text):
    body={"messaging_product":"whatsapp","recipient_type":"individual","to":recipient,"type":"text","text":{"preview_url":False,"body":text[:4000]}}
    url=f"https://graph.facebook.com/{settings.WHATSAPP_GRAPH_VERSION}/{connection.phone_number_id}/messages"
    request=Request(url,data=json.dumps(body).encode(),headers={"Authorization":f"Bearer {decrypt_token(connection.access_token_encrypted)}","Content-Type":"application/json"},method="POST")
    with urlopen(request,timeout=25) as response: return json.loads(response.read().decode())
