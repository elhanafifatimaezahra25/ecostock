from decimal import Decimal
from io import BytesIO

from django.contrib.auth import get_user_model
from django.test import TestCase
from openpyxl import load_workbook
from rest_framework.test import APIClient

from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot

from .models import Stock

URL = "/api/valorisation/export/"
TYPE_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def dec(valeur):
    return Decimal(str(valeur))


class ExportValorisationTests(TestCase):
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

    def _classeur(self, params=None):
        reponse = self.client.get(URL, params or {})
        self.assertEqual(reponse.status_code, 200)
        return load_workbook(BytesIO(reponse.content))

    def _total(self, feuille, colonne):
        for ligne in feuille.iter_rows(values_only=True):
            if ligne[0] == "TOTAL":
                return dec(ligne[colonne])
        self.fail("Ligne TOTAL introuvable")

    def test_reponse_est_un_fichier_xlsx(self):
        reponse = self.client.get(URL)
        self.assertEqual(reponse.status_code, 200)
        self.assertEqual(reponse["Content-Type"], TYPE_XLSX)
        self.assertIn("attachment", reponse["Content-Disposition"])
        self.assertIn("valorisation_stock.xlsx", reponse["Content-Disposition"])

    def test_deux_feuilles(self):
        wb = self._classeur()
        self.assertEqual(wb.sheetnames, ["Synthèse", "Détail"])

    def test_synthese_total_et_entrepots(self):
        ws = self._classeur()["Synthèse"]
        self.assertEqual(self._total(ws, 1), Decimal("580"))
        valeurs = {
            l[0]: dec(l[1])
            for l in ws.iter_rows(min_row=4, values_only=True)
            if l[0] and l[0] != "TOTAL"
        }
        self.assertEqual(valeurs["Entrepot 1"], Decimal("500"))
        self.assertEqual(valeurs["Entrepot 2"], Decimal("80"))

    def test_detail_lignes_et_total(self):
        ws = self._classeur()["Détail"]
        lignes = [
            l for l in ws.iter_rows(min_row=2, values_only=True)
            if l[0] and l[0] != "TOTAL"
        ]
        self.assertEqual(len(lignes), 2)
        p1 = next(l for l in lignes if l[1] == "P-001")
        self.assertEqual(p1[3], 10)
        self.assertEqual(dec(p1[5]), Decimal("500"))
        self.assertEqual(self._total(ws, 5), Decimal("580"))

    def test_filtre_par_entrepot(self):
        wb = self._classeur({"entrepot": self.e1.pk})
        self.assertEqual(self._total(wb["Synthèse"], 1), Decimal("500"))
        lignes = [
            l for l in wb["Détail"].iter_rows(min_row=2, values_only=True)
            if l[0] and l[0] != "TOTAL"
        ]
        self.assertEqual(len(lignes), 1)
        self.assertEqual(lignes[0][1], "P-001")

    def test_filtre_par_categorie(self):
        wb = self._classeur({"categorie": self.autre_categorie.pk})
        self.assertEqual(self._total(wb["Synthèse"], 1), Decimal("80"))
        lignes = [
            l for l in wb["Détail"].iter_rows(min_row=2, values_only=True)
            if l[0] and l[0] != "TOTAL"
        ]
        self.assertEqual(len(lignes), 1)
        self.assertEqual(lignes[0][1], "P-002")

    def test_non_authentifie_refuse(self):
        client = APIClient()
        reponse = client.get(URL)
        self.assertIn(reponse.status_code, (401, 403))