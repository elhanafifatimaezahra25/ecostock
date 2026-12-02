<script setup>
import { ref, onMounted } from "vue";
import api, { getUser } from "../api";

const props = defineProps({ title: String, endpoint: String, fields: Array });
const items = ref([]);
const form = ref({});
const editingId = ref(null);
const error = ref("");
const isAdmin = getUser()?.role === "ADMIN";

function emptyForm() {
  const f = {};
  props.fields.forEach((x) => (f[x.key] = x.type === "checkbox" ? true : x.default ?? ""));
  return f;
}
async function load() {
  const { data } = await api.get(props.endpoint);
  items.value = data;
}
function edit(item) {
  editingId.value = item.id;
  form.value = { ...item };
}
function cancel() {
  editingId.value = null;
  form.value = emptyForm();
  error.value = "";
}
async function save() {
  error.value = "";
  try {
    if (editingId.value) await api.put(`${props.endpoint}${editingId.value}/`, form.value);
    else await api.post(props.endpoint, form.value);
    cancel();
    load();
  } catch (e) {
    error.value = JSON.stringify(e.response?.data ?? "Erreur");
  }
}
async function remove(item) {
  if (!confirm("Supprimer cet élément ?")) return;
  await api.delete(`${props.endpoint}${item.id}/`);
  load();
}
onMounted(() => {
  form.value = emptyForm();
  load();
});
</script>

<template>
  <div class="page">
    <h2>{{ title }}</h2>

    <form v-if="isAdmin" class="form" @submit.prevent="save">
      <label v-for="f in fields" :key="f.key">
        {{ f.label }}
        <input v-if="f.type === 'checkbox'" type="checkbox" v-model="form[f.key]" />
        <input v-else :type="f.type || 'text'" v-model="form[f.key]" :required="f.required" />
      </label>
      <button type="submit">{{ editingId ? "Modifier" : "Ajouter" }}</button>
      <button v-if="editingId" type="button" @click="cancel">Annuler</button>
      <p v-if="error" class="error">{{ error }}</p>
    </form>

    <table>
      <thead>
        <tr>
          <th v-for="f in fields" :key="f.key">{{ f.label }}</th>
          <th v-if="isAdmin">Actions</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="item in items" :key="item.id">
          <td v-for="f in fields" :key="f.key">
            {{ f.type === "checkbox" ? (item[f.key] ? "✔" : "✘") : item[f.key] }}
          </td>
          <td v-if="isAdmin">
            <button @click="edit(item)">✏️</button>
            <button @click="remove(item)">🗑️</button>
          </td>
        </tr>
      </tbody>
    </table>
  </div>
</template>

<style scoped>
.page { padding: 24px; }
.form { display: flex; flex-wrap: wrap; gap: 12px; align-items: end; margin-bottom: 20px; }
.form label { display: flex; flex-direction: column; font-size: 13px; gap: 4px; }
.form input { padding: 6px; border: 1px solid #ccc; border-radius: 4px; }
button { padding: 6px 12px; cursor: pointer; }
table { border-collapse: collapse; width: 100%; }
th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
th { background: #f0f4f0; }
.error { color: #c62828; width: 100%; }
</style>