from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models


class BonCommande(models.Model):
    class Statut(models.TextChoices):
        BROUILLON = "BROUILLON", "Brouillon"
        ENVOYEE = "ENVOYEE", "Envoyée"
        RECUE = "RECUE", "Reçue"
        ANNULEE = "ANNULEE", "Annulée"

    numero = models.CharField(max_length=20, unique=True, null=True, blank=True)
    fournisseur = models.ForeignKey("referentiel.Fournisseur", on_delete=models.PROTECT, related_name="commandes")
    entrepot = models.ForeignKey("referentiel.Entrepot", on_delete=models.PROTECT, related_name="commandes")
    statut = models.CharField(max_length=10, choices=Statut.choices, default=Statut.BROUILLON)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_envoi = models.DateTimeField(null=True, blank=True)
    date_reception = models.DateTimeField(null=True, blank=True)
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                                 related_name="commandes")
    recu_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                 related_name="receptions")
    alerte = models.OneToOneField("stocks.Alerte", null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name="bon_commande")

    class Meta:
        ordering = ["-date_creation"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.numero:
            self.numero = f"BC-{self.date_creation:%Y}-{self.pk:04d}"
            super().save(update_fields=["numero"])

    @property
    def total(self):
        return sum((ligne.montant for ligne in self.lignes.all()), 0)

    def __str__(self):
        return self.numero or "Bon de commande"


class LigneCommande(models.Model):
    bon = models.ForeignKey(BonCommande, on_delete=models.CASCADE, related_name="lignes")
    produit = models.ForeignKey("catalogue.Produit", on_delete=models.PROTECT)
    quantite = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def montant(self):
        return self.quantite * self.prix_unitaire
