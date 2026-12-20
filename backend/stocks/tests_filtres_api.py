from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot

from .models import Alerte, MouvementStock, Stock, Transfert
from .prevision import calculer_previsions
from .services import enregistrer_mouvement
from .test_api import lignes


class FiltresApiTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username="gest", password="x", role="GESTIONNAIRE")
        self.client.force_authenticate(self.user)

        categorie = Categorie.objects.create(nom="Test")
        self.p1 = Produit.objects.create(
            reference="P-001", nom="Produit 1", categorie=categorie,
            prix_unitaire="10.00", seuil_minimum=10)
        self.p2 = Produit.objects.create(
            reference="P-002", nom="Produit 2", categorie=categorie,
            prix_unitaire="5.00", seuil_minimum=10)
        self.e1 = Entrepot.objects.create(code="E1", nom="Entrepot 1")
        self.e2 = Entrepot.objects.create(code="E2", nom="Entrepot 2")

    # --- mouvements ---
    def test_mouvements_filtre_produit(self):
        enregistrer_mouvement(produit=self.p1, entrepot=self.e1,
                              type_mouvement=MouvementStock.ENTREE, quantite=5)
        enregistrer_mouvement(produit=self.p2, entrepot=self.e1,
                              type_mouvement=MouvementStock.ENTREE, quantite=5)
        r = self.client.get(f"/api/mouvements/?produit={self.p1.pk}")
        self.assertEqual(len(lignes(r)), 1)

    def test_mouvements_filtre_dates(self):
        enregistrer_mouvement(produit=self.p1, entrepot=self.e1,
                              type_mouvement=MouvementStock.ENTREE, quantite=5)
        r = self.client.get("/api/mouvements/?date_debut=2000-01-01&date_fin=2100-01-01")
        self.assertEqual(len(lignes(r)), 1)
        r = self.client.get("/api/mouvements/?date_fin=2000-01-01")
        self.assertEqual(len(lignes(r)), 0)
        r = self.client.get("/api/mouvements/?date_debut=2100-01-01")
        self.assertEqual(len(lignes(r)), 0)

    # --- stocks ---
    def test_stocks_filtre_produit(self):
        Stock.objects.create(produit=self.p1, entrepot=self.e1, quantite=3)
        Stock.objects.create(produit=self.p2, entrepot=self.e1, quantite=4)
        r = self.client.get(f"/api/stocks/?produit={self.p2.pk}")
        self.assertEqual(len(lignes(r)), 1)

    # --- transferts ---
    def test_transferts_filtre_produit(self):
        Transfert.objects.create(
            produit=self.p1, entrepot_source=self.e1,
            entrepot_destination=self.e2, quantite=1)
        r = self.client.get(f"/api/transferts/?produit={self.p1.pk}")
        self.assertEqual(len(lignes(r)), 1)
        r = self.client.get(f"/api/transferts/?produit={self.p2.pk}")
        self.assertEqual(len(lignes(r)), 0)

    # --- alertes ---
    def test_alertes_filtre_statut(self):
        Alerte.objects.create(
            produit=self.p1, entrepot=self.e1, quantite_declenchement=1,
            seuil=10, statut=Alerte.Statut.ACTIVE)
        Alerte.objects.create(
            produit=self.p1, entrepot=self.e1, quantite_declenchement=2,
            seuil=10, statut=Alerte.Statut.RESOLUE)
        self.assertEqual(len(lignes(self.client.get("/api/alertes/"))), 2)
        self.assertEqual(len(lignes(self.client.get("/api/alertes/?statut=active"))), 1)
        self.assertEqual(len(lignes(self.client.get("/api/alertes/?statut=resolue"))), 1)

    def test_alertes_non_authentifie(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/alertes/").status_code, 401)

    # --- __str__ ---
    def test_str_stock_et_alerte(self):
        stock = Stock.objects.create(produit=self.p1, entrepot=self.e1, quantite=3)
        alerte = Alerte.objects.create(
            produit=self.p1, entrepot=self.e1, quantite_declenchement=1, seuil=10)
        self.assertIn("3", str(stock))
        self.assertIn("ACTIVE", str(alerte))

    # --- prevision : exclusion des transferts ---
    def test_prevision_ignore_les_sorties_de_transfert(self):
        enregistrer_mouvement(produit=self.p1, entrepot=self.e1,
                              type_mouvement=MouvementStock.ENTREE, quantite=100)
        enregistrer_mouvement(produit=self.p1, entrepot=self.e1,
                              type_mouvement=MouvementStock.SORTIE, quantite=14)
        avant = calculer_previsions(fenetre=7, horizon=7)

        transfert = Transfert.objects.create(
            produit=self.p1, entrepot_source=self.e1,
            entrepot_destination=self.e2, quantite=50)
        MouvementStock.objects.create(
            produit=self.p1, entrepot=self.e1,
            type_mouvement=MouvementStock.SORTIE, quantite=50,
            transfert=transfert)
        apres = calculer_previsions(fenetre=7, horizon=7)

        self.assertEqual(
            avant[0]["consommation_moyenne"], apres[0]["consommation_moyenne"])