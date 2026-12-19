from unittest.mock import patch

from rest_framework.test import APITestCase
from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot, Fournisseur
from users.models import User
from stocks.alertes import verifier_seuil
from stocks.models import Alerte, MouvementStock, Stock
from .models import BonCommande


class BonCommandeTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user("admin", password="x", role="ADMIN")
        self.fournisseur = Fournisseur.objects.create(nom="CâbleMaroc")
        self.entrepot = Entrepot.objects.create(code="ENT-01", nom="Meknès")
        cat = Categorie.objects.create(nom="Câbles")
        self.produit = Produit.objects.create(reference="P1", nom="Palette de câbles", categorie=cat,
                                              fournisseur=self.fournisseur, prix_unitaire=120)
        self.client.force_authenticate(self.admin)

    def creer_bon(self, lignes=None):
        return self.client.post("/api/commandes/", {
            "fournisseur": self.fournisseur.id,
            "entrepot": self.entrepot.id,
            "lignes": lignes if lignes is not None else [{"produit": self.produit.id, "quantite": 10}],
        }, format="json")

    def test_creation_avec_prix_par_defaut(self):
        r = self.creer_bon()
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.data["numero"].startswith("BC-"))
        self.assertEqual(r.data["statut"], "BROUILLON")
        self.assertEqual(r.data["total"], "1200.00")

    def test_bon_sans_ligne_refuse(self):
        self.assertEqual(self.creer_bon(lignes=[]).status_code, 400)

    def test_envoyer_une_seule_fois(self):
        bon_id = self.creer_bon().data["id"]
        r = self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        self.assertEqual(r.data["statut"], "ENVOYEE")
        self.assertEqual(self.client.post(f"/api/commandes/{bon_id}/envoyer/").status_code, 400)

    def test_suppression_interdite_si_envoye(self):
        bon_id = self.creer_bon().data["id"]
        self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        self.assertEqual(self.client.delete(f"/api/commandes/{bon_id}/").status_code, 400)
        self.assertTrue(BonCommande.objects.filter(id=bon_id).exists())

    def test_responsable_lecture_seule(self):
        resp = User.objects.create_user("resp", password="x", role="RESPONSABLE")
        self.client.force_authenticate(resp)
        self.assertEqual(self.client.get("/api/commandes/").status_code, 200)
        self.assertEqual(self.creer_bon().status_code, 403)

    def test_reception_augmente_le_stock(self):
        bon_id = self.creer_bon().data["id"]
        self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        r = self.client.post(f"/api/commandes/{bon_id}/receptionner/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["statut"], "RECUE")
        stock = Stock.objects.get(produit=self.produit, entrepot=self.entrepot)
        self.assertEqual(stock.quantite, 10)
        self.assertEqual(MouvementStock.objects.filter(type_mouvement="ENTREE").count(), 1)

    def test_reception_brouillon_refusee(self):
        bon_id = self.creer_bon().data["id"]
        self.assertEqual(self.client.post(f"/api/commandes/{bon_id}/receptionner/").status_code, 400)
        self.assertFalse(Stock.objects.exists())

    def test_double_reception_refusee(self):
        bon_id = self.creer_bon().data["id"]
        self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        self.client.post(f"/api/commandes/{bon_id}/receptionner/")
        self.assertEqual(self.client.post(f"/api/commandes/{bon_id}/receptionner/").status_code, 400)
        self.assertEqual(Stock.objects.get(produit=self.produit).quantite, 10)


    def test_bon_livraison_pdf(self):
        bon_id = self.creer_bon().data["id"]
        self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        numero = self.client.post(f"/api/commandes/{bon_id}/receptionner/").data["numero"]
        r = self.client.get(f"/api/commandes/{bon_id}/bon-livraison/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["Content-Type"], "application/pdf")
        self.assertTrue(r.content.startswith(b"%PDF"))
        self.assertIn(numero.replace("BC-", "BL-"), r["Content-Disposition"])

    def test_bon_livraison_refuse_si_non_recu(self):
        bon_id = self.creer_bon().data["id"]
        self.assertEqual(self.client.get(f"/api/commandes/{bon_id}/bon-livraison/").status_code, 400)

    def test_responsable_peut_telecharger_le_bon_de_livraison(self):
        bon_id = self.creer_bon().data["id"]
        self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        self.client.post(f"/api/commandes/{bon_id}/receptionner/")
        self.client.force_authenticate(User.objects.create_user("resp3", password="x", role="RESPONSABLE"))
        self.assertEqual(self.client.get(f"/api/commandes/{bon_id}/bon-livraison/").status_code, 200)


    def test_modifier_un_brouillon_remplace_les_lignes(self):
        bon_id = self.creer_bon().data["id"]
        r = self.client.put(f"/api/commandes/{bon_id}/", {
            "fournisseur": self.fournisseur.id, "entrepot": self.entrepot.id,
            "lignes": [{"produit": self.produit.id, "quantite": 3, "prix_unitaire": "100.00"}],
        }, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data["lignes"]), 1)
        self.assertEqual(r.data["total"], "300.00")

    def test_modification_refusee_si_envoye(self):
        bon_id = self.creer_bon().data["id"]
        self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        r = self.client.patch(f"/api/commandes/{bon_id}/", {"entrepot": self.entrepot.id}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_filtre_par_statut(self):
        bon_id = self.creer_bon().data["id"]
        self.creer_bon()
        self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        r = self.client.get("/api/commandes/?statut=ENVOYEE")
        self.assertEqual([b["id"] for b in r.data], [bon_id])

    def test_annuler_un_bon_recu_refuse(self):
        bon_id = self.creer_bon().data["id"]
        self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        self.client.post(f"/api/commandes/{bon_id}/receptionner/")
        self.assertEqual(self.client.post(f"/api/commandes/{bon_id}/annuler/").status_code, 400)


def verification_directe(produit_id, entrepot_id):
    """Remplace la tâche Celery : vérifie le seuil tout de suite, sans passer par Redis."""
    verifier_seuil(Produit.objects.get(pk=produit_id), Entrepot.objects.get(pk=entrepot_id))


class DepuisAlerteTests(APITestCase):
    """Scénario du PDF : alerte → bon de commande → réception → alerte résolue."""

    def setUp(self):
        self.client.force_authenticate(User.objects.create_user("gest", password="x", role="GESTIONNAIRE"))
        self.fournisseur = Fournisseur.objects.create(nom="CâbleMaroc")
        self.entrepot = Entrepot.objects.create(code="ENT-01", nom="Meknès")
        cat = Categorie.objects.create(nom="Câbles")
        self.produit = Produit.objects.create(reference="P1", nom="Palette de câbles", categorie=cat,
                                              fournisseur=self.fournisseur, prix_unitaire=120,
                                              seuil_minimum=10)
        self.alerte = Alerte.objects.create(produit=self.produit, entrepot=self.entrepot,
                                            quantite_declenchement=4, seuil=10)

    def depuis_alerte(self, **data):
        return self.client.post("/api/commandes/depuis-alerte/", {"alerte_id": self.alerte.id, **data},
                                format="json")

    def test_cree_un_bon_avec_quantite_suggeree(self):
        r = self.depuis_alerte()
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["statut"], "BROUILLON")
        self.assertEqual(r.data["alerte"], self.alerte.id)
        self.assertEqual(r.data["fournisseur"], self.fournisseur.id)
        self.assertEqual(r.data["lignes"][0]["quantite"], 16)  # 2 x 10 - 4

    def test_quantite_choisie(self):
        self.assertEqual(self.depuis_alerte(quantite=30).data["lignes"][0]["quantite"], 30)

    def test_pas_de_second_bon_pour_la_meme_alerte(self):
        self.depuis_alerte()
        self.assertEqual(self.depuis_alerte().status_code, 400)

    def test_alerte_redevient_disponible_apres_annulation(self):
        bon_id = self.depuis_alerte().data["id"]
        self.client.post(f"/api/commandes/{bon_id}/annuler/")
        self.assertEqual(self.depuis_alerte().status_code, 201)

    def test_produit_sans_fournisseur_refuse(self):
        self.produit.fournisseur = None
        self.produit.save()
        self.assertEqual(self.depuis_alerte().status_code, 400)

    def test_alerte_resolue_refusee(self):
        self.alerte.statut = Alerte.Statut.RESOLUE
        self.alerte.save()
        self.assertEqual(self.depuis_alerte().status_code, 400)

    def test_quantite_invalide_refusee(self):
        self.assertEqual(self.depuis_alerte(quantite="abc").status_code, 400)
        self.assertEqual(self.depuis_alerte(quantite=0).status_code, 400)

    def test_responsable_ne_peut_pas_commander(self):
        self.client.force_authenticate(User.objects.create_user("resp2", password="x", role="RESPONSABLE"))
        self.assertEqual(self.depuis_alerte().status_code, 403)

    def test_scenario_complet_alerte_resolue(self):
        bon_id = self.depuis_alerte().data["id"]
        self.client.post(f"/api/commandes/{bon_id}/envoyer/")
        with patch("stocks.services._declencher_verification", side_effect=verification_directe):
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(f"/api/commandes/{bon_id}/receptionner/")
        self.alerte.refresh_from_db()
        self.assertEqual(Stock.objects.get(produit=self.produit, entrepot=self.entrepot).quantite, 16)
        self.assertEqual(self.alerte.statut, Alerte.Statut.RESOLUE)
