<script setup>
import { ref, computed, onMounted } from "vue";
import api, { getUser } from "../api";

const stocks = ref([]);
const mouvements = ref([]);
const alertes = ref([]);
const produits = ref([]);
const entrepots = ref([]);
const erreur = ref("");
const succes = ref("");

const filtreEntrepot = ref("");
const filtreType = ref("");

const vide = () => ({ produit: "", entrepot: "", type_mouvement: "ENTREE", quantite: 1, remarque: "" });
const form = ref(vide());

const videTransfert = () => ({ produit: "", entrepot_source: "", entrepot_destination: "", quantite: 1, remarque: "" });
const formTransfert = ref(videTransfert());
const entrepotsActifs = computed(() => entrepots.value.filter((e) => e.actif !== false));

const role = getUser()?.role;
const peutEcrire = computed(() => role === "ADMIN" || role === "GESTIONNAIRE");

const liste = (res) => res.data.results ?? res.data;

function messageErreur(e) {
  const d = e.response?.data;
  if (!d) return "Erreur reseau.";
  return Object.entries(d).map(([champ, msg]) => `${champ} : ${[].concat(msg).join(", ")}`).join(" | ");
}

async function chargerReferences() {
  try {
    const [p, e] = await Promise.all([api.get("/produits/"), api.get("/entrepots/")]);
    produits.value = liste(p);
    entrepots.value = liste(e);
  } catch {
    erreur.value = "Impossible de charger les produits et les entrepots.";
  }
}

async function chargerDonnees() {
  try {
    const params = {};
    if (filtreEntrepot.value) params.entrepot = filtreEntrepot.value;
    const paramsMouvements = { ...params };
    if (filtreType.value) paramsMouvements.type = filtreType.value;
    const [s, m] = await Promise.all([
      api.get("/stocks/", { params }),
      api.get("/mouvements/", { params: paramsMouvements }),
    ]);
    stocks.value = liste(s);
    mouvements.value = liste(m);
  } catch {
    erreur.value = "Impossible de charger les stocks.";
  }
}

async function enregistrer() {
  erreur.value = "";
  succes.value = "";
  try {
    await api.post("/mouvements/", { ...form.value, quantite: Number(form.value.quantite) });
    succes.value = form.value.type_mouvement === "ENTREE" ? "Entree enregistree." : "Sortie enregistree.";
    form.value = { ...form.value, quantite: 1, remarque: "" };
    await chargerDonnees();
    rechargerAlertesApresMouvement();
  } catch (e) {
    erreur.value = messageErreur(e);
  }
}

async function chargerAlertes() {
  try {
    const res = await api.get("/alertes/", { params: { statut: "ACTIVE" } });
    alertes.value = liste(res);
  } catch {
    // le bandeau est secondaire : on n'affiche pas d'erreur bloquante
  }
}

// La verification se fait en tache de fond (Celery) : on attend un peu avant de relire
function rechargerAlertesApresMouvement() {
  setTimeout(chargerAlertes, 1500);
}

async function enregistrerTransfert() {
  erreur.value = "";
  succes.value = "";
  try {
    await api.post("/transferts/", { ...formTransfert.value, quantite: Number(formTransfert.value.quantite) });
    succes.value = "Transfert effectue.";
    formTransfert.value = videTransfert();
    await chargerDonnees();
    rechargerAlertesApresMouvement();
  } catch (e) {
    erreur.value = messageErreur(e);
  }
}

const formatDate = (iso) => new Date(iso).toLocaleString("fr-FR");

onMounted(async () => {
  await chargerReferences();
  await chargerDonnees();
  await chargerAlertes();
});
</script>

