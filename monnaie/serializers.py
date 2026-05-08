from decimal import Decimal
from django.db.models import Sum
from rest_framework import serializers

from .models import (
    Agence,
    ProfilUtilisateur,
    PointJournalier,
    PretAgence,
    RemboursementPret,
    AjoutFondsRoulement,
)


# ================================
# AGENCE
# ================================
class AgenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Agence
        fields = '__all__'


# ================================
# PROFIL
# ================================
class ProfilUtilisateurSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    agence_nom = serializers.CharField(source='agence.nom', read_only=True)

    class Meta:
        model = ProfilUtilisateur
        fields = [
            'id',
            'user',
            'username',
            'agence',
            'agence_nom',
            'role',
        ]


# ================================
# POINT JOURNALIER
# ================================
class PointJournalierSerializer(serializers.ModelSerializer):
    agence_nom = serializers.CharField(source='agence.nom', read_only=True)
    utilisateur_nom = serializers.CharField(source='utilisateur.username', read_only=True)

    class Meta:
        model = PointJournalier
        fields = '__all__'
        read_only_fields = [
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
        ]


# ================================
# PRET
# ================================
class PretAgenceSerializer(serializers.ModelSerializer):
    agence_source_nom = serializers.CharField(source='agence_source.nom', read_only=True)
    agence_destination_nom = serializers.CharField(source='agence_destination.nom', read_only=True)

    utilisateur_source_nom = serializers.CharField(source='utilisateur_source.username', read_only=True)
    utilisateur_destination_nom = serializers.CharField(source='utilisateur_destination.username', read_only=True)

    montant_rembourse = serializers.SerializerMethodField()
    reste_a_rembourser = serializers.SerializerMethodField()

    class Meta:
        model = PretAgence
        fields = [
            'id',
            'reference',

            'agence_source',
            'agence_source_nom',
            'agence_destination',
            'agence_destination_nom',

            'utilisateur_source',
            'utilisateur_source_nom',
            'utilisateur_destination',
            'utilisateur_destination_nom',

            'operateur',
            'montant',
            'motif',
            'statut',

            'date_creation',
            'date_validation',

            'montant_rembourse',
            'reste_a_rembourser',

            'pdf_source',
            'pdf_destination',
        ]

        # 🔥 LA CORRECTION EST ICI
        read_only_fields = [
            'agence_source',
            'utilisateur_source',
            'utilisateur_destination',
            'statut',
            'reference',
            'date_creation',
            'date_validation',
            'pdf_source',
            'pdf_destination',
            'montant_rembourse',
            'reste_a_rembourser',
        ]

    def get_montant_rembourse(self, obj):
        total = obj.remboursements.filter(
            statut='valide'
        ).aggregate(total=Sum('montant'))['total']

        return total or Decimal('0.00')

    def get_reste_a_rembourser(self, obj):
        total = obj.remboursements.filter(
            statut='valide'
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')

        reste = obj.montant - total
        return reste if reste > 0 else Decimal('0.00')
# ================================
# REMBOURSEMENT
# ================================
class RemboursementPretSerializer(serializers.ModelSerializer):
    pret_reference = serializers.CharField(source='pret.reference', read_only=True)

    agence_source_nom = serializers.CharField(source='pret.agence_source.nom', read_only=True)
    agence_destination_nom = serializers.CharField(source='pret.agence_destination.nom', read_only=True)

    utilisateur_nom = serializers.CharField(source='utilisateur.username', read_only=True)
    utilisateur_validation_nom = serializers.CharField(
        source='utilisateur_validation.username',
        read_only=True
    )

    class Meta:
        model = RemboursementPret
        fields = [
            'id',
            'pret',
            'pret_reference',

            'agence_source_nom',
            'agence_destination_nom',

            'montant',

            'utilisateur',
            'utilisateur_nom',

            'statut',

            'utilisateur_validation',
            'utilisateur_validation_nom',

            'commentaire',
            'commentaire_validation',

            'date_remboursement',
            'date_validation',
        ]

        read_only_fields = [
            'utilisateur',
            'statut',
            'utilisateur_validation',
            'date_remboursement',
            'date_validation',
        ]

    def validate(self, attrs):
        pret = attrs.get('pret')
        montant = attrs.get('montant') or Decimal('0.00')

        if not pret:
            raise serializers.ValidationError("Le prêt est obligatoire.")

        # ❌ prêt déjà remboursé
        total_rembourse = pret.remboursements.filter(
            statut='valide'
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')

        reste = pret.montant - total_rembourse

        if reste <= 0:
            raise serializers.ValidationError("Ce prêt est déjà totalement remboursé.")

        # ❌ dépassement
        if montant > reste:
            raise serializers.ValidationError(
                f"Montant trop élevé. Reste à rembourser : {reste} FCFA"
            )

        return attrs


# ================================
# AJOUT FONDS
# ================================
class AjoutFondsRoulementSerializer(serializers.ModelSerializer):
    agence_nom = serializers.CharField(source='agence.nom', read_only=True)
    utilisateur_nom = serializers.CharField(source='utilisateur.username', read_only=True)

    class Meta:
        model = AjoutFondsRoulement
        fields = '__all__'
        read_only_fields = ['agence', 'utilisateur', 'date_ajout']