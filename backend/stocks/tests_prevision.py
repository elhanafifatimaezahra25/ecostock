from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot

from .models import MouvementStock, Stock
from .prevision import calculer_previsions


class PrevisionTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username="prev", password="Test12345!")
        self.client.force_authenticate(self.user)
        self.categorie = Categorie.objects.create(nom="Cat")
        self.ent1 = Entrepot.objects.create(nom="E1", code="PRV-E1")
        self.ent2 = Entrepot.objects.create(nom="E2", code="PRV-E2")
        self.produit = Produit.objects.create(
            reference="PRV-1", nom="Produit", categorie=self.categorie, prix_unitaire=10
        )

    def _stock(self, entrepot, quantite):
        Stock.objects.create(produit=self.produit, entrepot=entrepot, quantite=quantite)

    def _sortie(self, entrepot, quantite, transfert=None):
        return MouvementStock.objects.create(
            produit=self.produit,
            entrepot=entrepot,
            type_mouvement=MouvementStock.SORTIE,
            quantite=quantite,
            transfert=transfert,
        )

    def _resultat(self, **kwargs):
        liste = calculer_previsions(**kwargs)
        return next(r for r in liste if r["produit_id"] == self.produit.id)

    def test_aucun_mouvement(self):
        self._stock(self.ent1, 50)
        r = self._resultat()
        self.assertEqual(r["consommation_moyenne"], 0)
        self.assertIsNone(r["jours_couverture"])
        self.assertFalse(r["rupture_probable"])

    def test_moyenne_correcte(self):
        self._stock(self.ent1, 44)
        self._sortie(self.ent1, 14)
        r = self._resultat()
        self.assertEqual(r["consommation_moyenne"], 2)
        self.assertEqual(r["quantite_prevue"], 14)
        self.assertEqual(r["jours_couverture"], 22)

    def test_fenetre_exclut_anciennes_sorties(self):
        from datetime import timedelta
        from django.utils import timezone

        self._stock(self.ent1, 50)
        ancien = self._sortie(self.ent1, 70)
        MouvementStock.objects.filter(pk=ancien.pk).update(
            date_mouvement=timezone.now() - timedelta(days=30)
        )
        r = self._resultat(fenetre=7)
        self.assertEqual(r["consommation_moyenne"], 0)

    def test_rupture_probable(self):
        self._stock(self.ent1, 10)
        self._sortie(self.ent1, 21)  # 3 par jour, couverture 3,3 jours
        r = self._resultat(fenetre=7, horizon=7)
        self.assertTrue(r["rupture_probable"])

    def test_filtre_entrepot(self):
        self._stock(self.ent1, 20)
        self._stock(self.ent2, 30)
        self._sortie(self.ent1, 7)
        self._sortie(self.ent2, 14)
        r1 = self._resultat(entrepot_id=self.ent1.id)
        self.assertEqual(r1["stock_actuel"], 20)
        self.assertEqual(r1["consommation_moyenne"], 1)
        r2 = self._resultat(entrepot_id=self.ent2.id)
        self.assertEqual(r2["stock_actuel"], 30)
        self.assertEqual(r2["consommation_moyenne"], 2)

    def test_api_authentification_requise(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/previsions/").status_code, 401)

    def test_api_parametre_invalide(self):
        r = self.client.get("/api/previsions/?fenetre=abc")
        self.assertEqual(r.status_code, 400)
        r = self.client.get("/api/previsions/?horizon=0")
        self.assertEqual(r.status_code, 400)

    def test_api_ok(self):
        self._stock(self.ent1, 44)
        self._sortie(self.ent1, 14)
        r = self.client.get("/api/previsions/")
        self.assertEqual(r.status_code, 200)
        ligne = next(x for x in r.json() if x["produit_id"] == self.produit.id)
        self.assertEqual(ligne["jours_couverture"], 22)