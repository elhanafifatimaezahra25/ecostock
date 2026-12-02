from django.db import models


class Entrepot(models.Model):
    code = models.CharField(max_length=20, unique=True)
    nom = models.CharField(max_length=100)
    adresse = models.CharField(max_length=255, blank=True)
    ville = models.CharField(max_length=100, blank=True)
    actif = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.code} - {self.nom}"


class Fournisseur(models.Model):
    nom = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    telephone = models.CharField(max_length=30, blank=True)
    adresse = models.CharField(max_length=255, blank=True)
    delai_livraison_jours = models.PositiveIntegerField(default=7)
    actif = models.BooleanField(default=True)

    def __str__(self):
        return self.nom