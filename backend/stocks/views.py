from django.db.models import Q
from rest_framework import mixins, viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from django.http import HttpResponse

from .export_excel import generer_classeur

from .valorisation import calculer_valorisation

from catalogue.views import LectureTousEcritureAdminGestionnaire

from .prevision import calculer_previsions

from datetime import date, timedelta

from django.utils import timezone

from .rotation import calculer_rotation

from .models import Alerte, MouvementStock, Stock, Transfert
from .serializers import (
    AlerteSerializer,
    MouvementStockSerializer,
    StockSerializer,
    TransfertSerializer,
)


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

class TransfertViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                       mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Transfert entre entrepots : creation et lecture seulement."""
    queryset = Transfert.objects.select_related(
        "produit", "entrepot_source", "entrepot_destination"
    ).prefetch_related("mouvements")
    serializer_class = TransfertSerializer
    permission_classes = [IsAuthenticated, LectureTousEcritureAdminGestionnaire]

    def get_queryset(self):
        qs = super().get_queryset()
        p = self.request.query_params
        if p.get("produit"):
            qs = qs.filter(produit_id=p["produit"])
        if p.get("entrepot"):
            qs = qs.filter(Q(entrepot_source_id=p["entrepot"]) | Q(entrepot_destination_id=p["entrepot"]))
        return qs

class AlerteViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = AlerteSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = Alerte.objects.select_related("produit", "entrepot")
        statut = self.request.query_params.get("statut")
        if statut:
            qs = qs.filter(statut=statut.upper())
        return qs

class ValorisationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        data = calculer_valorisation(
            entrepot_id=request.query_params.get("entrepot"),
            categorie_id=request.query_params.get("categorie"),
        )
        return Response(data)

class ValorisationExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        entrepot_id = request.query_params.get("entrepot") or None
        categorie_id = request.query_params.get("categorie") or None
        contenu = generer_classeur(entrepot_id=entrepot_id, categorie_id=categorie_id)
        reponse = HttpResponse(
            contenu,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        reponse["Content-Disposition"] = 'attachment; filename="valorisation_stock.xlsx"'
        return reponse

class PrevisionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            fenetre = int(request.query_params.get("fenetre", 7))
            horizon = int(request.query_params.get("horizon", 7))
        except ValueError:
            return Response(
                {"detail": "fenetre et horizon doivent etre des entiers."},
                status=400,
            )
        if fenetre < 1 or horizon < 1:
            return Response(
                {"detail": "fenetre et horizon doivent etre superieurs a 0."},
                status=400,
            )
        entrepot_id = request.query_params.get("entrepot") or None
        return Response(calculer_previsions(entrepot_id, fenetre, horizon))

class RotationView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        params = request.query_params
        aujourdhui = timezone.localdate()
        try:
            fin = date.fromisoformat(params.get("date_fin") or aujourdhui.isoformat())
            debut = date.fromisoformat(
                params.get("date_debut") or (fin - timedelta(days=29)).isoformat()
            )
            entrepot = int(params["entrepot"]) if params.get("entrepot") else None
            categorie = int(params["categorie"]) if params.get("categorie") else None
        except ValueError:
            return Response({"detail": "Paramètre invalide."}, status=400)

        if debut > fin:
            return Response({"detail": "date_debut est après date_fin."}, status=400)
        if fin > aujourdhui:
            return Response({"detail": "date_fin est dans le futur."}, status=400)

        return Response(calculer_rotation(debut, fin, entrepot, categorie))
