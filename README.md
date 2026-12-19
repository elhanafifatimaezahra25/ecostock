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
## Stocks et mouvements (ECO-14)

Le niveau de stock est conservé par produit et par entrepôt (`Stock`). Chaque entrée ou sortie crée un mouvement (`MouvementStock`) qui met à jour ce niveau dans une transaction. Les mouvements ne sont ni modifiables ni supprimables : pour corriger une erreur, on enregistre un mouvement inverse.

### Endpoints

| Méthode | URL | Rôle | Droits |
|---|---|---|---|
| POST | `/api/mouvements/` | Enregistrer une entrée ou une sortie | ADMIN, GESTIONNAIRE |
| GET | `/api/mouvements/` | Historique des mouvements | Tout utilisateur connecté |
| GET | `/api/mouvements/{id}/` | Détail d'un mouvement | Tout utilisateur connecté |
| GET | `/api/stocks/` | Inventaire (produit × entrepôt) | Tout utilisateur connecté |

`PUT`, `PATCH` et `DELETE` sur un mouvement renvoient `405`.

### Corps d'un mouvement (POST)

```json
{
  "produit": 1,
  "entrepot": 1,
  "type_mouvement": "ENTREE",
  "quantite": 10,
  "remarque": "Reception fournisseur"
}
```

- `type_mouvement` : `ENTREE` ou `SORTIE`
- `quantite` : entier strictement positif
- `remarque` : facultatif
- `date_mouvement` et `utilisateur` sont renseignés par le serveur

### Règles métier

- Une sortie supérieure au stock disponible est refusée (`400`, message « Stock insuffisant : N disponible(s) »). Le stock ne devient jamais négatif.
- Une quantité nulle ou négative est refusée (`400`).
- La première entrée d'un produit dans un entrepôt crée la ligne de stock.

### Filtres

| Endpoint | Paramètres |
|---|---|
| `/api/mouvements/` | `produit`, `entrepot`, `type` (`ENTREE` ou `SORTIE`), `date_debut`, `date_fin` (format `AAAA-MM-JJ`) |
| `/api/stocks/` | `produit`, `entrepot` |

Exemple : `GET /api/mouvements/?entrepot=1&type=SORTIE`

### Interface

Page `/stocks` : formulaire d'entrée ou de sortie, inventaire par entrepôt, historique filtrable.

### Tests

```
docker compose run --rm backend python manage.py test stocks
```
### Transferts entre entrepots (ECO-16)

`POST /api/transferts/` : transfere une quantite d'un entrepot a un autre (sortie dans la source + entree dans la destination, dans la meme transaction).

Corps de la requete :

```json
{
  "produit": 1,
  "entrepot_source": 1,
  "entrepot_destination": 2,
  "quantite": 4,
  "remarque": "facultatif"
}
```

- Reponse 201 : le transfert avec ses deux mouvements (`mouvements`).
- Reponse 400 : stock source insuffisant, source = destination, destination inactive ou quantite <= 0. Rien n'est modifie.

`GET /api/transferts/` et `GET /api/transferts/<id>/` : lecture, filtres `produit` et `entrepot` (source ou destination). PUT, PATCH et DELETE renvoient 405.

Droits : lecture pour tout utilisateur connecte, ecriture pour ADMIN et GESTIONNAIRE.
Chaque mouvement issu d'un transfert porte son identifiant dans le champ `transfert`.
## Alertes de stock sous le seuil minimum (ECO-17)

Une alerte est créée quand la quantité d'un produit dans un entrepôt passe **strictement sous** son `seuil_minimum`. Elle est résolue automatiquement quand le stock remonte au niveau du seuil ou au-dessus.

### Fonctionnement

- Modèle `Alerte` (app `stocks`) : produit, entrepôt, quantité au déclenchement, seuil, statut (`ACTIVE` ou `RESOLUE`), dates de création et de résolution.
- Une seule alerte `ACTIVE` par couple (produit, entrepôt), garantie par une contrainte en base. L'historique des alertes résolues est conservé.
- Chaque mouvement ou transfert déclenche, après validation de la transaction, la tâche Celery `stocks.tasks.verifier_seuil_task` pour l'entrepôt concerné (source et destination pour un transfert).
- Une tâche planifiée Celery beat, `stocks.tasks.verifier_tous_les_seuils`, vérifie tous les stocks toutes les 15 minutes (`CELERY_BEAT_SCHEDULE` dans `config/settings.py`). Elle rattrape les cas manqués, par exemple si Redis était arrêté.
- Si Celery est indisponible, le mouvement reste enregistré : l'erreur est journalisée et la tâche planifiée prend le relais.

### API

| Méthode | URL | Description |
|---|---|---|
| GET | `/api/alertes/` | Liste des alertes (lecture pour tout utilisateur connecté) |
| GET | `/api/alertes/?statut=ACTIVE` | Alertes actives seulement (`RESOLUE` pour l'historique) |

L'API est en lecture seule : un `POST`, `PUT`, `PATCH` ou `DELETE` renvoie 405.

### Interface

La page `/stocks` affiche un bandeau rouge avec le tableau des alertes actives. Il se rafraîchit environ 1,5 seconde après chaque mouvement ou transfert, le temps que la tâche Celery s'exécute.

### Tests

```bash
docker compose run --rm backend python manage.py test stocks.tests_alertes
```

### Lien avec les commandes (ECO-13)

À ce stade, l'alerte est créée et affichée. La génération d'un bon de commande à partir d'une alerte sera branchée dans `stocks/alertes.py`, juste après la création de l'alerte .

## Valorisation du stock (ECO-28)

`GET /api/valorisation/` : valeur du stock (quantité × prix unitaire), lecture pour tout utilisateur connecté.

### Filtres

| Paramètre | Description |
|---|---|
| `entrepot` | Identifiant d'un entrepôt |
| `categorie` | Identifiant d'une catégorie de produits |

### Réponse

```json
{
  "total": "580.00",
  "par_entrepot": [{"entrepot": "Entrepot 1", "valeur": "500.00"}],
  "detail": [
    {
      "produit": "Produit 1", "reference": "P-001", "entrepot": "Entrepot 1",
      "quantite": 10, "prix_unitaire": "50.00", "valeur": "500.00"
    }
  ]
}
```

- Un stock vide donne un total de 0 et un détail vide.
- Sans connexion : `401`.

### Interface

Page `/valorisation` : total, valeur par entrepôt, détail par produit, filtres par entrepôt et par catégorie.

### Tests

```bash
docker compose run --rm backend python manage.py test stocks.tests_valorisation
```