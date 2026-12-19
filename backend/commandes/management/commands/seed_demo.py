"""Données de démonstration EcoStock (ECO-25).

Lancée automatiquement par docker compose au démarrage du backend.
Idempotente : on peut la relancer sans créer de doublons.
"""
from django.core.management.base import BaseCommand
from django.db import transaction

from catalogue.models import Categorie, Produit
from referentiel.models import Entrepot, Fournisseur
from stocks.models import MouvementStock, Stock
from stocks.services import enregistrer_mouvement
from users.models import User

UTILISATEURS = [
    # (username, mot de passe de démo, rôle, superuser)
    ("admin", "admin123", "ADMIN", True),
    ("gestionnaire", "gestion123", "GESTIONNAIRE", False),
    ("responsable", "resp123", "RESPONSABLE", False),
]

ENTREPOTS = [
    ("ENT-01", "Entrepôt Meknès", "Meknès"),
    ("ENT-02", "Entrepôt Fès", "Fès"),
    ("ENT-03", "Entrepôt Casablanca", "Casablanca"),
]

FOURNISSEURS = [
    ("CâbleMaroc", "contact@cablemaroc.ma", "0535 11 22 33", 5),
    ("ElectroFès", "ventes@electrofes.ma", "0535 44 55 66", 7),
    ("Atlas Emballage", "commandes@atlas-emballage.ma", "0522 77 88 99", 3),
]

# (référence, nom, catégorie, fournisseur, prix, seuil, stocks par entrepôt)
PRODUITS = [
    ("P-001", "Palette de câbles", "Câbles", "CâbleMaroc", 120, 10, {"ENT-01": 12, "ENT-02": 30}),
    ("P-002", "Câble cuivre 2,5 mm² (100 m)", "Câbles", "CâbleMaroc", 450, 5, {"ENT-01": 20, "ENT-03": 15}),
    ("P-003", "Gaine électrique 25 mm (50 m)", "Câbles", "CâbleMaroc", 85.5, 8, {"ENT-02": 25}),
    ("P-004", "Disjoncteur 16 A", "Électricité", "ElectroFès", 65, 20, {"ENT-01": 60, "ENT-02": 40}),
    ("P-005", "Tableau électrique 3 rangées", "Électricité", "ElectroFès", 780, 3, {"ENT-03": 10}),
    ("P-006", "Prise murale double", "Électricité", "ElectroFès", 32, 30, {"ENT-01": 80, "ENT-03": 50}),
    ("P-007", "Carton double cannelure 60×40", "Emballage", "Atlas Emballage", 9.5, 100, {"ENT-02": 400}),
    ("P-008", "Film étirable 500 mm", "Emballage", "Atlas Emballage", 48, 25, {"ENT-01": 40, "ENT-02": 35}),
]


class Command(BaseCommand):
    help = "Crée les données de démonstration (utilisateurs, entrepôts, fournisseurs, produits, stocks)."

    @transaction.atomic
    def handle(self, *args, **options):
        for username, mot_de_passe, role, superuser in UTILISATEURS:
            user, cree = User.objects.get_or_create(username=username, defaults={"role": role})
            if cree:
                user.set_password(mot_de_passe)
                user.is_staff = user.is_superuser = superuser
                user.save()

        entrepots = {}
        for code, nom, ville in ENTREPOTS:
            entrepots[code], _ = Entrepot.objects.get_or_create(code=code, defaults={"nom": nom, "ville": ville})

        fournisseurs = {}
        for nom, email, tel, delai in FOURNISSEURS:
            fournisseurs[nom], _ = Fournisseur.objects.get_or_create(
                nom=nom, defaults={"email": email, "telephone": tel, "delai_livraison_jours": delai})

        admin = User.objects.get(username="admin")
        stocks_crees = 0
        for ref, nom, categorie, fournisseur, prix, seuil, stocks in PRODUITS:
            cat, _ = Categorie.objects.get_or_create(nom=categorie)
            produit, _ = Produit.objects.get_or_create(reference=ref, defaults={
                "nom": nom, "categorie": cat, "fournisseur": fournisseurs[fournisseur],
                "prix_unitaire": prix, "seuil_minimum": seuil})
            for code, quantite in stocks.items():
                deja = (Stock.objects.filter(produit=produit, entrepot=entrepots[code]).exists()
                        or MouvementStock.objects.filter(produit=produit, entrepot=entrepots[code]).exists())
                if not deja:
                    enregistrer_mouvement(produit=produit, entrepot=entrepots[code],
                                          type_mouvement=MouvementStock.ENTREE, quantite=quantite,
                                          remarque="Stock initial (démo)", utilisateur=admin)
                    stocks_crees += 1

        self.stdout.write(self.style.SUCCESS(
            f"Données de démo prêtes ({stocks_crees} stock(s) initial(aux) créé(s)). "
            "Comptes : admin/admin123, gestionnaire/gestion123, responsable/resp123"))
