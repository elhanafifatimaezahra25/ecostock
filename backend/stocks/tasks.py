from celery import shared_task

from catalogue.models import Produit
from referentiel.models import Entrepot

from .alertes import verifier_seuil, verifier_tous_les_stocks


@shared_task
def verifier_seuil_task(produit_id, entrepot_id):
    produit = Produit.objects.get(pk=produit_id)
    entrepot = Entrepot.objects.get(pk=entrepot_id)
    verifier_seuil(produit, entrepot)


@shared_task
def verifier_tous_les_seuils():
    verifier_tous_les_stocks()