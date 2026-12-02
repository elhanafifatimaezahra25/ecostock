import { createRouter, createWebHistory } from "vue-router";
import LoginView from "./views/LoginView.vue";
import HomeView from "./views/HomeView.vue";
import { getUser } from "./api";

const routes = [
  { path: "/login", component: LoginView, meta: { public: true } },
  { path: "/", component: HomeView },
];

const router = createRouter({ history: createWebHistory(), routes });

router.beforeEach((to) => {
  if (!to.meta.public && !getUser()) return "/login";
});

export default router;