<script setup>
import { ref, computed, onMounted } from "vue";
import api, { getUser } from "../api";

const role = getUser()?.role;
const peutModifier = role === "ADMIN" || role === "GESTIONNAIRE";

const commandes = ref([]);
const fournisseurs = ref([]);
const entrepots = ref([]);
const produits = ref([]);
const alertes = ref([]);
const ouvert = ref(null);
const error = ref("");

const form = ref({ fournisseur: "", entrepot: "", lignes: [{ produit: "", quantite: 1 }] });

const liste = (data) => data.results ?? data;
const produitsDuFournisseur = computed(() =>
  produits.value.filter((p) => !form.value.fournisseur || p.fournisseur === Number(form.value.fournisseur))
);

// Alertes actives qui n'ont pas encore de bon de commande en cours
const alertesATraiter = computed(() => {
  const dejaCommandees = new Set(commandes.value.filter((b) => b.alerte).map((b) => b.alerte));
  return alertes.value.filter((a) => !dejaCommandees.has(a.id));
});
const quantiteSuggeree = (a) => Math.max(2 * a.seuil - a.quantite_declenchement, a.seuil, 1);

async function charger() {
  const [c, a] = await Promise.all([api.get("/commandes/"), api.get("/alertes/", { params: { statut: "ACTIVE" } })]);
  commandes.value = liste(c.data);
  alertes.value = liste(a.data);
}

async function commanderDepuisAlerte(a) {
  try {
    await api.post("/commandes/depuis-alerte/", { alerte_id: a.id });
    await charger();
  } catch (e) {
    alert(e.response?.data?.detail ?? "Erreur");
  }
}

onMounted(async () => {
  const [f, e, p] = await Promise.all([api.get("/fournisseurs/"), api.get("/entrepots/"), api.get("/produits/")]);
  fournisseurs.value = liste(f.data);
  entrepots.value = liste(e.data);
  produits.value = liste(p.data);
  charger();
});

function ajouterLigne() {
  form.value.lignes.push({ produit: "", quantite: 1 });
}
function retirerLigne(i) {
  form.value.lignes.splice(i, 1);
}

async function creer() {
  error.value = "";
  try {
    await api.post("/commandes/", form.value);
    form.value = { fournisseur: "", entrepot: "", lignes: [{ produit: "", quantite: 1 }] };
    charger();
  } catch (e) {
    error.value = JSON.stringify(e.response?.data ?? "Erreur");
  }
}

async function action(bon, nom) {
  try {
    await api.post(`/commandes/${bon.id}/${nom}/`);
    charger();
  } catch (e) {
    alert(e.response?.data?.detail ?? "Erreur");
  }
}

async function supprimer(bon) {
  if (!confirm(`Supprimer ${bon.numero} ?`)) return;
  await api.delete(`/commandes/${bon.id}/`);
  charger();
}

async function telechargerBonLivraison(bon) {
  try {
    const r = await api.get(`/commandes/${bon.id}/bon-livraison/`, { responseType: "blob" });
    const url = URL.createObjectURL(r.data);
    const lien = document.createElement("a");
    lien.href = url;
    lien.download = `bon-livraison-${bon.numero.replace("BC-", "BL-")}.pdf`;
    lien.click();
    URL.revokeObjectURL(url);
  } catch {
    alert("Impossible de générer le bon de livraison.");
  }
}

async function receptionner(bon) {
  if (!confirm(`Confirmer la réception de ${bon.numero} ? Le stock de ${bon.entrepot_nom} sera augmenté.`)) return;
  action(bon, "receptionner");
}
</script>

