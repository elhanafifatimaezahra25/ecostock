from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot

from .models import MouvementStock, Stock
from .services import enregistrer_mouvement

URL_MOUVEMENTS = "/api/mouvements/"
URL_STOCKS = "/api/stocks/"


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