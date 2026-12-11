from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from stocks.models import MouvementStock
from stocks.services import enregistrer_mouvement
from users.permissions import IsGestionnaireOrAdmin
from .models import BonCommande
from .serializers import BonCommandeSerializer

Statut = BonCommande.Statut


class BonCommandeViewSet(viewsets.ModelViewSet):
    serializer_class = BonCommandeSerializer
    permission_classes = [IsGestionnaireOrAdmin]

    def get_queryset(self):
        qs = BonCommande.objects.select_related("fournisseur", "entrepot").prefetch_related("lignes__produit")
        statut = self.request.query_params.get("statut")
        return qs.filter(statut=statut) if statut else qs

    def destroy(self, request, *args, **kwargs):
        if self.get_object().statut != Statut.BROUILLON:
            return Response({"detail": "Seul un bon en brouillon peut être supprimé."},
                            status=status.HTTP_400_BAD_REQUEST)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def envoyer(self, request, pk=None):
        bon = self.get_object()
        if bon.statut != Statut.BROUILLON:
            return Response({"detail": "Seul un bon en brouillon peut être envoyé."},
                            status=status.HTTP_400_BAD_REQUEST)
        bon.statut = Statut.ENVOYEE
        bon.date_envoi = timezone.now()
        bon.save()
        return Response(self.get_serializer(bon).data)

    @action(detail=True, methods=["post"])
    def annuler(self, request, pk=None):
        bon = self.get_object()
        if bon.statut not in (Statut.BROUILLON, Statut.ENVOYEE):
            return Response({"detail": "Ce bon ne peut plus être annulé."},
                            status=status.HTTP_400_BAD_REQUEST)
        bon.statut = Statut.ANNULEE
        bon.save()
        return Response(self.get_serializer(bon).data)

    @action(detail=True, methods=["post"])
    def receptionner(self, request, pk=None):
        with transaction.atomic():
            # Verrou de ligne : deux clics simultanés ne peuvent pas réceptionner deux fois
            bon = BonCommande.objects.select_for_update().get(pk=self.get_object().pk)
            if bon.statut != Statut.ENVOYEE:
                return Response({"detail": "Seul un bon envoyé peut être réceptionné."},
                                status=status.HTTP_400_BAD_REQUEST)
            for ligne in bon.lignes.select_related("produit"):
                enregistrer_mouvement(
                    produit=ligne.produit,
                    entrepot=bon.entrepot,
                    type_mouvement=MouvementStock.ENTREE,
                    quantite=ligne.quantite,
                    remarque=f"Réception {bon.numero}",
                    utilisateur=request.user,
                )
            bon.statut = Statut.RECUE
            bon.date_reception = timezone.now()
            bon.recu_par = request.user
            bon.save()
        return Response(self.get_serializer(bon).data)