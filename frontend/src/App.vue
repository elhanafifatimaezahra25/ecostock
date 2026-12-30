<script setup>
import { computed } from "vue";
import { useRoute } from "vue-router";
import { getUser } from "./api";

const route = useRoute();
const user = computed(() => (route.path ? getUser() : null));

function logout() {
  localStorage.clear();
  window.location.href = "/login";
}
</script>

<template>
    <nav v-if="route.path !== '/login'">
    <strong>EcoStock</strong>
    <router-link to="/">Accueil</router-link>
    <router-link to="/entrepots">Entrepôts</router-link>
    <router-link to="/fournisseurs">Fournisseurs</router-link>
    <router-link to="/produits">Produits</router-link>
    <router-link to="/stocks">Stocks</router-link>
    <router-link to="/commandes">Commandes</router-link>
    <router-link to="/valorisation">Valorisation</router-link>
    <router-link to="/previsions">Prévisions</router-link>
    <router-link to="/rotation">Rotation</router-link>
    <span class="spacer"></span>
    <span>{{ user?.username }} ({{ user?.role }})</span>
    <button @click="logout">Déconnexion</button>
  </nav>
  <router-view />
</template>

<style>
body { margin: 0; font-family: system-ui, sans-serif; }
nav { display: flex; gap: 16px; align-items: center; padding: 12px 24px; background: #2e7d32; color: white; }
nav a { color: white; text-decoration: none; }
nav a.router-link-exact-active { text-decoration: underline; }
.spacer { flex: 1; }
</style>