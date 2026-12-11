from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Alerte, Stock


def verifier_seuil(produit, entrepot):
    """Cree une alerte si stock < seuil, resout l'alerte active sinon.
    Retourne l'alerte creee, ou None."""
    stock = Stock.objects.filter(produit=produit, entrepot=entrepot).first()
    quantite = stock.quantite if stock else 0
    seuil = produit.seuil_minimum

    active = Alerte.objects.filter(
        produit=produit, entrepot=entrepot, statut=Alerte.Statut.ACTIVE
    ).first()

    if quantite < seuil:
        if active is not None:
            return None  # deja signale, pas de doublon
        try:
            with transaction.atomic():
                return Alerte.objects.create(
                    produit=produit,
                    entrepot=entrepot,
                    quantite_declenchement=quantite,
                    seuil=seuil,
                )
        except IntegrityError:
            return None  # une autre requete l'a creee entre-temps
    if active is not None:
        active.statut = Alerte.Statut.RESOLUE
        active.date_resolution = timezone.now()
        active.save(update_fields=["statut", "date_resolution"])
    return None


def verifier_tous_les_stocks():
    for stock in Stock.objects.select_related("produit", "entrepot"):
        verifier_seuil(stock.produit, stock.entrepot)