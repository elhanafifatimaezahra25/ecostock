from django.db.models import Sum

from .models import MouvementStock, Stock


def _total(mouvements):
    return mouvements.aggregate(total=Sum("quantite"))["total"] or 0


def _solde(mouvements):
    """Entrées moins sorties (transferts compris)."""
    entrees = _total(mouvements.filter(type_mouvement="ENTREE"))
    sorties = _total(mouvements.filter(type_mouvement="SORTIE"))
    return entrees - sorties


def calculer_rotation(date_debut, date_fin, entrepot_id=None, categorie_id=None):
    stocks = Stock.objects.select_related("produit", "entrepot").order_by(
        "produit__reference", "entrepot__code"
    )
    if entrepot_id:
        stocks = stocks.filter(entrepot_id=entrepot_id)
    if categorie_id:
        stocks = stocks.filter(produit__categorie_id=categorie_id)

    nb_jours = (date_fin - date_debut).days + 1
    resultats = []

    for stock in stocks:
        mouvements = MouvementStock.objects.filter(
            produit=stock.produit, entrepot=stock.entrepot
        )
        apres = mouvements.filter(date_mouvement__date__gt=date_fin)
        periode = mouvements.filter(
            date_mouvement__date__range=(date_debut, date_fin)
        )

        stock_fin = stock.quantite - _solde(apres)
        stock_debut = stock_fin - _solde(periode)
        sorties = _total(
            periode.filter(type_mouvement="SORTIE", transfert__isnull=True)
        )
        stock_moyen = (stock_debut + stock_fin) / 2

        rotation = None
        if stock_moyen:
            rotation = round(float(sorties) / float(stock_moyen), 2)

        couverture = None
        if sorties:
            couverture = round(float(stock_fin) * nb_jours / float(sorties), 1)

        resultats.append(
            {
                "produit": stock.produit.id,
                "reference": stock.produit.reference,
                "produit_nom": stock.produit.nom,
                "entrepot": stock.entrepot.id,
                "entrepot_code": stock.entrepot.code,
                "stock_debut": stock_debut,
                "stock_fin": stock_fin,
                "sorties": sorties,
                "rotation": rotation,
                "couverture_jours": couverture,
            }
        )

    return resultats