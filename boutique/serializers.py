from decimal import Decimal
from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Categorie, Produit, Client, Vente, LigneVente, Fournisseur, Achat


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name']


class CategorieSerializer(serializers.ModelSerializer):
    produits_count = serializers.IntegerField(source='produits.count', read_only=True)

    class Meta:
        model = Categorie
        fields = ['id', 'nom', 'description', 'produits_count', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']

    def validate_nom(self, value):
        value = value.strip()
        if len(value) < 2:
            raise serializers.ValidationError("Le nom doit contenir au moins 2 caractères.")
        return value


class FournisseurSerializer(serializers.ModelSerializer):
    class Meta:
        model = Fournisseur
        fields = ['id', 'nom', 'contact', 'email', 'telephone', 'adresse', 'created_at', 'updated_at']
        read_only_fields = ['created_at', 'updated_at']


class ProduitSerializer(serializers.ModelSerializer):
    categorie_nom = serializers.CharField(source='categorie.nom', read_only=True)
    fournisseur_nom = serializers.CharField(source='fournisseur.nom', read_only=True)
    statut_stock = serializers.SerializerMethodField()

    class Meta:
        model = Produit
        fields = [
            'id',
            'nom',
            'categorie',
            'categorie_nom',
            'fournisseur',
            'fournisseur_nom',
            'description',
            'prix_achat',
            'prix_vente',
            'quantite_stock',
            'seuil_alerte',
            'statut_stock',
            'image',
            'code_barre',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at', 'statut_stock']

    def get_statut_stock(self, obj):
        if obj.quantite_stock == 0:
            return 'rupture'
        elif obj.quantite_stock <= obj.seuil_alerte:
            return 'faible'
        return 'disponible'

    def validate_prix_achat(self, value):
        if value < 0:
            raise serializers.ValidationError("Le prix d'achat ne peut pas être négatif.")
        return value

    def validate_prix_vente(self, value):
        if value <= 0:
            raise serializers.ValidationError("Le prix de vente doit être supérieur à 0.")
        return value

    def validate_code_barre(self, value):
        if value and len(value.strip()) == 0:
            return None
        return value.strip() if value else None


class AchatSerializer(serializers.ModelSerializer):
    fournisseur_nom = serializers.CharField(source='fournisseur.nom', read_only=True)
    produit_nom = serializers.CharField(source='produit.nom', read_only=True)

    class Meta:
        model = Achat
        fields = [
            'id',
            'fournisseur',
            'fournisseur_nom',
            'produit',
            'produit_nom',
            'quantite',
            'prix_unitaire',
            'mode_paiement',
            'montant_total',
            'montant_deja_verse',
            'reste_a_payer',
            'nombre_mois',
            'date_prochain_paiement',
            'date_achat',
            'notes',
        ]
        read_only_fields = ['date_achat', 'montant_total', 'reste_a_payer']

    def validate_quantite(self, value):
        if value <= 0:
            raise serializers.ValidationError("La quantité doit être positive.")
        return value

    def validate_prix_unitaire(self, value):
        if value <= 0:
            raise serializers.ValidationError("Le prix unitaire doit être positif.")
        return value

    def validate(self, attrs):
        quantite = attrs.get('quantite')
        prix_unitaire = attrs.get('prix_unitaire')
        mode_paiement = attrs.get('mode_paiement')
        montant_deja_verse = attrs.get('montant_deja_verse', Decimal("0.00"))
        nombre_mois = attrs.get('nombre_mois')
        date_prochain_paiement = attrs.get('date_prochain_paiement')

        montant_total = prix_unitaire * quantite
        attrs['montant_total'] = montant_total
        attrs['reste_a_payer'] = montant_total - montant_deja_verse

        if montant_deja_verse > montant_total:
            raise serializers.ValidationError({
                'montant_deja_verse': "Le montant déjà versé ne peut pas dépasser le montant total."
            })

        if mode_paiement == 'cash':
            attrs['montant_deja_verse'] = montant_total
            attrs['reste_a_payer'] = Decimal("0.00")
            attrs['nombre_mois'] = None
            attrs['date_prochain_paiement'] = None

        if mode_paiement == 'credit':
            if not nombre_mois:
                raise serializers.ValidationError({
                    'nombre_mois': "Ce champ est obligatoire pour un achat à crédit."
                })
            if not date_prochain_paiement:
                raise serializers.ValidationError({
                    'date_prochain_paiement': "Ce champ est obligatoire pour un achat à crédit."
                })

        return attrs


class ProduitCreateWithAchatSerializer(serializers.Serializer):
    nom = serializers.CharField(max_length=200)
    categorie = serializers.PrimaryKeyRelatedField(queryset=Categorie.objects.all())
    fournisseur = serializers.PrimaryKeyRelatedField(queryset=Fournisseur.objects.all())
    description = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    prix_achat = serializers.DecimalField(max_digits=10, decimal_places=2)
    prix_vente = serializers.DecimalField(max_digits=10, decimal_places=2)
    quantite_stock = serializers.IntegerField(min_value=0)
    mode_paiement = serializers.ChoiceField(choices=[('cash', 'Cash'), ('credit', 'Crédit')])
    montant_deja_verse = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        default=Decimal("0.00")
    )
    nombre_mois = serializers.IntegerField(required=False, allow_null=True)
    date_prochain_paiement = serializers.DateField(required=False, allow_null=True)
    seuil_alerte = serializers.IntegerField(min_value=0, required=False, default=10)
    code_barre = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    image = serializers.ImageField(required=False)
    notes = serializers.CharField(required=False, allow_blank=True, allow_null=True)

    def validate(self, attrs):
        prix_achat = attrs['prix_achat']
        prix_vente = attrs['prix_vente']
        quantite_stock = attrs['quantite_stock']
        mode_paiement = attrs['mode_paiement']
        montant_deja_verse = attrs.get('montant_deja_verse', Decimal("0.00"))

        montant_total = prix_achat * quantite_stock
        attrs['montant_total'] = montant_total
        attrs['reste_a_payer'] = montant_total - montant_deja_verse

        if prix_vente <= 0:
            raise serializers.ValidationError({
                'prix_vente': "Le prix de vente doit être supérieur à 0."
            })

        if prix_achat < 0:
            raise serializers.ValidationError({
                'prix_achat': "Le prix d'achat ne peut pas être négatif."
            })

        if montant_deja_verse > montant_total:
            raise serializers.ValidationError({
                'montant_deja_verse': "Le montant déjà versé ne peut pas dépasser le montant total."
            })

        if mode_paiement == 'cash':
            attrs['montant_deja_verse'] = montant_total
            attrs['reste_a_payer'] = Decimal("0.00")
            attrs['nombre_mois'] = None
            attrs['date_prochain_paiement'] = None

        if mode_paiement == 'credit':
            if not attrs.get('nombre_mois'):
                raise serializers.ValidationError({
                    'nombre_mois': "Ce champ est obligatoire si le paiement est à crédit."
                })
            if not attrs.get('date_prochain_paiement'):
                raise serializers.ValidationError({
                    'date_prochain_paiement': "Ce champ est obligatoire si le paiement est à crédit."
                })

        return attrs


class ClientSerializer(serializers.ModelSerializer):
    nom_complet = serializers.CharField(read_only=True)

    prenom = serializers.CharField(required=False, allow_blank=True)
    email = serializers.EmailField(required=False, allow_blank=True)
    telephone = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = Client
        fields = [
            'id',
            'nom',
            'prenom',
            'nom_complet',
            'email',
            'telephone',
            'adresse',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at']
class LigneVenteSerializer(serializers.ModelSerializer):
    produit_nom = serializers.CharField(source='produit.nom', read_only=True)
    produit_prix = serializers.DecimalField(
        source='produit.prix_vente',
        max_digits=10,
        decimal_places=2,
        read_only=True
    )

    class Meta:
        model = LigneVente
        fields = ['id', 'produit', 'produit_nom', 'produit_prix', 'quantite', 'prix_unitaire', 'sous_total']
        read_only_fields = ['sous_total']

    def validate_quantite(self, value):
        if value <= 0:
            raise serializers.ValidationError("La quantité doit être positive.")
        return value

    def validate_prix_unitaire(self, value):
        if value <= 0:
            raise serializers.ValidationError("Le prix unitaire doit être positif.")
        return value


class VenteSerializer(serializers.ModelSerializer):
    client_nom = serializers.CharField(source='client.nom_complet', read_only=True)
    utilisateur_nom = serializers.CharField(source='utilisateur.username', read_only=True)
    lignes = LigneVenteSerializer(many=True, read_only=True)

    class Meta:
        model = Vente
        fields = [
            'id',
            'client',
            'client_nom',
            'utilisateur',
            'utilisateur_nom',
            'total',
            'mode_paiement',
            'remise',
            'montant_recu',
            'monnaie_rendue',
            'date_vente',
            'notes',
            'lignes',
        ]
        read_only_fields = ['date_vente', 'total']


class VenteCreateSerializer(serializers.ModelSerializer):
    lignes = LigneVenteSerializer(many=True)

    class Meta:
        model = Vente
        fields = [
            'client',
            'mode_paiement',
            'remise',
            'montant_recu',
            'monnaie_rendue',
            'notes',
            'lignes'
        ]

    def validate_lignes(self, value):
        if not value:
            raise serializers.ValidationError("Une vente doit contenir au moins une ligne.")

        produits = [item['produit'].id for item in value if 'produit' in item]
        if len(produits) != len(set(produits)):
            raise serializers.ValidationError("Un produit ne peut apparaître qu'une seule fois par vente.")

        return value

    def validate_remise(self, value):
        if value < 0:
            raise serializers.ValidationError("La remise ne peut pas être négative.")
        return value

    def create(self, validated_data):
        lignes_data = validated_data.pop('lignes')
        total_ht = Decimal("0.00")

        for ligne_data in lignes_data:
            produit = ligne_data['produit']
            quantite = ligne_data['quantite']

            if not produit.stock_suffisant(quantite):
                raise serializers.ValidationError(
                    f"Stock insuffisant pour {produit.nom}. Disponible: {produit.quantite_stock}"
                )

            total_ht += produit.prix_vente * quantite

        remise = validated_data.get('remise', Decimal("0.00"))
        total = total_ht - remise
        if total < 0:
            total = Decimal("0.00")

        vente = Vente.objects.create(total=total, **validated_data)

        for ligne_data in lignes_data:
            produit = ligne_data['produit']
            quantite = ligne_data['quantite']
            prix_unitaire = produit.prix_vente
            sous_total = prix_unitaire * quantite

            LigneVente.objects.create(
                vente=vente,
                produit=produit,
                quantite=quantite,
                prix_unitaire=prix_unitaire,
                sous_total=sous_total
            )

            produit.quantite_stock -= quantite
            produit.save()

        return vente