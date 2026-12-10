from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import MouvementStock, Stock
from .services import enregistrer_mouvement


class MouvementStockSerializer(serializers.ModelSerializer):
    produit_nom = serializers.ReadOnlyField(source="produit.nom")
    entrepot_nom = serializers.ReadOnlyField(source="entrepot.nom")

    class Meta:
        model = MouvementStock
        fields = ["id", "produit", "produit_nom", "entrepot", "entrepot_nom",
                  "type_mouvement", "quantite", "date_mouvement", "remarque", "utilisateur"]
        read_only_fields = ["id", "date_mouvement", "utilisateur"]
        extra_kwargs = {"quantite": {"min_value": 1}}

    def create(self, validated_data):
        try:
            return enregistrer_mouvement(
                **validated_data, utilisateur=self.context["request"].user
            )
        except DjangoValidationError as e:
            raise serializers.ValidationError({"detail": e.messages})


class StockSerializer(serializers.ModelSerializer):
    produit_reference = serializers.ReadOnlyField(source="produit.reference")
    produit_nom = serializers.ReadOnlyField(source="produit.nom")
    entrepot_nom = serializers.ReadOnlyField(source="entrepot.nom")
    seuil_minimum = serializers.ReadOnlyField(source="produit.seuil_minimum")

    class Meta:
        model = Stock
        fields = ["id", "produit", "produit_reference", "produit_nom",
                  "entrepot", "entrepot_nom", "quantite", "seuil_minimum"]