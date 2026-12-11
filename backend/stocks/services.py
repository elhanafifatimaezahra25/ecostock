import logging

from django.core.exceptions import ValidationError
from django.db import transaction

from .models import MouvementStock, Stock, Transfert

logger = logging.getLogger(__name__)


def _declencher_verification(produit_id, entrepot_id):
    from .tasks import verifier_seuil_task  # import local : evite l'import circulaire
    try:
        verifier_seuil_task.delay(produit_id, entrepot_id)
    except Exception:
        logger.exception("Celery indisponible, la tache beat rattrapera")


@transaction.atomic
def enregistrer_mouvement(*, produit, entrepot, type_mouvement, quantite, remarque="", utilisateur=None, transfert=None):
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

    mouvement = MouvementStock.objects.create(
        produit=produit, entrepot=entrepot, type_mouvement=type_mouvement,
        quantite=quantite, remarque=remarque, utilisateur=utilisateur,
        transfert=transfert,
    )

    produit_id = produit.id
    entrepot_id = entrepot.id
    transaction.on_commit(
        lambda: _declencher_verification(produit_id, entrepot_id)
    )
    return mouvement

@transaction.atomic
def effectuer_transfert(*, produit, entrepot_source, entrepot_destination, quantite, remarque="", utilisateur=None, transfert=None):
    if quantite <= 0:
        raise ValidationError("La quantite doit etre positive.")
    if entrepot_source.pk == entrepot_destination.pk:
        raise ValidationError("L'entrepot source et l'entrepot destination doivent etre differents.")
    if not entrepot_destination.actif:
        raise ValidationError("L'entrepot destination est inactif.")

    transfert = Transfert.objects.create(
        produit=produit,
        entrepot_source=entrepot_source,
        entrepot_destination=entrepot_destination,
        quantite=quantite,
        remarque=remarque,
        utilisateur=utilisateur,
    )

    # Si la sortie echoue (stock insuffisant), l'exception annule toute la transaction,
    # y compris la creation du Transfert.
    enregistrer_mouvement(
        produit=produit, entrepot=entrepot_source, type_mouvement=MouvementStock.SORTIE,
        quantite=quantite, remarque=remarque, utilisateur=utilisateur, transfert=transfert,
    )
    enregistrer_mouvement(
        produit=produit, entrepot=entrepot_destination, type_mouvement=MouvementStock.ENTREE,
        quantite=quantite, remarque=remarque, utilisateur=utilisateur, transfert=transfert,
    )
    transaction.on_commit(
        lambda: _declencher_verification(produit.pk, entrepot.pk)
    )
    return transfert