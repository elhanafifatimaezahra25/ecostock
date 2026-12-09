from django.contrib import admin
from .models import BonCommande, LigneCommande


class LigneInline(admin.TabularInline):
    model = LigneCommande
    extra = 1


@admin.register(BonCommande)
class BonCommandeAdmin(admin.ModelAdmin):
    list_display = ("numero", "fournisseur", "entrepot", "statut", "date_creation")
    list_filter = ("statut",)
    inlines = [LigneInline]