<script setup>
import { getUser } from "../api";

const user = getUser();

function logout() {
  localStorage.clear();
  window.location.href = "/login";
}
</script>

<template>
  <div style="padding: 24px">
    <h1>Bienvenue {{ user?.username }}</h1>
    <p>Rôle : {{ user?.role }}</p>
    <button @click="logout">Se déconnecter</button>
  </div>
</template>