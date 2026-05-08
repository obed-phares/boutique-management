from decimal import Decimal
import random
import string

from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError


class Categorie(models.Model):
    nom = models.CharField(max_length=100, unique=True, verbose_name="Nom")
    description = models.TextField(blank=True, null=True, verbose_name="Description")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Date de modification")

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"
        ordering = ['nom']

    def __str__(self):
        return self.nom


class Fournisseur(models.Model):
    nom = models.CharField(max_length=200, verbose_name="Nom")
    contact = models.CharField(max_length=100, verbose_name="Contact")
    email = models.EmailField(verbose_name="Email")
    telephone = models.CharField(max_length=20, verbose_name="Téléphone")
    adresse = models.TextField(blank=True, null=True, verbose_name="Adresse")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Date de modification")

    class Meta:
        verbose_name = "Fournisseur"
        verbose_name_plural = "Fournisseurs"
        ordering = ['nom']

    def __str__(self):
        return self.nom


class Produit(models.Model):
    categorie = models.ForeignKey(
        Categorie,
        on_delete=models.CASCADE,
        related_name='produits',
        verbose_name="Catégorie"
    )
    fournisseur = models.ForeignKey(
        Fournisseur,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='produits',
        verbose_name="Fournisseur"
    )
    nom = models.CharField(max_length=200, verbose_name="Nom du produit")
    description = models.TextField(blank=True, null=True, verbose_name="Description")

    prix_achat = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        default=Decimal("0.00"),
        verbose_name="Prix d'achat"
    )
    prix_vente = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Prix de vente"
    )

    quantite_stock = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name="Quantité en stock"
    )
    seuil_alerte = models.IntegerField(
        default=10,
        validators=[MinValueValidator(0)],
        verbose_name="Seuil d'alerte"
    )

    code_barre = models.CharField(
        max_length=100,
        unique=True,
        blank=True,
        null=True,
        verbose_name="Code-barres"
    )

    image = models.ImageField(
        upload_to='produits/',
        blank=True,
        null=True,
        verbose_name="Image"
    )

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Date de modification")

    class Meta:
        verbose_name = "Produit"
        verbose_name_plural = "Produits"
        ordering = ['-created_at']

    def __str__(self):
        return self.nom

    def en_stock(self):
        return self.quantite_stock > 0

    def besoin_reapprovisionnement(self):
        return self.quantite_stock <= self.seuil_alerte

    def stock_suffisant(self, quantite_demandee):
        return self.quantite_stock >= quantite_demandee

    def generer_code_barre(self):
        return ''.join(random.choices(string.digits, k=13))

    def nettoyer_code_barre(self):
        if self.code_barre:
            self.code_barre = self.code_barre.strip()

    def save(self, *args, **kwargs):
        self.nettoyer_code_barre()

        if not self.code_barre:
            code = self.generer_code_barre()
            while Produit.objects.filter(code_barre=code).exists():
                code = self.generer_code_barre()
            self.code_barre = code

        super().save(*args, **kwargs)


class Client(models.Model):
    nom = models.CharField(max_length=100, verbose_name="Nom")
    prenom = models.CharField(max_length=100, blank=True, null=True, verbose_name="Prénom")
    email = models.EmailField(blank=True, null=True, verbose_name="Email")
    telephone = models.CharField(max_length=20, blank=True, null=True, verbose_name="Téléphone")
    adresse = models.TextField(blank=True, null=True, verbose_name="Adresse")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Date de modification")

    class Meta:
        verbose_name = "Client"
        verbose_name_plural = "Clients"
        ordering = ['nom', 'prenom']

    def __str__(self):
        if self.prenom:
            return f"{self.prenom} {self.nom}"
        return self.nom

    @property
    def nom_complet(self):
        if self.prenom:
            return f"{self.prenom} {self.nom}"
        return self.nom


