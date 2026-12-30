# EcoStock — Documentation détaillée de l'API

Référence complète des endpoints. Pour la présentation du projet et le lancement, voir le [README](../README.md).

Toutes les routes sont préfixées par `/api/` et demandent un token JWT
(`Authorization: Bearer <access>`), sauf `/api/auth/login/` et `/api/auth/refresh/`.

## Commandes fournisseurs (ECO-18, ECO-20, ECO-23)

| Méthode | URL | Description | Droits |
|---|---|---|---|
| GET | `/api/commandes/` | Liste des bons (filtre `?statut=`) | Tout utilisateur connecté |
| POST | `/api/commandes/` | Créer un bon brouillon avec ses lignes | ADMIN, GESTIONNAIRE |
| PUT/PATCH | `/api/commandes/{id}/` | Modifier un brouillon | ADMIN, GESTIONNAIRE |
| DELETE | `/api/commandes/{id}/` | Supprimer un brouillon | ADMIN, GESTIONNAIRE |
| POST | `/api/commandes/{id}/envoyer/` | BROUILLON → ENVOYEE | ADMIN, GESTIONNAIRE |
| POST | `/api/commandes/{id}/annuler/` | BROUILLON ou ENVOYEE → ANNULEE | ADMIN, GESTIONNAIRE |
| POST | `/api/commandes/{id}/receptionner/` | ENVOYEE → RECUE, crée un mouvement d'entrée par ligne | ADMIN, GESTIONNAIRE |
| POST | `/api/commandes/depuis-alerte/` | Crée un bon brouillon depuis une alerte active | ADMIN, GESTIONNAIRE |
| GET | `/api/commandes/{id}/bon-livraison/` | Bon de livraison PDF (commande reçue) | Tout utilisateur connecté |

Corps d'une création :

```json
{
  "fournisseur": 1,
  "entrepot": 1,
  "lignes": [{ "produit": 3, "quantite": 10 }]
}
```

- Le `prix_unitaire` d'une ligne reprend par défaut celui du produit.
- Le numéro (`BC-AAAA-XXXX`) est attribué automatiquement.
- Un bon doit contenir au moins une ligne ; seul un brouillon est modifiable ou supprimable.
- La réception est protégée par un verrou de ligne (`select_for_update`) : deux clics simultanés
  ne peuvent pas réceptionner deux fois le même bon.

Bon de commande depuis une alerte : `{ "alerte_id": 5, "quantite": 50 }` (`quantite` facultative,
par défaut `max(2 × seuil − quantité au déclenchement, seuil)`). Refusé si l'alerte n'est pas active,
si un bon est déjà en cours pour elle ou si le produit n'a pas de fournisseur.
Voir aussi `docs/contrat_alerte_commande.md`.

## Produits et catégories (ECO-8, ECO-9)

### Pages (frontend)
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

Une alerte active peut être transformée en bon de commande brouillon avec
`POST /api/commandes/depuis-alerte/` (voir la section Commandes). La page `/commandes` affiche
les alertes à traiter avec un bouton « Créer le bon de commande ». À la réception du bon,
le stock remonte et l'alerte passe automatiquement en `RESOLUE`.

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
### Export Excel (ECO-29)

`GET /api/valorisation/export/` : télécharge la valorisation au format Excel (`valorisation_stock.xlsx`), lecture pour tout utilisateur connecté.

Mêmes filtres que `/api/valorisation/` : `entrepot` et `categorie`.

- Feuille « Synthèse » : valeur par entrepôt et ligne TOTAL.
- Feuille « Détail » : produit, référence, entrepôt, quantité, prix unitaire, valeur et ligne TOTAL.
- Sans connexion : `401`.

## Prévisions de consommation (ECO-30)

`GET /api/previsions/` : prévision par moyenne mobile des sorties, lecture pour tout utilisateur connecté.

Les sorties issues d'un transfert sont exclues (un transfert n'est pas de la consommation).

### Filtres

| Paramètre | Description |
|---|---|
| `entrepot` | Identifiant d'un entrepôt (facultatif) |
| `fenetre` | Nombre de jours d'historique pour la moyenne (défaut 7) |
| `horizon` | Nombre de jours à prévoir (défaut 7) |

### Réponse

Liste triée par couverture croissante (produits sans consommation en fin de liste).

```json
[
  {
    "produit_id": 3,
    "reference": "P-001",
    "nom": "Stylo bleu",
    "stock_actuel": 44,
    "consommation_moyenne": 2.0,
    "quantite_prevue": 14.0,
    "jours_couverture": 22.0,
    "rupture_probable": false
  }
]
```

- `consommation_moyenne` : sorties de la fenêtre divisées par le nombre de jours.
- `quantite_prevue` : consommation moyenne × horizon.
- `jours_couverture` : stock actuel / consommation moyenne, `null` si aucune sortie récente.
- `rupture_probable` : `true` si `jours_couverture` est inférieur à l'horizon.
- `fenetre` ou `horizon` non entier ou inférieur à 1 : `400`.
- Sans connexion : `401`.

### Interface

Page `/previsions` : tableau des prévisions, filtre par entrepôt, réglage de la fenêtre et de l'horizon, badge rouge « Rupture probable ».

### Tests

```bash
docker compose run --rm backend python manage.py test stocks.tests_prevision
```
## Rotation des stocks

`GET /api/rotation/` (utilisateur connecté)

| Paramètre | Description |
|---|---|
| `date_debut` | AAAA-MM-JJ, par défaut 29 jours avant `date_fin` |
| `date_fin` | AAAA-MM-JJ, par défaut aujourd'hui |
| `entrepot` | identifiant de l'entrepôt |
| `categorie` | identifiant de la catégorie |

- Rotation = sorties (hors transferts) ÷ stock moyen.
- Stock moyen = (stock début + stock fin) ÷ 2. Cette moyenne sur deux points surestime la rotation quand le stock est très bas.
- Couverture (jours) = stock fin ÷ sorties moyennes par jour.
- Erreur 400 : date ou filtre invalide, `date_debut` après `date_fin`, `date_fin` dans le futur.

### Réponse

Une ligne par produit et entrepôt : `produit`, `reference`, `produit_nom`, `entrepot`, `entrepot_code`, `stock_debut`, `stock_fin`, `sorties`, `rotation`, `couverture_jours`.

`rotation` vaut `null` si le stock moyen est nul, `couverture_jours` vaut `null` sans sortie sur la période.

### Interface

Page `/rotation` : tableau, filtres par dates, entrepôt et catégorie.

### Tests

```bash
docker compose run --rm backend python manage.py test stocks.tests_rotation
```