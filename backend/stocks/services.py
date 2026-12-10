from django.core.exceptions import ValidationError
from django.db import transaction

from .models import MouvementStock, Stock


@transaction.atomic
def enregistrer_mouvement(*, produit, entrepot, type_mouvement, quantite, remarque="", utilisateur=None):
    if quantite <= 0:
        raise ValidationError("La quantite doit etre positive.")

    stock, _ = Stock.objects.select_for_update().get_or_create(produit=produit, entrepot=entrepot)

    if type_mouvement == MouvementStock.SORTIE:
        if quantite > stock.quantite:
            raise ValidationError(f"Stock insuffisant : {stock.quantite} disponible(s).")
        stock.quantite -= quantite
    else:
        stock.quantite += quantite
    stock.save()

    return MouvementStock.objects.create(
        produit=produit, entrepot=entrepot, type_mouvement=type_mouvement,
        quantite=quantite, remarque=remarque, utilisateur=utilisateur,
    )