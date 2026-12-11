from rest_framework.test import APITestCase
from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot, Fournisseur
from users.models import User
from .models import BonCommande
from stocks.models import MouvementStock, Stock


class BonCommandeTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user("admin", password="x", role="ADMIN")
        self.fournisseur = Fournisseur.objects.create(nom="CâbleMaroc")
        self.entrepot = Entrepot.objects.create(code="ENT-01", nom="Meknès")
        cat = Categorie.objects.create(nom="Câbles")
        self.produit = Produit.objects.create(reference="P1", nom="Palette de câbles", categorie=cat,
                                              fournisseur=self.fournisseur, prix_unitaire=120)
        self.client.force_authenticate(self.admin)

    def creer_bon(self, lignes=None):
        return self.client.post("/api/commandes/", {
            "fournisseur": self.fournisseur.id,
            "entrepot": self.entrepot.id,
            "lignes": lignes if lignes is not None else [{"produit": self.produit.id, "quantite": 10}],
        }, format="json")

    def test_creation_avec_prix_par_defaut(self):
        r = self.creer_bon()
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.data["numero"].startswith("BC-"))
        self.assertEqual(r.data["statut"], "BROUILLON")
        self.assertEqual(r.data["total"], "1200.00")

    def test_bon_sans_ligne_refuse(self):
        self.assertEqual(self.creer_bon(lignes=[]).status_code, 400)

    def test_envoyer_une_seule_fois(self):
        bon_id = self.creer_bon().data["id"]
        r = self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        self.assertEqual(r.data["statut"], "ENVOYEE")
        self.assertEqual(self.client.post(f"/api/commandes/{bon_id}/envoyer/").status_code, 400)

    def test_suppression_interdite_si_envoye(self):
        bon_id = self.creer_bon().data["id"]
        self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        self.assertEqual(self.client.delete(f"/api/commandes/{bon_id}/").status_code, 400)
        self.assertTrue(BonCommande.objects.filter(id=bon_id).exists())

    def test_responsable_lecture_seule(self):
        resp = User.objects.create_user("resp", password="x", role="RESPONSABLE")
        self.client.force_authenticate(resp)
        self.assertEqual(self.client.get("/api/commandes/").status_code, 200)
        self.assertEqual(self.creer_bon().status_code, 403)
    def test_reception_augmente_le_stock(self):
        bon_id = self.creer_bon().data["id"]
        self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        r = self.client.post(f"/api/commandes/{bon_id}/receptionner/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["statut"], "RECUE")
        stock = Stock.objects.get(produit=self.produit, entrepot=self.entrepot)
        self.assertEqual(stock.quantite, 10)
        self.assertEqual(MouvementStock.objects.filter(type_mouvement="ENTREE").count(), 1)

    def test_reception_brouillon_refusee(self):
        bon_id = self.creer_bon().data["id"]
        self.assertEqual(self.client.post(f"/api/commandes/{bon_id}/receptionner/").status_code, 400)
        self.assertFalse(Stock.objects.exists())

    def test_double_reception_refusee(self):
        bon_id = self.creer_bon().data["id"]
        self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        self.client.post(f"/api/commandes/{bon_id}/receptionner/")
        self.assertEqual(self.client.post(f"/api/commandes/{bon_id}/receptionner/").status_code, 400)
        self.assertEqual(Stock.objects.get(produit=self.produit).quantite, 10)