<template>
  <div class="page">
    <h2>Commandes fournisseurs</h2>

    <section v-if="peutModifier && alertesATraiter.length" class="carte alertes">
      <h3>⚠️ Alertes de stock à traiter ({{ alertesATraiter.length }})</h3>
      <table>
        <thead>
          <tr><th>Produit</th><th>Entrepôt</th><th>Stock</th><th>Seuil</th><th>Quantité suggérée</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="a in alertesATraiter" :key="a.id">
            <td>{{ a.produit_reference }} - {{ a.produit_nom }}</td>
            <td>{{ a.entrepot_nom }}</td>
            <td>{{ a.quantite_declenchement }}</td>
            <td>{{ a.seuil }}</td>
            <td>{{ quantiteSuggeree(a) }}</td>
            <td><button class="principal" @click="commanderDepuisAlerte(a)">Créer le bon de commande</button></td>
          </tr>
        </tbody>
      </table>
    </section>

    <form v-if="peutModifier" class="carte" @submit.prevent="creer">
      <h3>Nouveau bon de commande</h3>
      <div class="ligne">
        <label>Fournisseur
          <select v-model="form.fournisseur" required>
            <option value="" disabled>Choisir…</option>
            <option v-for="f in fournisseurs" :key="f.id" :value="f.id">{{ f.nom }}</option>
          </select>
        </label>
        <label>Entrepôt de livraison
          <select v-model="form.entrepot" required>
            <option value="" disabled>Choisir…</option>
            <option v-for="e in entrepots" :key="e.id" :value="e.id">{{ e.code }} - {{ e.nom }}</option>
          </select>
        </label>
      </div>

      <div v-for="(l, i) in form.lignes" :key="i" class="ligne">
        <label>Produit
          <select v-model="l.produit" required>
            <option value="" disabled>Choisir…</option>
            <option v-for="p in produitsDuFournisseur" :key="p.id" :value="p.id">
              {{ p.reference }} - {{ p.nom }} ({{ p.prix_unitaire }} DH)
            </option>
          </select>
        </label>
        <label>Quantité
          <input type="number" min="1" v-model.number="l.quantite" required />
        </label>
        <button type="button" v-if="form.lignes.length > 1" @click="retirerLigne(i)">✕</button>
      </div>

      <button type="button" @click="ajouterLigne">+ Ajouter une ligne</button>
      <button type="submit" class="principal">Créer le bon</button>
      <p v-if="error" class="error">{{ error }}</p>
    </form>

    <table>
      <thead>
        <tr>
          <th>N°</th><th>Fournisseur</th><th>Entrepôt</th><th>Statut</th><th>Total</th><th>Date</th>
          <th v-if="peutModifier">Actions</th>
        </tr>
      </thead>
      <tbody>
        <template v-for="b in commandes" :key="b.id">
          <tr @click="ouvert = ouvert === b.id ? null : b.id" class="cliquable">
            <td>{{ b.numero }} <span v-if="b.alerte" class="badge-alerte" title="Créé depuis une alerte">⚠️</span></td>
            <td>{{ b.fournisseur_nom }}</td>
            <td>{{ b.entrepot_nom }}</td>
            <td><span :class="['statut', b.statut]">{{ b.statut }}</span></td>
            <td>{{ b.total }} DH</td>
            <td>{{ new Date(b.date_creation).toLocaleDateString("fr-FR") }}</td>
            <td v-if="peutModifier" @click.stop>
              <button v-if="b.statut === 'BROUILLON'" @click="action(b, 'envoyer')">Envoyer</button>
              <button v-if="b.statut === 'ENVOYEE'" class="principal" @click="receptionner(b)">Réceptionner</button>
              <button v-if="b.statut === 'RECUE'" @click="telechargerBonLivraison(b)">📄 Bon de livraison</button>
              <button v-if="['BROUILLON', 'ENVOYEE'].includes(b.statut)" @click="action(b, 'annuler')">Annuler</button>
              <button v-if="b.statut === 'BROUILLON'" @click="supprimer(b)">🗑️</button>
            </td>
          </tr>
          <tr v-if="ouvert === b.id">
            <td :colspan="peutModifier ? 7 : 6" class="detail">
              <div v-for="l in b.lignes" :key="l.id">
                {{ l.produit_nom }} — {{ l.quantite }} × {{ l.prix_unitaire }} DH = <b>{{ l.montant }} DH</b>
              </div>
              <div v-if="b.date_reception" class="reception">
                Réceptionné le {{ new Date(b.date_reception).toLocaleString("fr-FR") }}
              </div>
            </td>
          </tr>
        </template>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.page { padding: 24px; }
.carte { border: 1px solid #ddd; border-radius: 8px; padding: 16px; margin-bottom: 24px; }
.ligne { display: flex; gap: 12px; align-items: end; margin-bottom: 12px; flex-wrap: wrap; }
label { display: flex; flex-direction: column; font-size: 13px; gap: 4px; }
select, input { padding: 6px; border: 1px solid #ccc; border-radius: 4px; min-width: 200px; }
button { padding: 6px 12px; margin-right: 6px; cursor: pointer; }
.principal { background: #2e7d32; color: white; border: none; border-radius: 4px; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
th { background: #f0f4f0; }
.cliquable { cursor: pointer; }
.detail { background: #fafafa; font-size: 14px; }
.statut { padding: 2px 8px; border-radius: 10px; font-size: 12px; }
.BROUILLON { background: #eee; }
.ENVOYEE { background: #e3f2fd; color: #1565c0; }
.RECUE { background: #e8f5e9; color: #2e7d32; }
.ANNULEE { background: #ffebee; color: #c62828; }
.error { color: #c62828; }
.alertes { border-color: #e57373; background: #fff5f5; }
.alertes table { background: white; }
.badge-alerte { font-size: 12px; }
</style>
