from datetime import timedelta

from django.db.models import Sum
from django.utils import timezone

from catalogue.models import Produit

from .models import MouvementStock, Stock


def calculer_previsions(entrepot_id=None, fenetre=7, horizon=7):
    """Prévision par moyenne mobile des sorties sur `fenetre` jours,
    projetée sur `horizon` jours. Trié par couverture croissante."""
    debut = timezone.now() - timedelta(days=fenetre)

    sorties = MouvementStock.objects.filter(
        type_mouvement=MouvementStock.SORTIE,
        date_mouvement__gte=debut,
        transfert__isnull=True,
    )
    stocks = Stock.objects.all()
    if entrepot_id:
        sorties = sorties.filter(entrepot_id=entrepot_id)
        stocks = stocks.filter(entrepot_id=entrepot_id)

    total_sorties = dict(
        sorties.order_by().values_list("produit_id").annotate(t=Sum("quantite"))
    )
    total_stock = dict(
        stocks.order_by().values_list("produit_id").annotate(t=Sum("quantite"))
    )

    resultats = []
    for produit in Produit.objects.all():
        sortie = total_sorties.get(produit.id, 0)
        stock = total_stock.get(produit.id, 0)
        moyenne = sortie / fenetre
        couverture = round(stock / moyenne, 1) if moyenne > 0 else None
        resultats.append(
            {
                "produit_id": produit.id,
                "reference": produit.reference,
                "nom": produit.nom,
                "stock_actuel": stock,
                "consommation_moyenne": round(moyenne, 2),
                "quantite_prevue": round(moyenne * horizon, 2),
                "jours_couverture": couverture,
                "rupture_probable": couverture is not None and couverture < horizon,
            }
        )

    resultats.sort(
        key=lambda r: (r["jours_couverture"] is None, r["jours_couverture"] or 0)
    )
    return resultats