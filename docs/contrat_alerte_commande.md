# Contrat d'interface : Alerte (B) → Bon de commande (A)

## 1. Côté B (app `stocks`)
`Alerte` : `produit`, `entrepot`, `quantite_declenchement`, `seuil`,
`statut` (`ACTIVE` / `RESOLUE`), `date_creation`, `date_resolution`.

- Après chaque mouvement de stock, `verifier_seuil()` est lancé (tâche Celery, après commit).
- Le beat Celery revérifie tous les stocks toutes les 15 min.
- Une seule alerte `ACTIVE` par couple produit + entrepôt (contrainte en base).
- L'alerte passe automatiquement en `RESOLUE` quand le stock repasse au-dessus du seuil.

## 2. Côté A (app `commandes`)
`POST /api/commandes/depuis-alerte/` — rôles : Administrateur, Gestionnaire.

Corps : `{ "alerte_id": 5, "quantite": 50 }` (`quantite` facultative).
Quantité par défaut : `max(2 × seuil − quantite_declenchement, seuil)`.

Effets : crée un bon `BROUILLON` (fournisseur du produit, entrepôt de l'alerte, prix du produit),
lié à l'alerte par `BonCommande.alerte` (OneToOne).

Erreurs `400` : alerte non `ACTIVE`, produit sans fournisseur, bon déjà en cours pour cette alerte.

## 3. Boucle complète
Sortie de stock → alerte `ACTIVE` → bon de commande → envoi → réception
→ mouvement d'entrée (`enregistrer_mouvement`) → stock au-dessus du seuil → alerte `RESOLUE`.
