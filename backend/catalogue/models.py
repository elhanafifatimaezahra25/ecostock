from django.db import models


class Categorie(models.Model):
    nom = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nom


class Produit(models.Model):
    reference = models.CharField(max_length=50, unique=True)
    nom = models.CharField(max_length=150)
    categorie = models.ForeignKey(Categorie, on_delete=models.PROTECT, related_name="produits")
    fournisseur = models.ForeignKey("referentiel.Fournisseur", null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="produits")
    prix_unitaire = models.DecimalField(max_digits=10, decimal_places=2)
    seuil_minimum = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.reference} - {self.nom}"

# Create your models here.
