from django.db import transaction
from rest_framework import serializers
from .models import BonCommande, LigneCommande


class LigneCommandeSerializer(serializers.ModelSerializer):
    produit_nom = serializers.CharField(source="produit.nom", read_only=True)
    montant = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = LigneCommande
        fields = ["id", "produit", "produit_nom", "quantite", "prix_unitaire", "montant"]
        extra_kwargs = {"prix_unitaire": {"required": False}}


class BonCommandeSerializer(serializers.ModelSerializer):
    lignes = LigneCommandeSerializer(many=True)
    fournisseur_nom = serializers.CharField(source="fournisseur.nom", read_only=True)
    entrepot_nom = serializers.CharField(source="entrepot.nom", read_only=True)
    total = serializers.DecimalField(max_digits=12, decimal_places=2, read_only=True)

    class Meta:
        model = BonCommande
        fields = ["id", "numero", "statut", "fournisseur", "fournisseur_nom", "entrepot", "entrepot_nom",
                  "date_creation", "date_envoi", "date_reception", "alerte", "lignes", "total"]
        read_only_fields = ["numero", "statut", "date_creation", "date_envoi", "date_reception", "alerte"]

    def validate_lignes(self, lignes):
        if not lignes:
            raise serializers.ValidationError("Un bon de commande doit contenir au moins une ligne.")
        return lignes

    def _creer_lignes(self, bon, lignes):
        for ligne in lignes:
            ligne.setdefault("prix_unitaire", ligne["produit"].prix_unitaire)
            LigneCommande.objects.create(bon=bon, **ligne)

    @transaction.atomic
    def create(self, validated_data):
        lignes = validated_data.pop("lignes")
        bon = BonCommande.objects.create(cree_par=self.context["request"].user, **validated_data)
        self._creer_lignes(bon, lignes)
        return bon

    @transaction.atomic
    def update(self, instance, validated_data):
        if instance.statut != BonCommande.Statut.BROUILLON:
            raise serializers.ValidationError("Seul un bon en brouillon peut être modifié.")
        lignes = validated_data.pop("lignes", None)
        for champ, valeur in validated_data.items():
            setattr(instance, champ, valeur)
        instance.save()
        if lignes is not None:
            instance.lignes.all().delete()
            self._creer_lignes(instance, lignes)
        return instance
