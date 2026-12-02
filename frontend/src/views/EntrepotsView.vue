<script setup>
import CrudPage from "../components/CrudPage.vue";
const fields = [
  { key: "code", label: "Code", required: true },
  { key: "nom", label: "Nom", required: true },
  { key: "adresse", label: "Adresse" },
  { key: "ville", label: "Ville" },
  { key: "actif", label: "Actif", type: "checkbox" },
];
</script>

<template>
  <CrudPage title="Entrepôts" endpoint="/entrepots/" :fields="fields" />
</template>