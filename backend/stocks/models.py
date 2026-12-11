from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Stock(models.Model):
    produit = models.ForeignKey("catalogue.Produit", on_delete=models.PROTECT, related_name="stocks")
    entrepot = models.ForeignKey("referentiel.Entrepot", on_delete=models.PROTECT, related_name="stocks")
    quantite = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["produit", "entrepot"], name="stock_unique_produit_entrepot"),
        ]

    def __str__(self):
        return f"{self.produit} @ {self.entrepot}: {self.quantite}"


class MouvementStock(models.Model):
    ENTREE = "ENTREE"
    SORTIE = "SORTIE"
    TYPES = [(ENTREE, "Entree"), (SORTIE, "Sortie")]

    produit = models.ForeignKey("catalogue.Produit", on_delete=models.PROTECT, related_name="mouvements")
    entrepot = models.ForeignKey("referentiel.Entrepot", on_delete=models.PROTECT, related_name="mouvements")
    type_mouvement = models.CharField(max_length=6, choices=TYPES)
    quantite = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    date_mouvement = models.DateTimeField(auto_now_add=True)
    remarque = models.CharField(max_length=255, blank=True)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="+")
    transfert = models.ForeignKey("stocks.Transfert", null=True, blank=True, on_delete=models.PROTECT, related_name="mouvements")

    class Meta:
        ordering = ["-date_mouvement"]

class Transfert(models.Model):
    produit = models.ForeignKey("catalogue.Produit", on_delete=models.PROTECT, related_name="transferts")
    entrepot_source = models.ForeignKey("referentiel.Entrepot", on_delete=models.PROTECT, related_name="transferts_sortants")
    entrepot_destination = models.ForeignKey("referentiel.Entrepot", on_delete=models.PROTECT, related_name="transferts_entrants")
    quantite = models.PositiveIntegerField()
    date_transfert = models.DateTimeField(auto_now_add=True)
    remarque = models.CharField(max_length=255, blank=True)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ["-date_transfert"]

class Alerte(models.Model):
    class Statut(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        RESOLUE = "RESOLUE", "Resolue"

    produit = models.ForeignKey(
        "catalogue.Produit", on_delete=models.CASCADE, related_name="alertes"
    )
    entrepot = models.ForeignKey(
        "referentiel.Entrepot", on_delete=models.CASCADE, related_name="alertes"
    )
    quantite_declenchement = models.IntegerField()
    seuil = models.IntegerField()
    statut = models.CharField(
        max_length=10, choices=Statut.choices, default=Statut.ACTIVE
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    date_resolution = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-date_creation"]
        constraints = [
            models.UniqueConstraint(
                fields=["produit", "entrepot"],
                condition=Q(statut="ACTIVE"),
                name="alerte_active_unique_par_produit_entrepot",
            )
        ]

    def __str__(self):
        return f"Alerte {self.produit} / {self.entrepot} ({self.statut})"
# Create your models here.
