from django.contrib import admin
from .models import (
    Agence,
    ProfilUtilisateur,
    PointJournalier,
    PretAgence,
    RemboursementPret,
    AjoutFondsRoulement,
)


@admin.register(Agence)
class AgenceAdmin(admin.ModelAdmin):
    list_display = (
        'nom',
        'code',
        'ville',
        'telephone',
        'actif',
        'created_at',
    )
    search_fields = ('nom', 'code', 'ville', 'telephone')
    list_filter = ('actif', 'ville')


@admin.register(ProfilUtilisateur)
class ProfilUtilisateurAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'agence',
        'role',
    )
    search_fields = (
        'user__username',
        'user__first_name',
        'user__last_name',
        'agence__nom',
        'agence__code',
    )
    list_filter = ('role', 'agence')


@admin.register(PointJournalier)
class PointJournalierAdmin(admin.ModelAdmin):
    list_display = (
        'date_point',
        'agence',
        'utilisateur',
        'mtn',
        'orange',
        'moov',
        'wave',
        'especes',
        'fonds_total',
        'prets_envoyes',
        'prets_recus',
        'ajouts_fonds',
        'remboursements_envoyes',
        'remboursements_recus',
        'fonds_corrige',
        'fonds_veille',
        'ecart',
        'statut',
        'created_at',
    )
    search_fields = (
        'agence__nom',
        'agence__code',
        'utilisateur__username',
    )
    list_filter = (
        'agence',
        'statut',
        'date_point',
        'created_at',
    )
    readonly_fields = (
        'fonds_total',
        'prets_envoyes',
        'prets_recus',
        'ajouts_fonds',
        'remboursements_envoyes',
        'remboursements_recus',
        'fonds_corrige',
        'fonds_veille',
        'ecart',
        'statut',
        'created_at',
    )


@admin.register(PretAgence)
class PretAgenceAdmin(admin.ModelAdmin):
    list_display = (
        'reference',
        'agence_source',
        'agence_destination',
        'operateur',
        'montant',
        'statut',
        'date_creation',
        'date_validation',
    )
    search_fields = (
        'reference',
        'agence_source__nom',
        'agence_source__code',
        'agence_destination__nom',
        'agence_destination__code',
        'utilisateur_source__username',
        'utilisateur_destination__username',
    )
    list_filter = (
        'statut',
        'operateur',
        'agence_source',
        'agence_destination',
        'date_creation',
    )
    readonly_fields = (
        'reference',
        'date_creation',
        'date_validation',
        'pdf_source',
        'pdf_destination',
    )


@admin.register(RemboursementPret)
class RemboursementPretAdmin(admin.ModelAdmin):
    list_display = (
        'pret',
        'montant',
        'utilisateur',
        'date_remboursement',
    )
    search_fields = (
        'pret__reference',
        'utilisateur__username',
    )
    list_filter = (
        'date_remboursement',
        'pret__agence_source',
        'pret__agence_destination',
    )
    readonly_fields = (
        'date_remboursement',
    )


@admin.register(AjoutFondsRoulement)
class AjoutFondsRoulementAdmin(admin.ModelAdmin):
    list_display = (
        'agence',
        'utilisateur',
        'montant',
        'date_ajout',
    )
    search_fields = (
        'agence__nom',
        'utilisateur__username',
        'commentaire',
    )
    list_filter = (
        'agence',
        'date_ajout',
    )
    readonly_fields = (
        'date_ajout',
    )