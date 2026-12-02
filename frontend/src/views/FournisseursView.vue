<script setup>
import CrudPage from "../components/CrudPage.vue";
const fields = [
  { key: "nom", label: "Nom", required: true },
  { key: "email", label: "Email", type: "email" },
  { key: "telephone", label: "Téléphone" },
  { key: "adresse", label: "Adresse" },
  { key: "delai_livraison_jours", label: "Délai (jours)", type: "number", default: 7 },
  { key: "actif", label: "Actif", type: "checkbox" },
];
</script>

<template>
  <CrudPage title="Fournisseurs" endpoint="/fournisseurs/" :fields="fields" />
</template>