<template>
  <div class="page">
    <h1>Stocks</h1>
    <p v-if="erreur" class="erreur">{{ erreur }}</p>
    <p v-if="succes" class="succes">{{ succes }}</p>

    <section v-if="alertes.length" class="bloc alertes">
      <h2>Alertes de stock ({{ alertes.length }})</h2>
      <p class="bandeau">
        {{ alertes.length }} produit(s) sous le seuil minimum.
      </p>
      <table>
        <thead>
          <tr><th>Produit</th><th>Entrepot</th><th>Quantite</th><th>Seuil</th><th>Depuis</th></tr>
        </thead>
        <tbody>
          <tr v-for="a in alertes" :key="a.id">
            <td>{{ a.produit_reference }} - {{ a.produit_nom }}</td>
            <td>{{ a.entrepot_nom }}</td>
            <td>{{ a.quantite_declenchement }}</td>
            <td>{{ a.seuil }}</td>
            <td>{{ formatDate(a.date_creation) }}</td>
          </tr>
        </tbody>
      </table>
    </section>

    <section v-if="peutEcrire" class="bloc">
      <h2>Enregistrer un mouvement</h2>
      <form @submit.prevent="enregistrer" class="grille">
        <select v-model="form.produit" required>
          <option value="" disabled>Produit</option>
          <option v-for="p in produits" :key="p.id" :value="p.id">{{ p.reference }} - {{ p.nom }}</option>
        </select>
        <select v-model="form.entrepot" required>
          <option value="" disabled>Entrepot</option>
          <option v-for="e in entrepots" :key="e.id" :value="e.id">{{ e.code }} - {{ e.nom }}</option>
        </select>
        <select v-model="form.type_mouvement" required>
          <option value="ENTREE">Entree</option>
          <option value="SORTIE">Sortie</option>
        </select>
        <input v-model="form.quantite" type="number" min="1" step="1" placeholder="Quantite" required />
        <input v-model="form.remarque" placeholder="Remarque (facultatif)" maxlength="255" />
        <div><button type="submit">Enregistrer</button></div>
      </form>
    </section>

        <section v-if="peutEcrire" class="bloc">
      <h2>Transferer du stock entre entrepots</h2>
      <form @submit.prevent="enregistrerTransfert" class="grille">
        <select v-model="formTransfert.produit" required>
          <option value="" disabled>Produit</option>
          <option v-for="p in produits" :key="p.id" :value="p.id">{{ p.reference }} - {{ p.nom }}</option>
        </select>
        <select v-model="formTransfert.entrepot_source" required>
          <option value="" disabled>Entrepot source</option>
          <option v-for="e in entrepots" :key="e.id" :value="e.id">{{ e.code }} - {{ e.nom }}</option>
        </select>
        <select v-model="formTransfert.entrepot_destination" required>
          <option value="" disabled>Entrepot destination</option>
          <option v-for="e in entrepotsActifs" :key="e.id" :value="e.id">{{ e.code }} - {{ e.nom }}</option>
        </select>
        <input v-model="formTransfert.quantite" type="number" min="1" step="1" placeholder="Quantite" required />
        <input v-model="formTransfert.remarque" placeholder="Remarque (facultatif)" maxlength="255" />
        <div><button type="submit">Transferer</button></div>
      </form>
    </section>

    <section class="bloc">
      <label class="filtre">
        Entrepot
        <select v-model="filtreEntrepot" @change="chargerDonnees">
          <option value="">Tous</option>
          <option v-for="e in entrepots" :key="e.id" :value="e.id">{{ e.code }} - {{ e.nom }}</option>
        </select>
      </label>
    </section>

    <h2>Inventaire</h2>
    <table>
      <thead>
        <tr><th>Reference</th><th>Produit</th><th>Entrepot</th><th>Quantite</th><th>Seuil minimum</th></tr>
      </thead>
      <tbody>
        <tr v-for="s in stocks" :key="s.id">
          <td>{{ s.produit_reference }}</td>
          <td>{{ s.produit_nom }}</td>
          <td>{{ s.entrepot_nom }}</td>
          <td>{{ s.quantite }}</td>
          <td>{{ s.seuil_minimum }}</td>
        </tr>
        <tr v-if="!stocks.length"><td colspan="5">Aucun stock.</td></tr>
      </tbody>
    </table>

    <h2>Historique des mouvements</h2>
    <label class="filtre">
      Type
      <select v-model="filtreType" @change="chargerDonnees">
        <option value="">Tous</option>
        <option value="ENTREE">Entrees</option>
        <option value="SORTIE">Sorties</option>
      </select>
    </label>
    <table>
      <thead>
          <tr><th>Date</th><th>Type</th><th>Produit</th><th>Entrepot</th><th>Quantite</th><th>Transfert</th><th>Remarque</th></tr>
      </thead>
      <tbody>
        <tr v-for="m in mouvements" :key="m.id">
          <td>{{ formatDate(m.date_mouvement) }}</td>
          <td>{{ m.type_mouvement === "ENTREE" ? "Entree" : "Sortie" }}</td>
          <td>{{ m.produit_nom }}</td>
          <td>{{ m.entrepot_nom }}</td>
          <td>{{ m.quantite }}</td>
          <td>{{ m.transfert ? "#" + m.transfert : "" }}</td>
          <td>{{ m.remarque }}</td>
        </tr>
        <tr v-if="!mouvements.length"><td colspan="6">Aucun mouvement.</td></tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.page { max-width: 900px; margin: 2rem auto; padding: 0 1rem; }
.bloc { margin-bottom: 1.5rem; }
.grille { display: grid; grid-template-columns: repeat(3, 1fr); gap: .5rem; margin-bottom: .75rem; }
.filtre { display: flex; align-items: center; gap: .5rem; margin-bottom: .75rem; }
table { width: 100%; border-collapse: collapse; margin-bottom: 1.5rem; }
th, td { border-bottom: 1px solid #ddd; padding: .5rem; text-align: left; }
.erreur { color: #b00020; }
.succes { color: #2e7d32; }
button { margin-right: .4rem; }
.alertes { border: 1px solid #b00020; border-radius: 6px; padding: .75rem 1rem; background: #fdecea; }
.bandeau { color: #b00020; font-weight: 600; margin-bottom: .5rem; }
</style>