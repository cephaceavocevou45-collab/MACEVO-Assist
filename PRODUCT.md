# MACEVO Assist — périmètre du MVP

## Ce que le produit fait

MACEVO Assist est un SaaS d’assistance client destiné aux commerces. Un compte correspond à un commerce : son catalogue et sa base de réponses sont isolés des autres espaces. Le commerçant peut tester un vrai modèle de langage configuré sur le serveur. L’assistant reçoit le contexte du seul commerce connecté et doit s’en tenir à ces informations.

Le MVP comprend :

- inscription et connexion par e-mail et mot de passe;
- espace commerce privé;
- gestion du catalogue et des informations/FAQ;
- requête réelle vers Gemini (`generateContent`) par défaut; OpenAI reste disponible en option;
- configuration manuelle de WhatsApp Business Cloud API;
- webhook entrant, vérification de signature Meta, déduplication et réponse automatique;
- chiffrement au repos du jeton WhatsApp.

## Conditions nécessaires pour l’IA et WhatsApp

Gemini est le fournisseur par défaut et nécessite `GEMINI_API_KEY` dans le `.env` backend. OpenAI reste sélectionnable avec `AI_PROVIDER=openai` et `OPENAI_API_KEY`. Le panneau privé n’utilise pas de réponses simulées; quotas et facturation dépendent du fournisseur choisi.

WhatsApp exige un compte/app Meta configuré, un Phone Number ID, un jeton d’accès, l’App Secret et un webhook public HTTPS. La connexion OAuth/Embedded Signup Meta n’est pas encore construite; l’utilisateur saisit manuellement ses identifiants dans son espace. Le serveur local ne peut pas recevoir les appels de webhook Meta.

## Limites avant production

Ce MVP ne doit pas encore recevoir les comptes de clients réels. Il manque notamment le déploiement et le domaine HTTPS, une base de données de production, la réinitialisation de mot de passe, les limites anti-abus, les sauvegardes, une politique de confidentialité/rétention, le suivi des erreurs et un processus complet de reprise humaine WhatsApp. Il faut aussi valider le comportement et les limites de réponse avec de vrais scénarios avant toute activation client.

Les données de commerce ne sont plus préremplies avec Maison Kora : chaque commerçant ajoute ses propres informations après inscription.

## Module ML/PyTorch

Un réseau PyTorch classe les questions dans six intentions à partir d’un petit corpus français de démonstration. La prédiction (classe et confiance) est visible dans le test privé et peut fournir un indice au modèle de langage. PyTorch ne rédige pas la réponse métier. Le corpus est trop petit et synthétique pour mesurer une performance client; aucune langue locale n’est annoncée comme prise en charge.
