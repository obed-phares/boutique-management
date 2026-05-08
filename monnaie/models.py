from decimal import Decimal

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator


class Agence(models.Model):
    nom = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=20, unique=True)
    ville = models.CharField(max_length=100, blank=True, null=True)
    adresse = models.TextField(blank=True, null=True)
    telephone = models.CharField(max_length=30, blank=True, null=True)
    actif = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['nom']

    def __str__(self):
        return f"{self.nom} ({self.code})"


class ProfilUtilisateur(models.Model):
    ROLE_CHOICES = [
        ('agent', 'Agent'),
        ('chef_agence', "Chef d'agence"),
        ('superviseur', 'Superviseur'),
        ('admin', 'Administrateur'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='profil_monnaie'
    )
    agence = models.ForeignKey(
        Agence,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='utilisateurs'
    )
    role = models.CharField(max_length=30, choices=ROLE_CHOICES, default='agent')

    def __str__(self):
        agence_nom = self.agence.nom if self.agence else "Sans agence"
        return f"{self.user.username} - {agence_nom} - {self.role}"


class PointJournalier(models.Model):
    STATUT_CHOICES = [
        ('juste', 'Juste'),
        ('surplus', 'Surplus'),
        ('manque', 'Manque'),
    ]

    agence = models.ForeignKey(
        Agence,
        on_delete=models.CASCADE,
        related_name='points_journaliers'
    )
    utilisateur = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    date_point = models.DateField()

    mtn = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    orange = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    moov = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    wave = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )
    especes = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00'))]
    )

    fonds_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
    )

    prets_envoyes = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
    )
    prets_recus = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
    )

    ajouts_fonds = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
    )

    remboursements_envoyes = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
    )
    remboursements_recus = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
    )

    fonds_corrige = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
    )
    fonds_veille = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
    )

    ecart = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default='juste'
    )

    commentaire = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_point', '-created_at']
        unique_together = ('agence', 'date_point')

    def __str__(self):
        return f"{self.agence.nom} - {self.date_point}"

    def calculer_fonds_total(self):
        return (
            (self.mtn or Decimal('0.00')) +
            (self.orange or Decimal('0.00')) +
            (self.moov or Decimal('0.00')) +
            (self.wave or Decimal('0.00')) +
            (self.especes or Decimal('0.00'))
        )

    @property
    def couleur_statut(self):
        if self.statut == 'juste':
            return 'success'
        if self.statut == 'surplus':
            return 'warning'
        return 'error'


class PretAgence(models.Model):
    OPERATEUR_CHOICES = [
        ('mtn', 'MTN'),
        ('orange', 'Orange'),
        ('moov', 'Moov'),
        ('wave', 'Wave'),
        ('especes', 'Espèces'),
    ]

    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('accepte', 'Accepté'),
        ('refuse', 'Refusé'),
        ('annule', 'Annulé'),
        ('rembourse_partiel', 'Remboursé partiellement'),
        ('rembourse_total', 'Remboursé totalement'),
    ]

    reference = models.CharField(max_length=50, unique=True, blank=True)

    agence_source = models.ForeignKey(
        Agence,
        on_delete=models.CASCADE,
        related_name='prets_envoyes'
    )
    agence_destination = models.ForeignKey(
        Agence,
        on_delete=models.CASCADE,
        related_name='prets_recus'
    )

    utilisateur_source = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='prets_emis'
    )
    utilisateur_destination = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='prets_recus_utilisateur'
    )

    operateur = models.CharField(max_length=20, choices=OPERATEUR_CHOICES)

    montant = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    motif = models.TextField(blank=True, null=True)

    statut = models.CharField(
        max_length=30,
        choices=STATUT_CHOICES,
        default='en_attente'
    )

    date_creation = models.DateTimeField(auto_now_add=True)
    date_validation = models.DateTimeField(null=True, blank=True)

    pdf_source = models.FileField(upload_to='prets/source/', null=True, blank=True)
    pdf_destination = models.FileField(upload_to='prets/destination/', null=True, blank=True)

    class Meta:
        ordering = ['-date_creation']

    def __str__(self):
        return f"{self.reference or 'Sans réf'} - {self.agence_source.nom} -> {self.agence_destination.nom}"

    def save(self, *args, **kwargs):
        if not self.reference:
            super().save(*args, **kwargs)
            self.reference = f"PRET-{self.date_creation.strftime('%Y%m%d')}-{self.id:05d}"
            return super().save(update_fields=['reference'])

        super().save(*args, **kwargs)

    @property
    def montant_rembourse_valide(self):
        total = self.remboursements.filter(
            statut='valide'
        ).aggregate(
            total=models.Sum('montant')
        )['total'] or Decimal('0.00')

        return total

    @property
    def reste_a_rembourser(self):
        reste = self.montant - self.montant_rembourse_valide
        return reste if reste > Decimal('0.00') else Decimal('0.00')

    @property
    def est_totalement_rembourse(self):
        return self.reste_a_rembourser <= Decimal('0.00')


class RemboursementPret(models.Model):
    STATUT_CHOICES = [
        ('en_attente', 'En attente de validation'),
        ('valide', 'Validé'),
        ('refuse', 'Refusé'),
    ]

    pret = models.ForeignKey(
        PretAgence,
        on_delete=models.CASCADE,
        related_name='remboursements'
    )

    montant = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    utilisateur = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='remboursements_crees'
    )

    utilisateur_validation = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='remboursements_valides'
    )

    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default='en_attente'
    )

    commentaire = models.TextField(blank=True, null=True)
    commentaire_validation = models.TextField(blank=True, null=True)

    date_remboursement = models.DateTimeField(auto_now_add=True)
    date_validation = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-date_remboursement']

    def __str__(self):
        return f"Remboursement {self.pret.reference} - {self.montant} - {self.statut}"


class AjoutFondsRoulement(models.Model):
    agence = models.ForeignKey(
        Agence,
        on_delete=models.CASCADE,
        related_name='ajouts_fonds'
    )

    utilisateur = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    montant = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )

    date_ajout = models.DateTimeField(auto_now_add=True)
    commentaire = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ['-date_ajout']

    def __str__(self):
        return f"{self.agence.nom} +{self.montant}"