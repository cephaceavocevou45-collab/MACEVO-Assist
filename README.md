# MACEVO Assist

Assistant client pour commerces : React, Django, PyTorch et Gemini. Chaque compte possède un espace isolé avec son catalogue et sa base d’informations. Les questions sont classées par un petit modèle PyTorch local puis une réponse est générée par Gemini (ou OpenAI si configuré).

## Démarrage local

Depuis PowerShell :

```powershell
cd backend
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Renseigne `GEMINI_API_KEY` dans `.env` avec la clé Google AI Studio. Ne la publie pas dans Git. Puis démarre Django :

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Dans un autre terminal :

```powershell
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Ouvre `http://127.0.0.1:5173`.

## GitHub Actions et Cloudflare Pages

Le workflow `Frontend - Cloudflare Pages` construit React et publie chaque push sur `main` avec Wrangler. Dans Cloudflare, cree d'abord le projet Pages `macevo-assist` (branche de production `main`). Dans GitHub > Settings > Secrets and variables > Actions, ajoute les secrets `CLOUDFLARE_API_TOKEN` et `CLOUDFLARE_ACCOUNT_ID`. Le jeton doit avoir le droit Account > Cloudflare Pages > Edit. Ajoute aussi la variable Actions `CLOUDFLARE_DEPLOY_ENABLED=true` pour lancer la publication. Tant qu'elle n'est pas active, Actions construit le site et laisse le job de deploiement en attente (skipped). Les builds et publications du frontend apparaitront dans l'onglet Actions.

Le workflow `Backend - Docker build` verifie l'image Django et PyTorch, sans la publier. Cloudflare Containers peut heberger ce backend, mais demande le plan Workers Paid, avec un minimum annonce de 5 USD/mois, et il reste a choisir une base de donnees persistante. Je n'active donc pas le deploiement backend avant que cette option de facturation et la base soient decidees. Si Django est heberge, ajoute son URL publique suivie de `/api` comme variable GitHub Actions `VITE_API_BASE_URL`, puis relance Pages.

## WhatsApp Cloud API

Le webhook est `/api/webhooks/whatsapp/`. Meta ne peut pas joindre `localhost`; il faut une adresse publique HTTPS pointant vers Django. Une fois le backend déployé, enregistre cette URL dans l’application Meta, saisis le même jeton de vérification dans Meta et dans l’espace commerce, puis abonne l’objet WhatsApp Business aux événements de messages. Les Phone Number ID, WABA ID et jetons d’accès viennent de Meta. `WHATSAPP_APP_SECRET` et `WHATSAPP_ENCRYPTION_KEY` restent des secrets du backend, jamais des variables Vite.

## Limites MVP

La connexion WhatsApp est manuelle, pas encore via Meta Embedded Signup. Le backend Docker doit être hébergé avec une base de données persistante avant usage réel; SQLite inclus est destiné au développement. Le classificateur PyTorch repose sur un petit corpus français de prototype et n’est pas validé pour le fon.
