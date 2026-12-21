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

## GitHub Actions et frontend

Le workflow `Frontend · GitHub Pages` construit et publie le frontend à chaque push sur `main`. Active **Settings → Pages → Build and deployment → GitHub Actions** dans le dépôt. L’URL attendue est `https://cephaceavocevou45-collab.github.io/MACEVO-Assist/`.

Pour connecter la page publiée au backend hébergé, ajoute la variable Actions `VITE_API_BASE_URL` dans **Settings → Secrets and variables → Actions → Variables**. Valeur : URL publique du backend suivie de `/api`, par exemple `https://api.exemple.com/api`. Tant que le backend n’est pas déployé, l’inscription et les espaces privés ne marcheront que sur la version locale.

Le workflow backend vérifie la construction de l’image Docker. Il ne publie pas encore Django sur un hébergeur : ce service doit être déployé séparément sur une plateforme HTTPS, et ses secrets doivent être configurés dans cette plateforme. Les exécutions de build et de publication Pages apparaissent dans l’onglet **Actions**.

## WhatsApp Cloud API

Le webhook est `/api/webhooks/whatsapp/`. Meta ne peut pas joindre `localhost`; il faut une adresse publique HTTPS pointant vers Django. Une fois le backend déployé, enregistre cette URL dans l’application Meta, saisis le même jeton de vérification dans Meta et dans l’espace commerce, puis abonne l’objet WhatsApp Business aux événements de messages. Les Phone Number ID, WABA ID et jetons d’accès viennent de Meta. `WHATSAPP_APP_SECRET` et `WHATSAPP_ENCRYPTION_KEY` restent des secrets du backend, jamais des variables Vite.

## Limites MVP

La connexion WhatsApp est manuelle, pas encore via Meta Embedded Signup. Le backend Docker doit être hébergé avec une base de données persistante avant usage réel; SQLite inclus est destiné au développement. Le classificateur PyTorch repose sur un petit corpus français de prototype et n’est pas validé pour le fon.

### Relier le déploiement Django à Actions

Le workflow `Backend · Build image` construit l’image à chaque mise à jour du backend. Pour que GitHub Actions déclenche aussi son déploiement, crée d’abord le service Django sur Render depuis le dépôt et configure une base de données persistante. Dans Render, copie son **Deploy Hook**. Dans GitHub, ajoute le secret Actions `RENDER_DEPLOY_HOOK_URL` avec cette URL, puis la variable Actions `RENDER_DEPLOY_ENABLED=true`. Le job `Déploiement backend (Render)` apparaîtra alors et déclenchera le déploiement après le build. Le hook est secret et ne doit jamais être commité.

Après le premier déploiement backend, ajoute l’adresse publique du service dans `VITE_API_BASE_URL` (avec `/api`) et laisse le workflow Pages reconstruire le frontend. Tu pourras alors reporter l’URL publique `/api/webhooks/whatsapp/` dans Meta.
