from django.shortcuts import render
from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated

from catalogue.views import LectureTousEcritureAdminGestionnaire

from .models import MouvementStock, Stock
from .serializers import MouvementStockSerializer, StockSerializer


class MouvementStockViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                            mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Creation et lecture seulement : un mouvement n'est jamais modifie ni supprime."""
    queryset = MouvementStock.objects.select_related("produit", "entrepot")
    serializer_class = MouvementStockSerializer
    permission_classes = [IsAuthenticated, LectureTousEcritureAdminGestionnaire]

    def get_queryset(self):
        qs = super().get_queryset()
        p = self.request.query_params
        if p.get("produit"):
            qs = qs.filter(produit_id=p["produit"])
        if p.get("entrepot"):
            qs = qs.filter(entrepot_id=p["entrepot"])
        if p.get("type"):
            qs = qs.filter(type_mouvement=p["type"].upper())
        if p.get("date_debut"):
            qs = qs.filter(date_mouvement__date__gte=p["date_debut"])
        if p.get("date_fin"):
            qs = qs.filter(date_mouvement__date__lte=p["date_fin"])
        return qs


class StockViewSet(viewsets.ReadOnlyModelViewSet):
    """Inventaire : niveau de stock par produit et par entrepot."""
    queryset = Stock.objects.select_related("produit", "entrepot").order_by("entrepot__code", "produit__reference")
    serializer_class = StockSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = super().get_queryset()
        p = self.request.query_params
        if p.get("entrepot"):
            qs = qs.filter(entrepot_id=p["entrepot"])
        if p.get("produit"):
            qs = qs.filter(produit_id=p["produit"])
        return qs

# Create your views here.
