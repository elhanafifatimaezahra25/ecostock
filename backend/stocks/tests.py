from django.test import TestCase
from django.core.exceptions import ValidationError
from django.test import TestCase

from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot

from .models import MouvementStock, Stock
from .services import enregistrer_mouvement


class EnregistrerMouvementTests(TestCase):
    def setUp(self):
        categorie = Categorie.objects.create(nom="Test")
        self.produit = Produit.objects.create(
            reference="P-001", nom="Produit test", categorie=categorie, prix_unitaire="10.00",
        )
        self.entrepot = Entrepot.objects.create(code="E1", nom="Entrepot 1")
        self.autre_entrepot = Entrepot.objects.create(code="E2", nom="Entrepot 2")

    def mouvement(self, type_mouvement, quantite, entrepot=None):
        return enregistrer_mouvement(
            produit=self.produit,
            entrepot=entrepot or self.entrepot,
            type_mouvement=type_mouvement,
            quantite=quantite,
        )

    def niveau(self, entrepot=None):
        return Stock.objects.get(produit=self.produit, entrepot=entrepot or self.entrepot).quantite

    def test_entree_cree_le_stock(self):
        self.mouvement(MouvementStock.ENTREE, 10)
        self.assertEqual(self.niveau(), 10)
        self.assertEqual(MouvementStock.objects.count(), 1)

    def test_entrees_cumulees(self):
        self.mouvement(MouvementStock.ENTREE, 10)
        self.mouvement(MouvementStock.ENTREE, 5)
        self.assertEqual(self.niveau(), 15)
        self.assertEqual(MouvementStock.objects.count(), 2)

    def test_sortie_valide(self):
        self.mouvement(MouvementStock.ENTREE, 10)
        self.mouvement(MouvementStock.SORTIE, 4)
        self.assertEqual(self.niveau(), 6)

    def test_sortie_egale_au_stock_donne_zero(self):
        self.mouvement(MouvementStock.ENTREE, 10)
        self.mouvement(MouvementStock.SORTIE, 10)
        self.assertEqual(self.niveau(), 0)

    def test_sortie_superieure_au_stock_refusee(self):
        self.mouvement(MouvementStock.ENTREE, 5)
        with self.assertRaises(ValidationError):
            self.mouvement(MouvementStock.SORTIE, 6)
        self.assertEqual(self.niveau(), 5)
        self.assertEqual(MouvementStock.objects.count(), 1)

    def test_sortie_sans_stock_refusee(self):
        with self.assertRaises(ValidationError):
            self.mouvement(MouvementStock.SORTIE, 1)
        self.assertEqual(MouvementStock.objects.count(), 0)
        self.assertFalse(Stock.objects.exists())

    def test_quantite_nulle_ou_negative_refusee(self):
        for quantite in (0, -3):
            with self.assertRaises(ValidationError):
                self.mouvement(MouvementStock.ENTREE, quantite)
        self.assertEqual(MouvementStock.objects.count(), 0)

    def test_stock_independant_par_entrepot(self):
        self.mouvement(MouvementStock.ENTREE, 10, self.entrepot)
        self.mouvement(MouvementStock.ENTREE, 3, self.autre_entrepot)
        self.assertEqual(self.niveau(self.entrepot), 10)
        self.assertEqual(self.niveau(self.autre_entrepot), 3)
# Create your tests here.
