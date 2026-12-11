from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Alerte, MouvementStock, Stock, Transfert
from .services import effectuer_transfert, enregistrer_mouvement


class MouvementStockSerializer(serializers.ModelSerializer):
    produit_nom = serializers.ReadOnlyField(source="produit.nom")
    entrepot_nom = serializers.ReadOnlyField(source="entrepot.nom")

    class Meta:
        model = MouvementStock
        fields = ["id", "produit", "produit_nom", "entrepot", "entrepot_nom",
                  "type_mouvement", "quantite", "date_mouvement", "remarque", "utilisateur", "transfert"]
        read_only_fields = ["id", "date_mouvement", "utilisateur", "transfert"]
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

class TransfertSerializer(serializers.ModelSerializer):
    produit_nom = serializers.ReadOnlyField(source="produit.nom")
    entrepot_source_nom = serializers.ReadOnlyField(source="entrepot_source.nom")
    entrepot_destination_nom = serializers.ReadOnlyField(source="entrepot_destination.nom")
    mouvements = MouvementStockSerializer(many=True, read_only=True)

    class Meta:
        model = Transfert
        fields = ["id", "produit", "produit_nom",
                  "entrepot_source", "entrepot_source_nom",
                  "entrepot_destination", "entrepot_destination_nom",
                  "quantite", "date_transfert", "remarque", "utilisateur", "mouvements"]
        read_only_fields = ["id", "date_transfert", "utilisateur", "mouvements"]
        extra_kwargs = {"quantite": {"min_value": 1}}

    def create(self, validated_data):
        try:
            return effectuer_transfert(
                produit=validated_data["produit"],
                entrepot_source=validated_data["entrepot_source"],
                entrepot_destination=validated_data["entrepot_destination"],
                quantite=validated_data["quantite"],
                remarque=validated_data.get("remarque", ""),
                utilisateur=self.context["request"].user,
            )
        except DjangoValidationError as e:
            raise serializers.ValidationError({"detail": e.messages})

class AlerteSerializer(serializers.ModelSerializer):
    produit_nom = serializers.ReadOnlyField(source="produit.nom")
    produit_reference = serializers.ReadOnlyField(source="produit.reference")
    entrepot_nom = serializers.ReadOnlyField(source="entrepot.nom")

    class Meta:
        model = Alerte
        fields = ["id", "produit", "produit_reference", "produit_nom",
                  "entrepot", "entrepot_nom", "quantite_declenchement",
                  "seuil", "statut", "date_creation", "date_resolution"]