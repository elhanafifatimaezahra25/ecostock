<script setup>
import { ref, onMounted } from "vue";
import api from "../api";

const lignes = ref([]);
const entrepots = ref([]);
const categories = ref([]);
const filtres = ref({ date_debut: "", date_fin: "", entrepot: "", categorie: "" });
const erreur = ref("");

async function charger() {
  erreur.value = "";
  const params = Object.fromEntries(
    Object.entries(filtres.value).filter(([, v]) => v !== "")
  );
  try {
    const res = await api.get("/rotation/", { params });
    lignes.value = res.data;
  } catch (e) {
    lignes.value = [];
    erreur.value = e.response?.data?.detail ?? "Erreur de chargement.";
  }
}

onMounted(async () => {
  charger();
  const [e, c] = await Promise.all([
    api.get("/entrepots/"),
    api.get("/categories/"),
  ]);
  entrepots.value = e.data.results ?? e.data;
  categories.value = c.data.results ?? c.data;
});
</script>

<template>
  <h2>Rotation des stocks</h2>

  <div>
    <label>Du <input type="date" v-model="filtres.date_debut" /></label>
    <label>Au <input type="date" v-model="filtres.date_fin" /></label>
    <select v-model="filtres.entrepot">
      <option value="">Tous les entrepôts</option>
      <option v-for="e in entrepots" :key="e.id" :value="e.id">{{ e.code }}</option>
    </select>
    <select v-model="filtres.categorie">
      <option value="">Toutes les catégories</option>
      <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.nom }}</option>
    </select>
    <button @click="charger">Afficher</button>
  </div>

  <p>Sans dates : 30 derniers jours.</p>
  <p v-if="erreur">{{ erreur }}</p>

  <table v-else>
    <thead>
      <tr>
        <th>Référence</th><th>Produit</th><th>Entrepôt</th>
        <th>Stock début</th><th>Stock fin</th><th>Sorties</th>
        <th>Rotation</th><th>Couverture (jours)</th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="l in lignes" :key="`${l.produit}-${l.entrepot}`">
        <td>{{ l.reference }}</td>
        <td>{{ l.produit_nom }}</td>
        <td>{{ l.entrepot_code }}</td>
        <td>{{ l.stock_debut }}</td>
        <td>{{ l.stock_fin }}</td>
        <td>{{ l.sorties }}</td>
        <td>{{ l.rotation ?? "-" }}</td>
        <td>{{ l.couverture_jours ?? "-" }}</td>
      </tr>
    </tbody>
  </table>
</template>

<style scoped>
h2 {
  margin: 0 0 16px;
  color: #1f2937;
}
div {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
  padding: 16px;
  background: #f3f4f6;
  border-radius: 8px;
}
input, select {
  padding: 8px;
  border: 1px solid #d1d5db;
  border-radius: 6px;
}
button {
  padding: 8px 20px;
  background: #2e7d32;
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
}
p {
  color: #6b7280;
}
table {
  width: 100%;
  border-collapse: collapse;
  background: white;
  color: #1f2937;
}
th, td {
  padding: 10px 12px;
  border-bottom: 1px solid #e5e7eb;
  text-align: left;
}
th {
  background: #2e7d32;
  color: white;
}
tbody tr:hover {
  background: #e8f5e9;
}
</style>