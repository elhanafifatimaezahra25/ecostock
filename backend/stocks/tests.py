from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase

from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot

from .models import MouvementStock, Stock, Transfert
from .services import effectuer_transfert, enregistrer_mouvement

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

class EffectuerTransfertTests(TestCase):
    def setUp(self):
        categorie = Categorie.objects.create(nom="Test")
        self.produit = Produit.objects.create(
            reference="P-001", nom="Produit test", categorie=categorie, prix_unitaire="10.00",
        )
        self.source = Entrepot.objects.create(code="E1", nom="Entrepot 1")
        self.destination = Entrepot.objects.create(code="E2", nom="Entrepot 2")
        enregistrer_mouvement(
            produit=self.produit, entrepot=self.source,
            type_mouvement=MouvementStock.ENTREE, quantite=10,
        )

    def transfert(self, quantite, source=None, destination=None):
        return effectuer_transfert(
            produit=self.produit,
            entrepot_source=source or self.source,
            entrepot_destination=destination or self.destination,
            quantite=quantite,
        )

    def niveau(self, entrepot):
        stock = Stock.objects.filter(produit=self.produit, entrepot=entrepot).first()
        return stock.quantite if stock else 0

    def test_transfert_valide_deplace_le_stock(self):
        self.transfert(4)
        self.assertEqual(self.niveau(self.source), 6)
        self.assertEqual(self.niveau(self.destination), 4)

    def test_transfert_cree_deux_mouvements_lies(self):
        transfert = self.transfert(4)
        mouvements = transfert.mouvements.all()
        self.assertEqual(mouvements.count(), 2)
        sortie = mouvements.get(type_mouvement=MouvementStock.SORTIE)
        entree = mouvements.get(type_mouvement=MouvementStock.ENTREE)
        self.assertEqual(sortie.entrepot, self.source)
        self.assertEqual(entree.entrepot, self.destination)
        self.assertEqual(sortie.quantite, 4)
        self.assertEqual(entree.quantite, 4)

    def test_transfert_de_tout_le_stock(self):
        self.transfert(10)
        self.assertEqual(self.niveau(self.source), 0)
        self.assertEqual(self.niveau(self.destination), 10)

    def test_stock_source_insuffisant_refuse_et_rien_modifie(self):
        with self.assertRaises(ValidationError):
            self.transfert(11)
        self.assertEqual(self.niveau(self.source), 10)
        self.assertEqual(self.niveau(self.destination), 0)
        self.assertEqual(Transfert.objects.count(), 0)
        self.assertEqual(MouvementStock.objects.count(), 1)  # l'entree initiale du setUp

    def test_source_egale_destination_refusee(self):
        with self.assertRaises(ValidationError):
            self.transfert(4, destination=self.source)
        self.assertEqual(Transfert.objects.count(), 0)
        self.assertEqual(self.niveau(self.source), 10)

    def test_quantite_nulle_ou_negative_refusee(self):
        for quantite in (0, -3):
            with self.assertRaises(ValidationError):
                self.transfert(quantite)
        self.assertEqual(Transfert.objects.count(), 0)
        self.assertEqual(self.niveau(self.source), 10)

    def test_destination_inactive_refusee(self):
        self.destination.actif = False
        self.destination.save()
        with self.assertRaises(ValidationError):
            self.transfert(4)
        self.assertEqual(Transfert.objects.count(), 0)
        self.assertEqual(self.niveau(self.source), 10)

    def test_atomicite_echec_de_l_entree_annule_la_sortie(self):
        vrai_enregistrer = enregistrer_mouvement
        appels = []

        def echoue_a_la_deuxieme_fois(**kwargs):
            appels.append(kwargs["type_mouvement"])
            if len(appels) == 2:
                raise ValidationError("Echec simule.")
            return vrai_enregistrer(**kwargs)

        with patch("stocks.services.enregistrer_mouvement", side_effect=echoue_a_la_deuxieme_fois):
            with self.assertRaises(ValidationError):
                self.transfert(4)

        self.assertEqual(self.niveau(self.source), 10)
        self.assertEqual(self.niveau(self.destination), 0)
        self.assertEqual(Transfert.objects.count(), 0)
        self.assertEqual(MouvementStock.objects.count(), 1)

