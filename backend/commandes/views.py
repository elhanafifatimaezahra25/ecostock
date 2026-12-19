from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from stocks.models import Alerte, MouvementStock
from stocks.services import enregistrer_mouvement
from users.permissions import IsGestionnaireOrAdmin
from .models import BonCommande, LigneCommande
from .pdf import generer_bon_livraison, numero_livraison
from .serializers import BonCommandeSerializer

Statut = BonCommande.Statut


def erreur(message):
    return Response({"detail": message}, status=status.HTTP_400_BAD_REQUEST)


class BonCommandeViewSet(viewsets.ModelViewSet):
    serializer_class = BonCommandeSerializer
    permission_classes = [IsGestionnaireOrAdmin]

    def get_queryset(self):
        qs = BonCommande.objects.select_related("fournisseur", "entrepot").prefetch_related("lignes__produit")
        statut = self.request.query_params.get("statut")
        return qs.filter(statut=statut) if statut else qs

    def destroy(self, request, *args, **kwargs):
        if self.get_object().statut != Statut.BROUILLON:
            return erreur("Seul un bon en brouillon peut être supprimé.")
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def envoyer(self, request, pk=None):
        bon = self.get_object()
        if bon.statut != Statut.BROUILLON:
            return erreur("Seul un bon en brouillon peut être envoyé.")
        bon.statut = Statut.ENVOYEE
        bon.date_envoi = timezone.now()
        bon.save()
        return Response(self.get_serializer(bon).data)

    @action(detail=True, methods=["post"])
    def annuler(self, request, pk=None):
        bon = self.get_object()
        if bon.statut not in (Statut.BROUILLON, Statut.ENVOYEE):
            return erreur("Ce bon ne peut plus être annulé.")
        bon.statut = Statut.ANNULEE
        bon.alerte = None  # l'alerte redevient disponible pour un nouveau bon
        bon.save()
        return Response(self.get_serializer(bon).data)

    @action(detail=True, methods=["post"])
    def receptionner(self, request, pk=None):
        with transaction.atomic():
            # Verrou de ligne : deux clics simultanés ne peuvent pas réceptionner deux fois
            bon = BonCommande.objects.select_for_update().get(pk=self.get_object().pk)
            if bon.statut != Statut.ENVOYEE:
                return erreur("Seul un bon envoyé peut être réceptionné.")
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

    @action(detail=False, methods=["post"], url_path="depuis-alerte")
    def depuis_alerte(self, request):
        """Crée un bon de commande brouillon à partir d'une alerte de seuil (contrat ECO-13)."""
        with transaction.atomic():
            alerte = get_object_or_404(
                Alerte.objects.select_for_update(),
                pk=request.data.get("alerte_id"),
            )
            if alerte.statut != Alerte.Statut.ACTIVE:
                return erreur("Cette alerte n'est plus active.")
            if BonCommande.objects.filter(alerte=alerte).exists():
                return erreur("Un bon de commande est déjà en cours pour cette alerte.")
            produit = alerte.produit
            if produit.fournisseur is None:
                return erreur(f"Le produit {produit.reference} n'a pas de fournisseur.")

            quantite = request.data.get("quantite")
            if quantite in (None, ""):
                quantite = max(2 * alerte.seuil - alerte.quantite_declenchement, alerte.seuil, 1)
            try:
                quantite = int(quantite)
            except (TypeError, ValueError):
                return erreur("Quantité invalide.")
            if quantite < 1:
                return erreur("La quantité doit être au moins 1.")

            bon = BonCommande.objects.create(
                fournisseur=produit.fournisseur,
                entrepot=alerte.entrepot,
                alerte=alerte,
                cree_par=request.user,
            )
            LigneCommande.objects.create(bon=bon, produit=produit, quantite=quantite,
                                         prix_unitaire=produit.prix_unitaire)
        return Response(self.get_serializer(bon).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path="bon-livraison")
    def bon_livraison(self, request, pk=None):
        """Télécharge le bon de livraison PDF d'une commande reçue (ECO-23)."""
        bon = self.get_object()
        if bon.statut != Statut.RECUE:
            return erreur("Le bon de livraison n'existe que pour une commande reçue.")
        reponse = HttpResponse(generer_bon_livraison(bon), content_type="application/pdf")
        reponse["Content-Disposition"] = f'attachment; filename="bon-livraison-{numero_livraison(bon)}.pdf"'
        return reponse
