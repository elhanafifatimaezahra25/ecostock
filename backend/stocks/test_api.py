from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot

from .models import MouvementStock, Stock
from .services import enregistrer_mouvement

from .models import MouvementStock, Stock, Transfert

URL_MOUVEMENTS = "/api/mouvements/"
URL_STOCKS = "/api/stocks/"
URL_TRANSFERTS = "/api/transferts/"

def lignes(reponse):
    """Gere la reponse avec ou sans pagination."""
    d = reponse.data
    return d["results"] if isinstance(d, dict) and "results" in d else d


class MouvementsApiTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.gestionnaire = User.objects.create_user(
            username="gest", password="x", role="GESTIONNAIRE")
        self.responsable = User.objects.create_user(
            username="resp", password="x", role="RESPONSABLE")
        self.client.force_authenticate(self.gestionnaire)

        categorie = Categorie.objects.create(nom="Test")
        self.produit = Produit.objects.create(
            reference="P-001", nom="Produit test", categorie=categorie, prix_unitaire="10.00")
        self.e1 = Entrepot.objects.create(code="E1", nom="Entrepot 1")
        self.e2 = Entrepot.objects.create(code="E2", nom="Entrepot 2")

    def payload(self, type_mouvement, quantite, entrepot=None):
        return {
            "produit": self.produit.pk,
            "entrepot": (entrepot or self.e1).pk,
            "type_mouvement": type_mouvement,
            "quantite": quantite,
        }

    def poster(self, *args, **kw):
        return self.client.post(URL_MOUVEMENTS, self.payload(*args, **kw), format="json")

    def niveau(self, entrepot=None):
        return Stock.objects.get(produit=self.produit, entrepot=entrepot or self.e1).quantite

    def test_entree_cree_mouvement_et_stock(self):
        r = self.poster("ENTREE", 10)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.niveau(), 10)
        self.assertEqual(MouvementStock.objects.get().utilisateur, self.gestionnaire)

    def test_sortie_valide(self):
        self.poster("ENTREE", 10)
        r = self.poster("SORTIE", 4)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.niveau(), 6)

    def test_sortie_superieure_au_stock_refusee(self):
        self.poster("ENTREE", 5)
        r = self.poster("SORTIE", 6)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.niveau(), 5)
        self.assertEqual(MouvementStock.objects.count(), 1)

    def test_quantite_nulle_ou_negative_refusee(self):
        for quantite in (0, -2):
            self.assertEqual(self.poster("ENTREE", quantite).status_code, 400)
        self.assertEqual(MouvementStock.objects.count(), 0)

    def test_type_invalide_refuse(self):
        self.assertEqual(self.poster("AUTRE", 1).status_code, 400)

    def test_responsable_lit_mais_ne_cree_pas(self):
        self.client.force_authenticate(self.responsable)
        self.assertEqual(self.poster("ENTREE", 1).status_code, 403)
        self.assertEqual(self.client.get(URL_MOUVEMENTS).status_code, 200)
        self.assertEqual(self.client.get(URL_STOCKS).status_code, 200)

    def test_non_authentifie(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(URL_MOUVEMENTS).status_code, 401)
        self.assertEqual(self.client.get(URL_STOCKS).status_code, 401)

    def test_mouvement_non_modifiable_ni_supprimable(self):
        m = enregistrer_mouvement(produit=self.produit, entrepot=self.e1,
                                  type_mouvement="ENTREE", quantite=5)
        url = f"{URL_MOUVEMENTS}{m.pk}/"
        self.assertEqual(self.client.patch(url, {"quantite": 99}, format="json").status_code, 405)
        self.assertEqual(self.client.put(url, self.payload("ENTREE", 99), format="json").status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 405)

    def test_filtres_historique(self):
        enregistrer_mouvement(produit=self.produit, entrepot=self.e1, type_mouvement="ENTREE", quantite=10)
        enregistrer_mouvement(produit=self.produit, entrepot=self.e1, type_mouvement="SORTIE", quantite=3)
        enregistrer_mouvement(produit=self.produit, entrepot=self.e2, type_mouvement="ENTREE", quantite=7)

        self.assertEqual(len(lignes(self.client.get(URL_MOUVEMENTS))), 3)
        self.assertEqual(len(lignes(self.client.get(URL_MOUVEMENTS, {"entrepot": self.e1.pk}))), 2)
        self.assertEqual(len(lignes(self.client.get(URL_MOUVEMENTS, {"type": "SORTIE"}))), 1)

    def test_inventaire_filtre_par_entrepot(self):
        enregistrer_mouvement(produit=self.produit, entrepot=self.e1, type_mouvement="ENTREE", quantite=10)
        enregistrer_mouvement(produit=self.produit, entrepot=self.e2, type_mouvement="ENTREE", quantite=7)

        r = self.client.get(URL_STOCKS, {"entrepot": self.e2.pk})
        donnees = lignes(r)
        self.assertEqual(len(donnees), 1)
        self.assertEqual(donnees[0]["quantite"], 7)
        self.assertEqual(donnees[0]["produit_reference"], "P-001")

class TransfertsApiTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.gestionnaire = User.objects.create_user(
            username="gest", password="x", role="GESTIONNAIRE")
        self.responsable = User.objects.create_user(
            username="resp", password="x", role="RESPONSABLE")
        self.client.force_authenticate(self.gestionnaire)

        categorie = Categorie.objects.create(nom="Test")
        self.produit = Produit.objects.create(
            reference="P-001", nom="Produit test", categorie=categorie, prix_unitaire="10.00")
        self.e1 = Entrepot.objects.create(code="E1", nom="Entrepot 1")
        self.e2 = Entrepot.objects.create(code="E2", nom="Entrepot 2")
        self.e3 = Entrepot.objects.create(code="E3", nom="Entrepot 3")
        enregistrer_mouvement(produit=self.produit, entrepot=self.e1,
                              type_mouvement="ENTREE", quantite=10)

    def payload(self, quantite, source=None, destination=None):
        return {
            "produit": self.produit.pk,
            "entrepot_source": (source or self.e1).pk,
            "entrepot_destination": (destination or self.e2).pk,
            "quantite": quantite,
        }

    def poster(self, *args, **kw):
        return self.client.post(URL_TRANSFERTS, self.payload(*args, **kw), format="json")

    def niveau(self, entrepot):
        stock = Stock.objects.filter(produit=self.produit, entrepot=entrepot).first()
        return stock.quantite if stock else 0

    def test_transfert_valide(self):
        r = self.poster(4)
        self.assertEqual(r.status_code, 201)
        self.assertEqual(self.niveau(self.e1), 6)
        self.assertEqual(self.niveau(self.e2), 4)
        self.assertEqual(Transfert.objects.get().utilisateur, self.gestionnaire)

    def test_reponse_contient_les_deux_mouvements(self):
        r = self.poster(4)
        types = sorted(m["type_mouvement"] for m in r.data["mouvements"])
        self.assertEqual(types, ["ENTREE", "SORTIE"])
        self.assertEqual(r.data["entrepot_source_nom"], "Entrepot 1")
        self.assertEqual(r.data["entrepot_destination_nom"], "Entrepot 2")

    def test_stock_source_insuffisant_refuse(self):
        r = self.poster(11)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.niveau(self.e1), 10)
        self.assertEqual(self.niveau(self.e2), 0)
        self.assertEqual(Transfert.objects.count(), 0)
        self.assertEqual(MouvementStock.objects.count(), 1)

    def test_source_egale_destination_refusee(self):
        r = self.poster(4, destination=self.e1)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(Transfert.objects.count(), 0)
        self.assertEqual(self.niveau(self.e1), 10)

    def test_quantite_nulle_ou_negative_refusee(self):
        for quantite in (0, -2):
            self.assertEqual(self.poster(quantite).status_code, 400)
        self.assertEqual(Transfert.objects.count(), 0)

    def test_destination_inactive_refusee(self):
        self.e2.actif = False
        self.e2.save()
        self.assertEqual(self.poster(4).status_code, 400)
        self.assertEqual(Transfert.objects.count(), 0)
        self.assertEqual(self.niveau(self.e1), 10)

    def test_champ_manquant_refuse(self):
        r = self.client.post(URL_TRANSFERTS, {"produit": self.produit.pk, "quantite": 2}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_responsable_lit_mais_ne_cree_pas(self):
        self.client.force_authenticate(self.responsable)
        self.assertEqual(self.poster(1).status_code, 403)
        self.assertEqual(self.client.get(URL_TRANSFERTS).status_code, 200)

    def test_non_authentifie(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(URL_TRANSFERTS).status_code, 401)
        self.assertEqual(self.poster(1).status_code, 401)

    def test_transfert_non_modifiable_ni_supprimable(self):
        t = Transfert.objects.get(pk=self.poster(2).data["id"])
        url = f"{URL_TRANSFERTS}{t.pk}/"
        self.assertEqual(self.client.patch(url, {"quantite": 99}, format="json").status_code, 405)
        self.assertEqual(self.client.put(url, self.payload(99), format="json").status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 405)

    def test_lecture_detail_et_filtre_par_entrepot(self):
        premier = self.poster(2)
        self.poster(3, destination=self.e3)

        detail = self.client.get(f"{URL_TRANSFERTS}{premier.data['id']}/")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(len(detail.data["mouvements"]), 2)

        self.assertEqual(len(lignes(self.client.get(URL_TRANSFERTS))), 2)
        self.assertEqual(len(lignes(self.client.get(URL_TRANSFERTS, {"entrepot": self.e1.pk}))), 2)
        self.assertEqual(len(lignes(self.client.get(URL_TRANSFERTS, {"entrepot": self.e3.pk}))), 1)