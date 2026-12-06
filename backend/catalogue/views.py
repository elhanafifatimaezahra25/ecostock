import csv
import io

from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import BasePermission, IsAuthenticated, SAFE_METHODS
from rest_framework.response import Response

from .models import Categorie, Produit
from .serializers import CategorieSerializer, ProduitSerializer

COLONNES_REQUISES = ["reference", "nom", "categorie", "prix_unitaire"]
TAILLE_MAX = 1024 * 1024  # 1 Mo


class LigneInvalide(Exception):
    """Ligne rejetee : le message devient le motif renvoye a l'utilisateur."""


class LectureTousEcritureAdminGestionnaire(BasePermission):
    def has_permission(self, request, view):
        u = request.user
        if not (u and u.is_authenticated):
            return False
        if request.method in SAFE_METHODS:
            return True
        return u.role in ("ADMIN", "GESTIONNAIRE")


class CategorieViewSet(viewsets.ModelViewSet):
    queryset = Categorie.objects.all().order_by("nom")
    serializer_class = CategorieSerializer
    permission_classes = [IsAuthenticated, LectureTousEcritureAdminGestionnaire]


class ProduitViewSet(viewsets.ModelViewSet):
    queryset = Produit.objects.select_related("categorie", "fournisseur").order_by("reference")
    serializer_class = ProduitSerializer
    permission_classes = [IsAuthenticated, LectureTousEcritureAdminGestionnaire]

    @action(detail=False, methods=["post"], url_path="import-csv",
            parser_classes=[MultiPartParser])
    def import_csv(self, request):
        fichier = request.FILES.get("file")
        if fichier is None:
            return Response({"detail": "Fichier manquant (champ 'file')."},
                            status=status.HTTP_400_BAD_REQUEST)
        if not fichier.name.lower().endswith(".csv"):
            return Response({"detail": "Le fichier doit etre un .csv."},
                            status=status.HTTP_400_BAD_REQUEST)
        if fichier.size > TAILLE_MAX:
            return Response({"detail": "Fichier trop volumineux (1 Mo maximum)."},
                            status=status.HTTP_400_BAD_REQUEST)

        try:
            texte = fichier.read().decode("utf-8-sig")
        except UnicodeDecodeError:
            return Response({"detail": "Encodage invalide : utiliser UTF-8."},
                            status=status.HTTP_400_BAD_REQUEST)

        lignes = texte.splitlines()
        if not lignes:
            return Response({"detail": "Fichier vide."},
                            status=status.HTTP_400_BAD_REQUEST)

        delimiteur = ";" if ";" in lignes[0] else ","
        lecteur = csv.DictReader(io.StringIO(texte), delimiter=delimiteur)
        lecteur.fieldnames = [c.strip().lower() for c in (lecteur.fieldnames or [])]

        manquantes = [c for c in COLONNES_REQUISES if c not in lecteur.fieldnames]
        if manquantes:
            return Response({"detail": "Colonnes manquantes : " + ", ".join(manquantes)},
                            status=status.HTTP_400_BAD_REQUEST)

        crees = 0
        erreurs = []
        vues = set()  # references deja traitees dans ce fichier

        for numero, brute in enumerate(lecteur, start=2):  # l'en-tete est la ligne 1
            ligne = {k: (v or "").strip() for k, v in brute.items() if k}
            if not any(ligne.values()):
                continue  # ligne vide
            try:
                self._importer_ligne(ligne, vues)
                crees += 1
            except LigneInvalide as e:
                erreurs.append({"ligne": numero, "motif": str(e)})

        return Response({"crees": crees, "erreurs": erreurs})

    def _importer_ligne(self, ligne, vues):
        ref = ligne["reference"]
        if not ref:
            raise LigneInvalide("reference manquante")
        if ref in vues or Produit.objects.filter(reference=ref).exists():
            raise LigneInvalide("reference deja existante")
        if not ligne["categorie"]:
            raise LigneInvalide("categorie manquante")

        data = {
            "reference": ref,
            "nom": ligne["nom"],
            "prix_unitaire": ligne["prix_unitaire"].replace(",", "."),
        }
        if ligne.get("seuil_minimum"):
            data["seuil_minimum"] = ligne["seuil_minimum"]

        # Savepoint : si la ligne est invalide, la categorie creee est annulee aussi
        with transaction.atomic():
            categorie, _ = Categorie.objects.get_or_create(nom=ligne["categorie"])
            data["categorie"] = categorie.pk
            serializer = ProduitSerializer(data=data)
            if not serializer.is_valid():
                champ, msgs = next(iter(serializer.errors.items()))
                raise LigneInvalide(f"{champ} invalide : {msgs[0]}")
            serializer.save()

        vues.add(ref)