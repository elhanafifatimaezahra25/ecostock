from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot

from .models import MouvementStock, Stock, Transfert


class RotationTests(APITestCase):
    url = "/api/rotation/"

    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="testeur", password="motdepasse123"
        )
        self.client.force_authenticate(self.user)
        self.categorie = Categorie.objects.create(nom="Fournitures")
        self.produit = Produit.objects.create(
            reference="T-001",
            nom="Stylo",
            categorie=self.categorie,
            prix_unitaire=2,
        )
        self.entrepot = Entrepot.objects.create(code="T1")
        self.stock = Stock.objects.create(
            produit=self.produit, entrepot=self.entrepot, quantite=15
        )
        self.mouvement("ENTREE", 20, 10)
        self.mouvement("SORTIE", 5, 5)

    def mouvement(self, type_mouvement, quantite, il_y_a, transfert=None):
        m = MouvementStock.objects.create(
            produit=self.produit,
            entrepot=self.entrepot,
            type_mouvement=type_mouvement,
            quantite=quantite,
            utilisateur=self.user,
            transfert=transfert,
        )
        MouvementStock.objects.filter(pk=m.pk).update(
            date_mouvement=timezone.now() - timedelta(days=il_y_a)
        )

    def jour(self, decalage):
        return (timezone.localdate() + timedelta(days=decalage)).isoformat()

    def test_formule(self):
        ligne = self.client.get(self.url).data[0]
        self.assertEqual(ligne["stock_debut"], 0)
        self.assertEqual(ligne["stock_fin"], 15)
        self.assertEqual(ligne["sorties"], 5)
        self.assertEqual(ligne["rotation"], 0.67)
        self.assertEqual(ligne["couverture_jours"], 90.0)

    def test_transfert_exclu_des_sorties(self):
        destination = Entrepot.objects.create(code="T2")
        transfert = Transfert.objects.create(
            produit=self.produit,
            entrepot_source=self.entrepot,
            entrepot_destination=destination,
            quantite=5,
        )
        self.mouvement("SORTIE", 5, 2, transfert)
        self.stock.quantite = 10
        self.stock.save()
        ligne = self.client.get(self.url).data[0]
        self.assertEqual(ligne["sorties"], 5)
        self.assertEqual(ligne["stock_fin"], 10)
        self.assertEqual(ligne["rotation"], 1.0)

    def test_date_fin_passee(self):
        ligne = self.client.get(self.url, {"date_fin": self.jour(-7)}).data[0]
        self.assertEqual(ligne["stock_fin"], 20)
        self.assertEqual(ligne["sorties"], 0)
        self.assertIsNone(ligne["couverture_jours"])

    def test_stock_moyen_nul(self):
        MouvementStock.objects.all().delete()
        self.stock.quantite = 0
        self.stock.save()
        ligne = self.client.get(self.url).data[0]
        self.assertIsNone(ligne["rotation"])
        self.assertIsNone(ligne["couverture_jours"])

    def test_filtres(self):
        res = self.client.get(
            self.url,
            {"entrepot": self.entrepot.id, "categorie": self.categorie.id},
        )
        self.assertEqual(len(res.data), 1)
        res = self.client.get(self.url, {"entrepot": 9999})
        self.assertEqual(len(res.data), 0)

    def test_parametres_invalides(self):
        cas = [
            {"date_debut": "2026-02-30"},
            {"date_debut": self.jour(0), "date_fin": self.jour(-1)},
            {"date_fin": self.jour(1)},
            {"entrepot": "abc"},
        ]
        for params in cas:
            with self.subTest(params=params):
                self.assertEqual(self.client.get(self.url, params).status_code, 400)

    def test_authentification_requise(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get(self.url).status_code, 401)