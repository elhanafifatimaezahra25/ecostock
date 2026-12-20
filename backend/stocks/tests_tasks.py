from django.test import TestCase

from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot

from .models import Alerte, Stock
from .tasks import verifier_seuil_task, verifier_tous_les_seuils


class TasksTests(TestCase):
    def setUp(self):
        categorie = Categorie.objects.create(nom="Test")
        self.produit = Produit.objects.create(
            reference="P-001", nom="Produit test", categorie=categorie,
            prix_unitaire="10.00", seuil_minimum=10,
        )
        self.entrepot = Entrepot.objects.create(code="E1", nom="Entrepot 1")
        self.stock = Stock.objects.create(
            produit=self.produit, entrepot=self.entrepot, quantite=5)

    def actives(self):
        return Alerte.objects.filter(
            produit=self.produit, entrepot=self.entrepot, statut=Alerte.Statut.ACTIVE)

    def test_verifier_seuil_task_cree_une_alerte(self):
        verifier_seuil_task(self.produit.pk, self.entrepot.pk)
        self.assertEqual(self.actives().count(), 1)

    def test_verifier_seuil_task_sans_doublon(self):
        verifier_seuil_task(self.produit.pk, self.entrepot.pk)
        verifier_seuil_task(self.produit.pk, self.entrepot.pk)
        self.assertEqual(self.actives().count(), 1)

    def test_verifier_tous_les_seuils_cree_puis_resout(self):
        verifier_tous_les_seuils()
        self.assertEqual(self.actives().count(), 1)
        self.stock.quantite = 20
        self.stock.save()
        verifier_tous_les_seuils()
        self.assertEqual(self.actives().count(), 0)
        self.assertEqual(
            Alerte.objects.filter(statut=Alerte.Statut.RESOLUE).count(), 1)