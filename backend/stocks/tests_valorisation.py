from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot

from .models import Stock

URL = "/api/valorisation/"


def dec(valeur):
    return Decimal(str(valeur))


class ValorisationTests(TestCase):
    def setUp(self):
        self.categorie = Categorie.objects.create(nom="Cat A")
        self.autre_categorie = Categorie.objects.create(nom="Cat B")
        self.p1 = Produit.objects.create(
            reference="P-001", nom="Produit 1", categorie=self.categorie,
            prix_unitaire="50.00",
        )
        self.p2 = Produit.objects.create(
            reference="P-002", nom="Produit 2", categorie=self.autre_categorie,
            prix_unitaire="20.00",
        )
        self.e1 = Entrepot.objects.create(code="E1", nom="Entrepot 1")
        self.e2 = Entrepot.objects.create(code="E2", nom="Entrepot 2")
        Stock.objects.create(produit=self.p1, entrepot=self.e1, quantite=10)  # 500
        Stock.objects.create(produit=self.p2, entrepot=self.e2, quantite=4)   # 80

        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            username="testeur", password="motdepasse123"
        )
        self.client.force_authenticate(self.user)

    def test_total_et_par_entrepot(self):
        data = self.client.get(URL).json()
        self.assertEqual(dec(data["total"]), Decimal("580"))
        valeurs = {e["entrepot"]: dec(e["valeur"]) for e in data["par_entrepot"]}
        self.assertEqual(valeurs["Entrepot 1"], Decimal("500"))
        self.assertEqual(valeurs["Entrepot 2"], Decimal("80"))

    def test_detail_par_produit(self):
        data = self.client.get(URL).json()
        self.assertEqual(len(data["detail"]), 2)
        ligne = next(l for l in data["detail"] if l["reference"] == "P-001")
        self.assertEqual(ligne["quantite"], 10)
        self.assertEqual(dec(ligne["valeur"]), Decimal("500"))

    def test_filtre_par_entrepot(self):
        data = self.client.get(URL, {"entrepot": self.e1.pk}).json()
        self.assertEqual(dec(data["total"]), Decimal("500"))
        self.assertEqual(len(data["par_entrepot"]), 1)

    def test_filtre_par_categorie(self):
        data = self.client.get(URL, {"categorie": self.autre_categorie.pk}).json()
        self.assertEqual(dec(data["total"]), Decimal("80"))

    def test_stock_vide_vaut_zero(self):
        Stock.objects.all().delete()
        data = self.client.get(URL).json()
        self.assertEqual(dec(data["total"]), Decimal("0"))
        self.assertEqual(data["detail"], [])

    def test_acces_refuse_sans_connexion(self):
        reponse = APIClient().get(URL)
        self.assertEqual(reponse.status_code, 401)