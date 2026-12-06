# EcoStock — Gestion des stocks & Supply Chain

Projet 3 — ILSI-4A, ENSAM Meknès — Encadrant : Pr. S. Amri

Application web qui centralise les stocks de plusieurs entrepôts, déclenche une alerte
quand un produit passe sous son seuil et prépare la commande fournisseur.

## Stack
- **Backend** : Django + Django REST Framework, authentification JWT
- **Frontend** : Vue 3 (Vite) + Vue Router + Axios
- **Base de données** : PostgreSQL 16
- **Tâches asynchrones** : Celery + Redis
- **Conteneurisation** : Docker Compose

## Lancer le projet

Prérequis : Docker Desktop.

```bash
git clone https://github.com/elhanafifatimaezahra25/ecostock.git
cd ecostock
docker compose up --build
```

Au premier lancement, dans un autre terminal :

```bash
docker compose run --rm backend python manage.py migrate
docker compose run --rm backend python manage.py createsuperuser
```

Puis dans l'admin Django, mettre le rôle de l'utilisateur sur **Administrateur**.

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| API | http://localhost:8000/api/ |
| Admin Django | http://localhost:8000/admin/ |

## Rôles
- **Administrateur** : gère les utilisateurs, les entrepôts et les fournisseurs
- **Gestionnaire de stock** : enregistre les mouvements, traite les alertes, passe les commandes
- **Responsable** : consulte les rapports et les prévisions

## API (Sprint 1)
| Méthode | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/login/` | Connexion, renvoie `access` + `refresh` |
| POST | `/api/auth/refresh/` | Renouvelle le token |
| GET | `/api/auth/me/` | Utilisateur connecté |
| CRUD | `/api/entrepots/` | Entrepôts (écriture : Administrateur) |
| CRUD | `/api/fournisseurs/` | Fournisseurs (écriture : Administrateur) |
| CRUD | `/api/categories/` | Catégories de produits (écriture : Administrateur, Gestionnaire) |
| CRUD | `/api/produits/` | Produits : référence, catégorie, fournisseur, prix, seuil minimum (écriture : Administrateur, Gestionnaire) |

## Conventions
- Commits : `ECO-12: description` (clé du ticket Jira)
- Une branche par ticket : `ECO-12-nom-court`
- Une revue croisée de PR par sprint

## Documentation
- Diagramme de classes : `docs/diagramme_classes.png`
## Pages (frontend)
- `/produits` : liste, création, modification et suppression des produits, création de catégories
### Import CSV des produits

`POST /api/produits/import-csv/` (rôles ADMIN et GESTIONNAIRE)

Envoi d'un fichier CSV en `multipart/form-data` (champ `file`, 1 Mo max).

Colonnes : `reference, nom, categorie, prix_unitaire, seuil_minimum`
(séparateur `,` ou `;`, encodage UTF-8, `seuil_minimum` optionnel).

- Import ligne par ligne : les lignes valides sont créées, les invalides sont signalées.
- Une catégorie inconnue est créée automatiquement.
- Une référence déjà existante (en base ou dans le fichier) est refusée.

Réponse : `{"crees": 18, "erreurs": [{"ligne": 5, "motif": "prix_unitaire invalide : ..."}]}`

Un fichier d'exemple est fourni : `produits.csv` (18 produits valides, 3 lignes en erreur volontaires).
Interface : bouton « Importer un CSV » sur la page `/produits`.