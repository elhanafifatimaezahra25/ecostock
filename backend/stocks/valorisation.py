from decimal import Decimal

from django.db.models import DecimalField, ExpressionWrapper, F, Sum

from .models import Stock

VALEUR = ExpressionWrapper(
    F("quantite") * F("produit__prix_unitaire"),
    output_field=DecimalField(max_digits=14, decimal_places=2),
)


def calculer_valorisation(entrepot_id=None, categorie_id=None):
    stocks = Stock.objects.select_related("produit", "entrepot")
    if entrepot_id:
        stocks = stocks.filter(entrepot_id=entrepot_id)
    if categorie_id:
        stocks = stocks.filter(produit__categorie_id=categorie_id)

    detail = [
        {
            "produit": s.produit.nom,
            "reference": s.produit.reference,
            "entrepot": s.entrepot.nom,
            "quantite": s.quantite,
            "prix_unitaire": s.produit.prix_unitaire,
            "valeur": s.quantite * s.produit.prix_unitaire,
        }
        for s in stocks.order_by("entrepot__nom", "produit__nom")
    ]

    par_entrepot = [
        {"entrepot": ligne["entrepot__nom"], "valeur": ligne["valeur"]}
        for ligne in stocks.values("entrepot__nom")
        .annotate(valeur=Sum(VALEUR))
        .order_by("entrepot__nom")
    ]

    total = stocks.aggregate(total=Sum(VALEUR))["total"] or Decimal("0.00")

    return {"total": total, "par_entrepot": par_entrepot, "detail": detail}