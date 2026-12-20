from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase

from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot

from .alertes import verifier_seuil, verifier_tous_les_stocks
from .models import Alerte, MouvementStock, Stock
from .services import effectuer_transfert, enregistrer_mouvement

from django.db import IntegrityError

ENTREE = MouvementStock.ENTREE
SORTIE = MouvementStock.SORTIE


def verification_directe(produit_id, entrepot_id):
    """Remplace l'envoi vers Celery : execute la verification tout de suite."""
    verifier_seuil(Produit.objects.get(pk=produit_id), Entrepot.objects.get(pk=entrepot_id))


class AlerteSeuilTests(TestCase):
    def setUp(self):
        categorie = Categorie.objects.create(nom="Test")
        self.produit = Produit.objects.create(
            reference="P-001", nom="Produit test", categorie=categorie,
            prix_unitaire="10.00", seuil_minimum=10,
        )
        self.e1 = Entrepot.objects.create(code="E1", nom="Entrepot 1")
        self.e2 = Entrepot.objects.create(code="E2", nom="Entrepot 2")

    def mouvement(self, entrepot, type_mouvement, quantite):
        with patch("stocks.services._declencher_verification", side_effect=verification_directe):
            with self.captureOnCommitCallbacks(execute=True):
                enregistrer_mouvement(
                    produit=self.produit, entrepot=entrepot,
                    type_mouvement=type_mouvement, quantite=quantite,
                )

    def actives(self, entrepot):
        return Alerte.objects.filter(
            produit=self.produit, entrepot=entrepot, statut=Alerte.Statut.ACTIVE
        )

    def test_alerte_creee_sous_le_seuil(self):
        self.mouvement(self.e1, ENTREE, 20)
        self.mouvement(self.e1, SORTIE, 15)  # reste 5, seuil 10
        alerte = self.actives(self.e1).get()
        self.assertEqual(alerte.quantite_declenchement, 5)
        self.assertEqual(alerte.seuil, 10)

    def test_pas_d_alerte_au_niveau_du_seuil(self):
        self.mouvement(self.e1, ENTREE, 10)  # egal au seuil : pas d'alerte
        self.assertEqual(Alerte.objects.count(), 0)

    def test_pas_de_doublon(self):
        self.mouvement(self.e1, ENTREE, 20)
        self.mouvement(self.e1, SORTIE, 15)
        self.mouvement(self.e1, SORTIE, 1)
        self.assertEqual(self.actives(self.e1).count(), 1)

    def test_alerte_resolue_apres_entree(self):
        self.mouvement(self.e1, ENTREE, 5)
        self.mouvement(self.e1, ENTREE, 10)  # 15 >= 10
        alerte = Alerte.objects.get()
        self.assertEqual(alerte.statut, Alerte.Statut.RESOLUE)
        self.assertIsNotNone(alerte.date_resolution)

    def test_nouvelle_alerte_apres_resolution(self):
        self.mouvement(self.e1, ENTREE, 5)
        self.mouvement(self.e1, ENTREE, 10)
        self.mouvement(self.e1, SORTIE, 10)  # 5 < 10
        self.assertEqual(Alerte.objects.count(), 2)
        self.assertEqual(self.actives(self.e1).count(), 1)

    def test_seuil_zero_jamais_d_alerte(self):
        self.produit.seuil_minimum = 0
        self.produit.save()
        self.mouvement(self.e1, ENTREE, 3)
        self.mouvement(self.e1, SORTIE, 3)
        self.assertEqual(Alerte.objects.count(), 0)

    def test_entrepots_independants(self):
        self.mouvement(self.e1, ENTREE, 5)
        self.mouvement(self.e2, ENTREE, 50)
        self.assertEqual(self.actives(self.e1).count(), 1)
        self.assertEqual(self.actives(self.e2).count(), 0)

    def test_tache_periodique_rattrape_un_stock_deja_bas(self):
        Stock.objects.create(produit=self.produit, entrepot=self.e1, quantite=2)
        verifier_tous_les_stocks()
        self.assertEqual(self.actives(self.e1).count(), 1)

    def test_transfert_declenche_deux_verifications(self):
        self.mouvement(self.e1, ENTREE, 50)
        with patch("stocks.services._declencher_verification") as declencheur:
            with self.captureOnCommitCallbacks(execute=True):
                effectuer_transfert(
                    produit=self.produit, entrepot_source=self.e1,
                    entrepot_destination=self.e2, quantite=5,
                )
        self.assertEqual(declencheur.call_count, 2)

    def test_mouvement_refuse_ne_declenche_rien(self):
        with patch("stocks.services._declencher_verification") as declencheur:
            with self.captureOnCommitCallbacks(execute=True):
                with self.assertRaises(ValidationError):
                    enregistrer_mouvement(
                        produit=self.produit, entrepot=self.e1,
                        type_mouvement=SORTIE, quantite=5,
                    )
        declencheur.assert_not_called()

    def test_celery_indisponible_ne_bloque_pas_le_mouvement(self):
        with patch("stocks.tasks.verifier_seuil_task.delay", side_effect=Exception("redis arrete")):
            with self.captureOnCommitCallbacks(execute=True):
                enregistrer_mouvement(
                    produit=self.produit, entrepot=self.e1,
                    type_mouvement=ENTREE, quantite=5,
                )
        self.assertEqual(Stock.objects.get(produit=self.produit, entrepot=self.e1).quantite, 5)

class AlerteConcurrenceTests(TestCase):
    def test_integrity_error_a_la_creation_retourne_none(self):
        categorie = Categorie.objects.create(nom="Test")
        produit = Produit.objects.create(
            reference="P-001", nom="Produit test", categorie=categorie,
            prix_unitaire="10.00", seuil_minimum=10,
        )
        entrepot = Entrepot.objects.create(code="E1", nom="Entrepot 1")
        with patch.object(Alerte.objects, "create", side_effect=IntegrityError):
            resultat = verifier_seuil(produit, entrepot)
        self.assertIsNone(resultat)