class Partenaire(models.Model):
    TYPE_CHOICES = [
        ('ecole', 'École'),
        ('entreprise', 'Entreprise'),
        ('association', 'Association'),
        ('autre', 'Autre'),
    ]

    nom = models.CharField(max_length=200, verbose_name="Nom du partenaire")
    type_partenaire = models.CharField(
        max_length=30,
        choices=TYPE_CHOICES,
        default='ecole',
        verbose_name="Type de partenaire"
    )
    code = models.CharField(max_length=30, unique=True, verbose_name="Code partenaire")
    pourcentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Pourcentage de commission"
    )
    telephone = models.CharField(max_length=20, blank=True, null=True, verbose_name="Téléphone")
    adresse = models.TextField(blank=True, null=True, verbose_name="Adresse")
    actif = models.BooleanField(default=True, verbose_name="Actif")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Date de modification")

    class Meta:
        verbose_name = "Partenaire"
        verbose_name_plural = "Partenaires"
        ordering = ['nom']

    def __str__(self):
        return f"{self.nom} ({self.code})"

    def save(self, *args, **kwargs):
        if self.code:
            self.code = self.code.strip().upper()
        super().save(*args, **kwargs)


class Vente(models.Model):
    MODES_PAIEMENT = [
        ('especes', 'Espèces'),
        ('carte', 'Carte bancaire'),
        ('cheque', 'Chèque'),
        ('virement', 'Virement'),
    ]

    client = models.ForeignKey(
        Client,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Client"
    )
    utilisateur = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name="Utilisateur"
    )
    partenaire = models.ForeignKey(
        Partenaire,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='ventes',
        verbose_name="Partenaire"
    )

    total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Total"
    )
    mode_paiement = models.CharField(
        max_length=20,
        choices=MODES_PAIEMENT,
        default='especes',
        verbose_name="Mode de paiement"
    )
    remise = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Remise"
    )
    montant_recu = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Montant reçu"
    )
    monnaie_rendue = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Monnaie rendue"
    )
    date_vente = models.DateTimeField(auto_now_add=True, verbose_name="Date de vente")
    notes = models.TextField(blank=True, null=True, verbose_name="Notes")

    class Meta:
        verbose_name = "Vente"
        verbose_name_plural = "Ventes"
        ordering = ['-date_vente']

    def __str__(self):
        return f"Vente #{self.id} - {self.total}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        if self.partenaire:
            montant = self.total or Decimal("0.00")
            pourcentage = self.partenaire.pourcentage or Decimal("0.00")
            montant_commission = (montant * pourcentage) / Decimal("100")

            Commission.objects.update_or_create(
                vente=self,
                partenaire=self.partenaire,
                defaults={
                    "montant_vente": montant,
                    "pourcentage": pourcentage,
                    "montant_commission": montant_commission,
                }
            )


class LigneVente(models.Model):
    vente = models.ForeignKey(
        Vente,
        on_delete=models.CASCADE,
        related_name='lignes',
        verbose_name="Vente"
    )
    produit = models.ForeignKey(
        Produit,
        on_delete=models.CASCADE,
        verbose_name="Produit"
    )
    quantite = models.IntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Quantité"
    )
    prix_unitaire = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Prix unitaire"
    )
    sous_total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Sous-total"
    )

    class Meta:
        verbose_name = "Ligne de vente"
        verbose_name_plural = "Lignes de vente"

    def __str__(self):
        return f"{self.produit.nom} x{self.quantite}"

    def clean(self):
        if self.pk is None:
            if not self.produit.stock_suffisant(self.quantite):
                raise ValidationError({
                    'quantite': f"Stock insuffisant pour {self.produit.nom}. Disponible: {self.produit.quantite_stock}"
                })

    def save(self, *args, **kwargs):
        self.sous_total = self.prix_unitaire * self.quantite
        super().save(*args, **kwargs)


