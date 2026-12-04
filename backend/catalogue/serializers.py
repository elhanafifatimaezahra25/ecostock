from rest_framework import serializers
from .models import Categorie, Produit


class CategorieSerializer(serializers.ModelSerializer):
    class Meta:
        model = Categorie
        fields = "__all__"


class ProduitSerializer(serializers.ModelSerializer):
    categorie_nom = serializers.ReadOnlyField(source="categorie.nom")
    fournisseur_nom = serializers.ReadOnlyField(source="fournisseur.nom")
    prix_unitaire = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0)

    class Meta:
        model = Produit
        fields = ["id", "reference", "nom", "categorie", "categorie_nom",
                  "fournisseur", "fournisseur_nom", "prix_unitaire", "seuil_minimum"]