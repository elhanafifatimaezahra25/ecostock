from django.contrib import admin
from .models import Categorie, Produit

admin.site.register(Categorie)


@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = ("reference", "nom", "categorie", "fournisseur", "prix_unitaire", "seuil_minimum")
    list_filter = ("categorie", "fournisseur")