class Commission(models.Model):
    STATUT_CHOICES = [
        ('en_attente', 'En attente'),
        ('payee', 'Payée'),
        ('annulee', 'Annulée'),
    ]

    partenaire = models.ForeignKey(
        Partenaire,
        on_delete=models.CASCADE,
        related_name='commissions',
        verbose_name="Partenaire"
    )
    vente = models.ForeignKey(
        Vente,
        on_delete=models.CASCADE,
        related_name='commissions',
        verbose_name="Vente"
    )

    montant_vente = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Montant de la vente")
    pourcentage = models.DecimalField(max_digits=5, decimal_places=2, verbose_name="Pourcentage")
    montant_commission = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Montant commission")

    date = models.DateTimeField(auto_now_add=True, verbose_name="Date")
    statut = models.CharField(
        max_length=20,
        choices=STATUT_CHOICES,
        default='en_attente',
        verbose_name="Statut"
    )

    class Meta:
        verbose_name = "Commission partenaire"
        verbose_name_plural = "Commissions partenaires"
        ordering = ['-date']
        unique_together = ('partenaire', 'vente')

    def __str__(self):
        return f"{self.partenaire.nom} - {self.montant_commission}"


class PaiementPartenaire(models.Model):
    partenaire = models.ForeignKey(
        Partenaire,
        on_delete=models.CASCADE,
        related_name='paiements',
        verbose_name="Partenaire"
    )
    montant = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Montant payé"
    )

    date_paiement = models.DateTimeField(auto_now_add=True, verbose_name="Date de paiement")
    utilisateur = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Utilisateur"
    )
    notes = models.TextField(blank=True, null=True, verbose_name="Notes")

    class Meta:
        verbose_name = "Paiement partenaire"
        verbose_name_plural = "Paiements partenaires"
        ordering = ['-date_paiement']

    def __str__(self):
        return f"Paiement {self.partenaire.nom} - {self.montant}"


class Achat(models.Model):
    MODE_PAIEMENT_CHOICES = [
        ('cash', 'Cash'),
        ('credit', 'Crédit'),
    ]

    fournisseur = models.ForeignKey(
        Fournisseur,
        on_delete=models.CASCADE,
        verbose_name="Fournisseur"
    )
    produit = models.ForeignKey(
        Produit,
        on_delete=models.CASCADE,
        related_name='achats',
        verbose_name="Produit"
    )
    quantite = models.IntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Quantité"
    )
    prix_unitaire = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        verbose_name="Prix unitaire d'achat"
    )

    mode_paiement = models.CharField(
        max_length=10,
        choices=MODE_PAIEMENT_CHOICES,
        default='cash',
        verbose_name="Mode de paiement"
    )
    montant_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="Montant total"
    )
    montant_deja_verse = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="Montant déjà versé"
    )
    reste_a_payer = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        verbose_name="Reste à payer"
    )
    nombre_mois = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Nombre de mois"
    )
    date_prochain_paiement = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date du prochain paiement"
    )

    date_achat = models.DateTimeField(auto_now_add=True, verbose_name="Date d'achat")
    notes = models.TextField(blank=True, null=True, verbose_name="Notes")

    class Meta:
        verbose_name = "Achat"
        verbose_name_plural = "Achats"
        ordering = ['-date_achat']

    def __str__(self):
        return f"Achat #{self.id} - {self.produit.nom}"

    def clean(self):
        total_calcule = self.prix_unitaire * self.quantite

        if self.montant_total in [None, Decimal("0.00")]:
            self.montant_total = total_calcule

        if self.montant_deja_verse > self.montant_total:
            raise ValidationError("Le montant déjà versé ne peut pas dépasser le montant total.")

        if self.mode_paiement == 'cash':
            self.nombre_mois = None
            self.date_prochain_paiement = None
            self.montant_deja_verse = self.montant_total

        if self.mode_paiement == 'credit':
            if self.nombre_mois is None:
                raise ValidationError("Le nombre de mois est obligatoire pour un achat à crédit.")
            if self.date_prochain_paiement is None:
                raise ValidationError("La date du prochain paiement est obligatoire pour un achat à crédit.")

        self.reste_a_payer = self.montant_total - self.montant_deja_verse

    def save(self, *args, **kwargs):
        self.full_clean()
        self.montant_total = self.prix_unitaire * self.quantite
        self.reste_a_payer = self.montant_total - self.montant_deja_verse
        super().save(*args, **kwargs)