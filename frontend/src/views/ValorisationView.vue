<script setup>
import { ref, onMounted } from "vue";
import api from "../api";

const data = ref({ total: 0, par_entrepot: [], detail: [] });
const entrepots = ref([]);
const categories = ref([]);
const filtreEntrepot = ref("");
const filtreCategorie = ref("");
const erreur = ref("");

const liste = (res) => res.data.results ?? res.data;
const mad = (v) =>
  Number(v).toLocaleString("fr-FR", { style: "currency", currency: "MAD" });

async function chargerReferences() {
  try {
    const [e, c] = await Promise.all([api.get("/entrepots/"), api.get("/categories/")]);
    entrepots.value = liste(e);
    categories.value = liste(c);
  } catch {
    erreur.value = "Impossible de charger les filtres.";
  }
}

async function charger() {
  erreur.value = "";
  try {
    const params = {};
    if (filtreEntrepot.value) params.entrepot = filtreEntrepot.value;
    if (filtreCategorie.value) params.categorie = filtreCategorie.value;
    const res = await api.get("/valorisation/", { params });
    data.value = res.data;
  } catch {
    erreur.value = "Impossible de charger la valorisation.";
  }
}

onMounted(async () => {
  await chargerReferences();
  await charger();
});

async function exporterExcel() {
  const params = {};
  if (filtreEntrepot.value) params.entrepot = filtreEntrepot.value;
  if (filtreCategorie.value) params.categorie = filtreCategorie.value;
  try {
    const res = await api.get("/valorisation/export/", {
      params,
      responseType: "blob",
    });
    const url = window.URL.createObjectURL(res.data);
    const a = document.createElement("a");
    a.href = url;
    a.download = "valorisation_stock.xlsx";
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  } catch (e) {
    alert("Échec de l'export Excel.");
  }
}
</script>

<template>
  <main class="page">
    <h1>Valorisation du stock</h1>
    <p v-if="erreur" class="erreur">{{ erreur }}</p>

    <div class="filtres">
      <select v-model="filtreEntrepot" @change="charger">
        <option value="">Tous les entrepots</option>
        <option v-for="e in entrepots" :key="e.id" :value="e.id">{{ e.nom }}</option>
      </select>
      <select v-model="filtreCategorie" @change="charger">
        <option value="">Toutes les categories</option>
        <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.nom }}</option>
      </select>
      <button @click="exporterExcel">Exporter en Excel</button>
    </div>

    <div class="total">
      Valeur totale : <strong>{{ mad(data.total) }}</strong>
    </div>

    <h2>Par entrepot</h2>
    <table>
      <thead><tr><th>Entrepot</th><th>Valeur</th></tr></thead>
      <tbody>
        <tr v-for="l in data.par_entrepot" :key="l.entrepot">
          <td>{{ l.entrepot }}</td><td>{{ mad(l.valeur) }}</td>
        </tr>
        <tr v-if="!data.par_entrepot.length"><td colspan="2">Aucun stock.</td></tr>
      </tbody>
    </table>

    <h2>Detail par produit</h2>
    <table>
      <thead>
        <tr><th>Reference</th><th>Produit</th><th>Entrepot</th><th>Quantite</th><th>Prix unitaire</th><th>Valeur</th></tr>
      </thead>
      <tbody>
        <tr v-for="(l, i) in data.detail" :key="i">
          <td>{{ l.reference }}</td><td>{{ l.produit }}</td><td>{{ l.entrepot }}</td>
          <td>{{ l.quantite }}</td><td>{{ mad(l.prix_unitaire) }}</td><td>{{ mad(l.valeur) }}</td>
        </tr>
        <tr v-if="!data.detail.length"><td colspan="6">Aucun stock.</td></tr>
      </tbody>
    </table>
  </main>
</template>

<style scoped>
.page { padding: 16px 24px; }
.filtres { display: flex; gap: 12px; margin-bottom: 16px; }
.total { font-size: 1.3rem; margin: 16px 0; }
table { border-collapse: collapse; width: 100%; margin-bottom: 24px; }
th, td { border: 1px solid #ccc; padding: 6px 10px; text-align: left; }
th { background: #e8f5e9; }
.erreur { color: #c62828; }
</style>