<script setup>
import { ref, computed, onMounted } from "vue";
import api, { getUser } from "../api"; // ajuste le chemin si ton api.js est ailleurs

const produits = ref([]);
const categories = ref([]);
const erreur = ref("");
const edition = ref(null); // id du produit en cours de modification
const nouvelleCategorie = ref("");

const vide = () => ({ reference: "", nom: "", categorie: "", prix_unitaire: "", seuil_minimum: 0 });
const form = ref(vide());

const role = getUser()?.role;
const peutEcrire = computed(() => role === "ADMIN" || role === "GESTIONNAIRE");

const liste = (res) => res.data.results ?? res.data;

async function charger() {
  try {
    const [p, c] = await Promise.all([api.get("/produits/"), api.get("/categories/")]);
    produits.value = liste(p);
    categories.value = liste(c);
  } catch {
    erreur.value = "Impossible de charger les données.";
  }
}

function messageErreur(e) {
  const d = e.response?.data;
  if (!d) return "Erreur réseau.";
  return Object.entries(d).map(([champ, msg]) => `${champ} : ${[].concat(msg).join(", ")}`).join(" | ");
}

async function enregistrer() {
  erreur.value = "";
  try {
    if (edition.value) await api.put(`/produits/${edition.value}/`, form.value);
    else await api.post("/produits/", form.value);
    annuler();
    await charger();
  } catch (e) {
    erreur.value = messageErreur(e);
  }
}

function modifier(p) {
  edition.value = p.id;
  form.value = {
    reference: p.reference,
    nom: p.nom,
    categorie: p.categorie,
    prix_unitaire: p.prix_unitaire,
    seuil_minimum: p.seuil_minimum,
  };
}

function annuler() {
  edition.value = null;
  form.value = vide();
}

async function supprimer(p) {
  if (!confirm(`Supprimer le produit ${p.reference} ?`)) return;
  try {
    await api.delete(`/produits/${p.id}/`);
    await charger();
  } catch (e) {
    erreur.value = messageErreur(e);
  }
}

async function ajouterCategorie() {
  if (!nouvelleCategorie.value.trim()) return;
  try {
    await api.post("/categories/", { nom: nouvelleCategorie.value.trim() });
    nouvelleCategorie.value = "";
    await charger();
  } catch (e) {
    erreur.value = messageErreur(e);
  }
}

onMounted(charger);
</script>

<template>
  <div class="page">
    <h1>Produits</h1>
    <p v-if="erreur" class="erreur">{{ erreur }}</p>

    <section v-if="peutEcrire" class="bloc">
      <h2>{{ edition ? "Modifier le produit" : "Nouveau produit" }}</h2>
      <form @submit.prevent="enregistrer" class="grille">
        <input v-model="form.reference" placeholder="Référence" required />
        <input v-model="form.nom" placeholder="Nom" required />
        <select v-model="form.categorie" required>
          <option value="" disabled>Catégorie</option>
          <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.nom }}</option>
        </select>
        <input v-model="form.prix_unitaire" type="number" step="0.01" min="0" placeholder="Prix" required />
        <input v-model="form.seuil_minimum" type="number" min="0" placeholder="Seuil minimum" required />
        <div>
          <button type="submit">{{ edition ? "Enregistrer" : "Ajouter" }}</button>
          <button v-if="edition" type="button" @click="annuler">Annuler</button>
        </div>
      </form>

      <form @submit.prevent="ajouterCategorie" class="categorie">
        <input v-model="nouvelleCategorie" placeholder="Nouvelle catégorie" />
        <button type="submit">Créer la catégorie</button>
      </form>
    </section>

    <table>
      <thead>
        <tr>
          <th>Référence</th><th>Nom</th><th>Catégorie</th><th>Prix</th><th>Seuil</th>
          <th v-if="peutEcrire">Actions</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="p in produits" :key="p.id">
          <td>{{ p.reference }}</td>
          <td>{{ p.nom }}</td>
          <td>{{ p.categorie_nom }}</td>
          <td>{{ p.prix_unitaire }}</td>
          <td>{{ p.seuil_minimum }}</td>
          <td v-if="peutEcrire">
            <button @click="modifier(p)">Modifier</button>
            <button @click="supprimer(p)">Supprimer</button>
          </td>
        </tr>
        <tr v-if="!produits.length">
          <td colspan="6">Aucun produit.</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.page { max-width: 900px; margin: 2rem auto; padding: 0 1rem; }
.bloc { margin-bottom: 1.5rem; }
.grille { display: grid; grid-template-columns: repeat(3, 1fr); gap: .5rem; margin-bottom: .75rem; }
.categorie { display: flex; gap: .5rem; }
table { width: 100%; border-collapse: collapse; }
th, td { border-bottom: 1px solid #ddd; padding: .5rem; text-align: left; }
.erreur { color: #b00020; }
button { margin-right: .4rem; }
</style>