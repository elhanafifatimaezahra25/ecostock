import EntrepotsView from "./views/EntrepotsView.vue";
import FournisseursView from "./views/FournisseursView.vue";
import { createRouter, createWebHistory } from "vue-router";
import LoginView from "./views/LoginView.vue";
import HomeView from "./views/HomeView.vue";
import { getUser } from "./api";
import ProduitsView from "./views/ProduitsView.vue";
import StocksView from "./views/StocksView.vue";
import CommandesView from "./views/CommandesView.vue";
import ValorisationView from "./views/ValorisationView.vue";
import PrevisionView from "./views/PrevisionView.vue";
import RotationView from "./views/RotationView.vue";

const routes = [
  { path: "/login", component: LoginView, meta: { public: true } },
  { path: "/", component: HomeView },
  { path: "/entrepots", component: EntrepotsView },
  { path: "/fournisseurs", component: FournisseursView },
  { path: "/produits", component: ProduitsView },
  { path: "/stocks", component: StocksView },
  { path: "/commandes", component: CommandesView },
  { path: "/valorisation", component: ValorisationView },
  { path: "/previsions", name: "previsions", component: PrevisionView },
  { path: "/rotation", component: RotationView },
];

const router = createRouter({ history: createWebHistory(), routes });

router.beforeEach((to) => {
  if (!to.meta.public && !getUser()) return "/login";
});

export default router;