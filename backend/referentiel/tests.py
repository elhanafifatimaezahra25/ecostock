"""Tests des entrepôts et fournisseurs : CRUD et droits par rôle (ECO-24)."""
from rest_framework.test import APITestCase

from users.models import User
from .models import Entrepot, Fournisseur


class ReferentielTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user("admin", password="x", role="ADMIN")
        self.gestionnaire = User.objects.create_user("gest", password="x", role="GESTIONNAIRE")
        self.responsable = User.objects.create_user("resp", password="x", role="RESPONSABLE")
        self.entrepot = Entrepot.objects.create(code="ENT-01", nom="Entrepôt Meknès")

    def test_non_connecte_refuse(self):
        self.assertEqual(self.client.get("/api/entrepots/").status_code, 401)
        self.assertEqual(self.client.get("/api/fournisseurs/").status_code, 401)

    def test_tous_les_roles_peuvent_lire(self):
        for user in (self.admin, self.gestionnaire, self.responsable):
            self.client.force_authenticate(user)
            r = self.client.get("/api/entrepots/")
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.data[0]["code"], "ENT-01")

    def test_admin_cree_modifie_supprime_un_entrepot(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post("/api/entrepots/", {"code": "ENT-02", "nom": "Entrepôt Fès"}, format="json")
        self.assertEqual(r.status_code, 201)
        id_ = r.data["id"]
        r = self.client.patch(f"/api/entrepots/{id_}/", {"ville": "Fès"}, format="json")
        self.assertEqual(r.data["ville"], "Fès")
        self.assertEqual(self.client.delete(f"/api/entrepots/{id_}/").status_code, 204)
        self.assertFalse(Entrepot.objects.filter(id=id_).exists())

    def test_gestionnaire_et_responsable_ne_peuvent_pas_ecrire(self):
        for user in (self.gestionnaire, self.responsable):
            self.client.force_authenticate(user)
            r = self.client.post("/api/entrepots/", {"code": "X", "nom": "X"}, format="json")
            self.assertEqual(r.status_code, 403)
            r = self.client.post("/api/fournisseurs/", {"nom": "X"}, format="json")
            self.assertEqual(r.status_code, 403)
            r = self.client.delete(f"/api/entrepots/{self.entrepot.id}/")
            self.assertEqual(r.status_code, 403)

    def test_code_entrepot_unique(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post("/api/entrepots/", {"code": "ENT-01", "nom": "Doublon"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_fournisseur_valeurs_par_defaut(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post("/api/fournisseurs/", {"nom": "CâbleMaroc"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["delai_livraison_jours"], 7)
        self.assertTrue(r.data["actif"])

    def test_email_fournisseur_invalide_refuse(self):
        self.client.force_authenticate(self.admin)
        r = self.client.post("/api/fournisseurs/", {"nom": "X", "email": "pas-un-email"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_affichage_texte(self):
        self.assertEqual(str(self.entrepot), "ENT-01 - Entrepôt Meknès")
        self.assertEqual(str(Fournisseur.objects.create(nom="CâbleMaroc")), "CâbleMaroc")
