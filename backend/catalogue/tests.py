from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase

from .models import Categorie, Produit

URL = "/api/produits/import-csv/"
EN_TETE = "reference,nom,categorie,prix_unitaire,seuil_minimum\n"


def fichier(contenu, nom="produits.csv"):
    return SimpleUploadedFile(nom, contenu.encode("utf-8"), content_type="text/csv")


class ImportCsvTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.gestionnaire = User.objects.create_user(
            username="gest", password="x", role="GESTIONNAIRE")
        self.responsable = User.objects.create_user(
            username="resp", password="x", role="RESPONSABLE")
        self.client.force_authenticate(self.gestionnaire)

    def importer(self, contenu, **kw):
        return self.client.post(URL, {"file": fichier(contenu, **kw)}, format="multipart")

    def test_fichier_valide_cree_les_produits(self):
        r = self.importer(EN_TETE + "P-001,Stylo,Papeterie,2.50,10\nP-002,Cahier,Papeterie,4,5\n")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["crees"], 2)
        self.assertEqual(r.data["erreurs"], [])
        self.assertEqual(Produit.objects.count(), 2)

    def test_prix_invalide_signale_et_autres_lignes_creees(self):
        r = self.importer(EN_TETE + "P-001,Stylo,Papeterie,2.50,10\nP-002,Cahier,Papeterie,abc,5\n")
        self.assertEqual(r.data["crees"], 1)
        self.assertEqual(r.data["erreurs"][0]["ligne"], 3)
        self.assertFalse(Produit.objects.filter(reference="P-002").exists())

    def test_reference_en_double_dans_le_fichier(self):
        r = self.importer(EN_TETE + "P-001,A,Papeterie,1,1\nP-001,B,Papeterie,2,1\n")
        self.assertEqual(r.data["crees"], 1)
        self.assertEqual(r.data["erreurs"][0]["motif"], "reference deja existante")

    def test_reference_deja_en_base(self):
        cat = Categorie.objects.create(nom="Papeterie")
        Produit.objects.create(reference="P-001", nom="Ancien", categorie=cat,
                               prix_unitaire=1, seuil_minimum=1)
        r = self.importer(EN_TETE + "P-001,Nouveau,Papeterie,2,1\n")
        self.assertEqual(r.data["crees"], 0)
        self.assertEqual(Produit.objects.get(reference="P-001").nom, "Ancien")

    def test_categorie_inconnue_est_creee(self):
        self.importer(EN_TETE + "P-001,Stylo,Nouvelle,2,1\n")
        self.assertTrue(Categorie.objects.filter(nom="Nouvelle").exists())

    def test_ligne_invalide_ne_cree_pas_de_categorie(self):
        self.importer(EN_TETE + "P-001,Stylo,Fantome,abc,1\n")
        self.assertFalse(Categorie.objects.filter(nom="Fantome").exists())

    def test_separateur_point_virgule_et_virgule_decimale(self):
        r = self.importer("reference;nom;categorie;prix_unitaire;seuil_minimum\nP-001;Stylo;Papeterie;2,50;10\n")
        self.assertEqual(r.data["crees"], 1)

    def test_colonnes_manquantes(self):
        r = self.importer("reference,nom\nP-001,Stylo\n")
        self.assertEqual(r.status_code, 400)

    def test_fichier_absent(self):
        r = self.client.post(URL, {}, format="multipart")
        self.assertEqual(r.status_code, 400)

    def test_mauvaise_extension(self):
        r = self.importer(EN_TETE, nom="produits.txt")
        self.assertEqual(r.status_code, 400)

    def test_role_non_autorise(self):
        self.client.force_authenticate(self.responsable)
        r = self.importer(EN_TETE + "P-001,Stylo,Papeterie,2,1\n")
        self.assertEqual(r.status_code, 403)

    def test_non_authentifie(self):
        self.client.force_authenticate(None)
        r = self.importer(EN_TETE)
        self.assertEqual(r.status_code, 401)