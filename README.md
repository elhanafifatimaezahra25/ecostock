# EcoStock — Gestion des stocks & Supply Chain

**Projet 3 — ILSI-4A, ENSAM Meknès** · Encadrant : Pr. S. Amri

EcoStock est une application web qui **centralise les stocks de plusieurs entrepôts**,
**déclenche une alerte** quand un produit passe sous son seuil minimum et **prépare la commande
au fournisseur**, jusqu'à la réception et au bon de livraison.

## Scénario principal

1. Le gestionnaire enregistre les produits et leurs fournisseurs.
2. Des sorties de stock sont enregistrées au fil des ventes.
3. Un produit passe sous son seuil : **une alerte est déclenchée automatiquement** (Celery).
4. Depuis l'alerte, **un bon de commande est pré-rempli** pour le fournisseur, puis envoyé.
5. À la livraison, la réception est validée : **le stock remonte**, l'alerte est résolue
   et un **bon de livraison PDF** est produit.
6. Le responsable consulte la **valorisation du stock**.

## Lancer le projet

Prérequis : **Docker Desktop**.

```bash
git clone https://github.com/elhanafifatimaezahra25/ecostock.git
cd ecostock
docker compose up --build
```

C'est tout : au démarrage, le backend attend PostgreSQL, applique les migrations et crée
les données de démonstration (commande `seed_demo`, sans doublons si on relance).

| Service | URL |
|---|---|
| Application | http://localhost:5173 |
| API (navigable) | http://localhost:8000/api/ |
| Admin Django | http://localhost:8000/admin/ |

### Comptes de démonstration

| Utilisateur | Mot de passe | Rôle |
|---|---|---|
| `admin` | `admin123` | Administrateur |
| `gestionnaire` | `gestion123` | Gestionnaire de stock |
| `responsable` | `resp123` | Responsable |

Données créées : 3 entrepôts (Meknès, Fès, Casablanca), 3 fournisseurs, 8 produits et leurs stocks.
Pour la démo, **P-001 est à 12 unités à Meknès pour un seuil de 10** : une sortie de 3 déclenche l'alerte.

> Ces mots de passe ne servent qu'à la démonstration en local.

## Architecture

```
 Navigateur ──► Vue 3 (Vite) :5173 ──► API Django REST :8000 ──► PostgreSQL 16
                                              │
                                              ▼
                                            Redis ◄──► Celery worker
                                              ▲
                                        Celery beat (toutes les 15 min)
```

| Service Docker | Rôle |
|---|---|
| `frontend` | Interface Vue 3 + Vue Router + Axios |
| `backend` | API Django REST Framework, authentification JWT (simplejwt) |
| `db` | PostgreSQL 16, données persistées dans le volume `pgdata` |
| `redis` | File de messages de Celery |
| `worker` | Exécute les tâches asynchrones (vérification des seuils après chaque mouvement) |
| `beat` | Planifie la vérification de tous les stocks toutes les 15 minutes |

## Fonctionnalités

| Domaine | Ce que fait l'application | Page |
|---|---|---|
| Authentification | Connexion JWT, rôle inclus dans le token, interface adaptée au rôle | `/login` |
| Référentiel | Entrepôts et fournisseurs (écriture réservée à l'Administrateur) | `/entrepots`, `/fournisseurs` |
| Catalogue | Produits, catégories, import CSV | `/produits` |
| Stocks | Entrées, sorties, transferts entre entrepôts, inventaire, historique | `/stocks` |
| Alertes | Alerte automatique sous le seuil, résolue quand le stock remonte | `/stocks`, `/commandes` |
| Commandes | Bons de commande (manuels ou depuis une alerte), envoi, réception, bon de livraison PDF | `/commandes` |
| Reporting |  Valorisation du stock par entrepôt et par catégorie, export Excel (.xlsx), prévisions de consommation (moyenne mobile)| `/valorisation`, `/previsions` |

## Rôles et droits

| Action | Administrateur | Gestionnaire | Responsable |
|---|:---:|:---:|:---:|
| Consulter les données | ✔ | ✔ | ✔ |
| Gérer entrepôts et fournisseurs | ✔ | | |
| Gérer produits, mouvements, transferts | ✔ | ✔ | |
| Créer, envoyer, réceptionner des commandes | ✔ | ✔ | |
| Consulter la valorisation du stock | ✔ | ✔ | ✔ |

## API

Toutes les routes demandent un token JWT (`Authorization: Bearer <access>`), sauf la connexion.

| Ressource | Endpoints principaux |
|---|---|
| Authentification | `POST /api/auth/login/`, `POST /api/auth/refresh/`, `GET /api/auth/me/` |
| Référentiel | `/api/entrepots/`, `/api/fournisseurs/` |
| Catalogue | `/api/categories/`, `/api/produits/`, `POST /api/produits/import-csv/` |
| Stocks | `/api/mouvements/`, `/api/stocks/`, `/api/transferts/`, `/api/alertes/` |
| Commandes | `/api/commandes/`, `…/{id}/envoyer/`, `…/{id}/receptionner/`, `…/{id}/annuler/`, `…/{id}/bon-livraison/`, `POST /api/commandes/depuis-alerte/` |
| Reporting | `GET /api/valorisation/`, `GET /api/valorisation/export/` (fichier .xlsx), `GET /api/previsions/` |

Détail des corps de requête, des filtres et des règles métier : **[docs/API.md](docs/API.md)**.

## Tests et qualité

```bash
docker compose exec backend python manage.py test                 # tous les tests
docker compose exec backend coverage run manage.py test           # avec mesure de couverture
docker compose exec backend coverage report
```

Plus de 100 tests automatisés, **couverture de 96 %** du backend (objectif du projet : 60 %).
Le scénario complet (alerte → bon de commande → réception → alerte résolue) est couvert par
`commandes.tests.DepuisAlerteTests.test_scenario_complet_alerte_resolue`.

## Documentation

| Document | Fichier |
|---|---|
| Diagramme de classes | `docs/diagramme_classes.puml` |
| Diagramme de cas d'utilisation | `docs/usecase.png` |
| Diagrammes de séquence | `docs/01-mouvement-stock.png`, `docs/sequence-02-transfert.png`, `docs/sequence-03-alerte-seuil.png`, `docs/sequence-04-alerte-bon-commande.png` |
| Contrat d'interface alerte → commande | `docs/contrat_alerte_commande.md` |
| Référence complète de l'API | `docs/API.md` |

## Structure du dépôt

```
ecostock/
├── backend/
│   ├── config/        # réglages Django, Celery, URLs
│   ├── users/         # utilisateur avec rôle, JWT, permissions
│   ├── referentiel/   # entrepôts, fournisseurs
│   ├── catalogue/     # catégories, produits, import CSV
│   ├── stocks/        # stocks, mouvements, transferts, alertes, valorisation
│   └── commandes/     # bons de commande, réception, bon de livraison PDF, données de démo
├── frontend/          # Vue 3 (vues dans src/views)
├── docs/              # diagrammes UML et documentation
└── docker-compose.yml
```

## Organisation du projet

- **Méthode** : Scrum sous Jira, 3 sprints d'une semaine, rôle de Scrum Master alterné.
- **Commits** : `ECO-12: description` (clé du ticket Jira, commits liés aux tickets).
- **Branches** : une par ticket (`ECO-12-nom-court`), fusion par Pull Request après revue croisée.
