from rest_framework import viewsets
from rest_framework.permissions import BasePermission, IsAuthenticated, SAFE_METHODS
from .models import Categorie, Produit
from .serializers import CategorieSerializer, ProduitSerializer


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