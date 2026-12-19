from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from catalogue.models import Produit
from referentiel.models import Entrepot, Fournisseur
from stocks.models import MouvementStock, Stock
from users.models import User


class SeedDemoTests(TestCase):
    def lancer(self):
        call_command("seed_demo", stdout=StringIO())

    def test_cree_les_donnees_de_demo(self):
        self.lancer()
        self.assertEqual(User.objects.get(username="admin").role, "ADMIN")
        self.assertTrue(User.objects.get(username="admin").check_password("admin123"))
        self.assertEqual(Entrepot.objects.count(), 3)
        self.assertEqual(Fournisseur.objects.count(), 3)
        self.assertEqual(Produit.objects.count(), 8)
        self.assertFalse(Produit.objects.filter(fournisseur__isnull=True).exists())
        self.assertEqual(Stock.objects.get(produit__reference="P-001", entrepot__code="ENT-01").quantite, 12)

    def test_idempotent(self):
        self.lancer()
        self.lancer()
        self.assertEqual(Produit.objects.count(), 8)
        self.assertEqual(User.objects.filter(username="admin").count(), 1)
        self.assertEqual(MouvementStock.objects.count(), Stock.objects.count())
        self.assertEqual(Stock.objects.get(produit__reference="P-001", entrepot__code="ENT-01").quantite, 12)

    def test_ne_touche_pas_aux_mots_de_passe_existants(self):
        User.objects.create_user("admin", password="secret", role="ADMIN")
        self.lancer()
        self.assertTrue(User.objects.get(username="admin").check_password("secret"))
