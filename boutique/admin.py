from django.contrib import admin
from .models import (
    Categorie, Produit, Client, Vente, LigneVente,
    Fournisseur, Achat,
    Partenaire, Commission, PaiementPartenaire
)

# ---------------------------
# CATEGORIE
# ---------------------------
@admin.register(Categorie)
class CategorieAdmin(admin.ModelAdmin):
    list_display = ['nom', 'description', 'created_at']
    search_fields = ['nom']
    list_filter = ['created_at']


# ---------------------------
# FOURNISSEUR
# ---------------------------
@admin.register(Fournisseur)
class FournisseurAdmin(admin.ModelAdmin):
    list_display = ['nom', 'contact', 'telephone', 'email']
    search_fields = ['nom', 'contact', 'telephone']
    list_filter = ['created_at']


# ---------------------------
# PRODUIT
# ---------------------------
@admin.register(Produit)
class ProduitAdmin(admin.ModelAdmin):
    list_display = [
        'nom',
        'categorie',
        'prix_achat',
        'prix_vente',
        'quantite_stock',
        'seuil_alerte',
        'fournisseur',
        'created_at'
    ]
    search_fields = ['nom', 'code_barre']
    list_filter = ['categorie', 'fournisseur']
    list_editable = ['prix_achat', 'prix_vente', 'quantite_stock']


# ---------------------------
# CLIENT
# ---------------------------
@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['nom', 'prenom', 'email', 'telephone']
    search_fields = ['nom', 'prenom', 'email']


# ---------------------------
# LIGNE VENTE INLINE
# ---------------------------
class LigneVenteInline(admin.TabularInline):
    model = LigneVente
    extra = 0


# ---------------------------
# VENTE
# ---------------------------
@admin.register(Vente)
class VenteAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'client',
        'partenaire',  # 🔥 AJOUT
        'total',
        'mode_paiement',
        'date_vente'
    ]
    search_fields = ['id']
    list_filter = ['mode_paiement', 'date_vente']
    inlines = [LigneVenteInline]


# ---------------------------
# ACHAT
# ---------------------------
@admin.register(Achat)
class AchatAdmin(admin.ModelAdmin):
    list_display = [
        'id',
        'produit',
        'fournisseur',
        'quantite',
        'prix_unitaire',
        'montant_total',
        'mode_paiement',
        'reste_a_payer',
        'date_achat'
    ]
    search_fields = ['produit__nom', 'fournisseur__nom']
    list_filter = ['mode_paiement', 'date_achat']


# ===========================
# 🔥 NOUVELLES PARTIES
# ===========================

# ---------------------------
# PARTENAIRE
# ---------------------------
@admin.register(Partenaire)
class PartenaireAdmin(admin.ModelAdmin):
    list_display = ['nom', 'code', 'type_partenaire', 'pourcentage', 'actif']
    search_fields = ['nom', 'code']
    list_filter = ['type_partenaire', 'actif']


# ---------------------------
# COMMISSION
# ---------------------------
@admin.register(Commission)
class CommissionAdmin(admin.ModelAdmin):
    list_display = [
        'partenaire',
        'vente',
        'montant_vente',
        'montant_commission',
        'statut',
        'date'
    ]
    list_filter = ['statut', 'date']
    search_fields = ['partenaire__nom']


# ---------------------------
# PAIEMENT PARTENAIRE
# ---------------------------
@admin.register(PaiementPartenaire)
class PaiementPartenaireAdmin(admin.ModelAdmin):
    list_display = [
        'partenaire',
        'montant',
        'date_paiement',
        'utilisateur'
    ]
    search_fields = ['partenaire__nom']