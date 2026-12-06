# EcoStock — Frontend

Application Vue 3 (Vite, Vue Router, Axios).

Le projet se lance depuis la racine avec `docker compose up --build`
(voir le README principal). Le frontend est accessible sur http://localhost:5173.

## Structure
- `src/views/` : pages (connexion, accueil, entrepôts, fournisseurs, produits)
- `src/router.js` : routes et protection des pages
- `src/api.js` : client Axios (ajoute le token JWT)