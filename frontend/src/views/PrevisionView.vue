<script setup>
import { ref, onMounted } from "vue";
import api from "../api";

const lignes = ref([]);
const entrepots = ref([]);
const entrepot = ref("");
const fenetre = ref(7);
const horizon = ref(7);
const erreur = ref("");
const chargement = ref(false);

async function chargerEntrepots() {
  try {
    const res = await api.get("/entrepots/");
    entrepots.value = res.data.results ?? res.data;
  } catch (e) {
    entrepots.value = [];
  }
}

async function charger() {
  erreur.value = "";
  chargement.value = true;
  try {
    const params = { fenetre: fenetre.value, horizon: horizon.value };
    if (entrepot.value) params.entrepot = entrepot.value;
    const res = await api.get("/previsions/", { params });
    lignes.value = res.data;
  } catch (e) {
    erreur.value =
      e.response?.data?.detail || "Impossible de charger les prévisions.";
  } finally {
    chargement.value = false;
  }
}

onMounted(() => {
  chargerEntrepots();
  charger();
});
</script>

<template>
  <div class="prevision">
    <h1>Prévisions de consommation</h1>

    <div class="filtres">
      <label>
        Entrepôt
        <select v-model="entrepot" @change="charger">
          <option value="">Tous</option>
          <option v-for="e in entrepots" :key="e.id" :value="e.id">
            {{ e.nom }}
          </option>
        </select>
      </label>
      <label>
        Fenêtre (jours)
        <input v-model.number="fenetre" type="number" min="1" />
      </label>
      <label>
        Horizon (jours)
        <input v-model.number="horizon" type="number" min="1" />
      </label>
      <button @click="charger">Actualiser</button>
    </div>

    <p v-if="erreur" class="erreur">{{ erreur }}</p>
    <p v-else-if="chargement">Chargement...</p>

    <table v-else>
      <thead>
        <tr>
          <th>Référence</th>
          <th>Produit</th>
          <th>Stock actuel</th>
          <th>Conso. moyenne / jour</th>
          <th>Quantité prévue</th>
          <th>Jours de couverture</th>
          <th>Statut</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="l in lignes" :key="l.produit_id">
          <td>{{ l.reference }}</td>
          <td>{{ l.nom }}</td>
          <td>{{ l.stock_actuel }}</td>
          <td>{{ l.consommation_moyenne }}</td>
          <td>{{ l.quantite_prevue }}</td>
          <td>{{ l.jours_couverture ?? "-" }}</td>
          <td>
            <span v-if="l.rupture_probable" class="badge rouge">
              Rupture probable
            </span>
            <span v-else class="badge vert">OK</span>
          </td>
        </tr>
        <tr v-if="!lignes.length">
          <td colspan="7">Aucun produit.</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.filtres {
  display: flex;
  gap: 1rem;
  align-items: flex-end;
  margin-bottom: 1rem;
}
.filtres label {
  display: flex;
  flex-direction: column;
  font-size: 0.9rem;
}
table {
  width: 100%;
  border-collapse: collapse;
}
th,
td {
  padding: 0.5rem;
  border-bottom: 1px solid #ddd;
  text-align: left;
}
th {
  background: #2e7d32;
  color: #fff;
}
.badge {
  padding: 0.15rem 0.5rem;
  border-radius: 4px;
  font-size: 0.85rem;
}
.badge.rouge {
  background: #c62828;
  color: #fff;
}
.badge.vert {
  background: #e8f5e9;
  color: #2e7d32;
}
.erreur {
  color: #c62828;
}
</style>