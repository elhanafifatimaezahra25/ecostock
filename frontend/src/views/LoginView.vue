<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import api from "../api";

const router = useRouter();
const username = ref("");
const password = ref("");
const error = ref("");

async function login() {
  error.value = "";
  try {
    const { data } = await api.post("/auth/login/", {
      username: username.value,
      password: password.value,
    });
    localStorage.setItem("access", data.access);
    localStorage.setItem("refresh", data.refresh);
    router.push("/");
  } catch {
    error.value = "Identifiants incorrects";
  }
}
</script>

<template>
  <div class="login">
    <h1>EcoStock</h1>
    <form @submit.prevent="login">
      <input v-model="username" placeholder="Nom d'utilisateur" required />
      <input v-model="password" type="password" placeholder="Mot de passe" required />
      <button type="submit">Se connecter</button>
      <p v-if="error" class="error">{{ error }}</p>
    </form>
  </div>
</template>

<style scoped>
.login { max-width: 320px; margin: 120px auto; text-align: center; }
form { display: flex; flex-direction: column; gap: 12px; }
input { padding: 10px; border: 1px solid #ccc; border-radius: 6px; }
button { padding: 10px; background: #2e7d32; color: white; border: none; border-radius: 6px; cursor: pointer; }
.error { color: #c62828; }
</style>