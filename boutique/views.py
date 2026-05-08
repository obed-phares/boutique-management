from decimal import Decimal
from datetime import timedelta

from django.db import transaction
from django.db.models import Sum, Count, F
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.http import HttpResponse
from django.utils.dateparse import parse_date
from django.contrib.auth.models import User

from rest_framework import viewsets, status, filters, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser

from django_filters.rest_framework import DjangoFilterBackend
import openpyxl
from openpyxl.styles import Font

from .utils import generer_facture_pdf, generer_rapport_pdf
from .models import Categorie, Produit, Client, Vente, LigneVente, Fournisseur, Achat
from .serializers import (
    CategorieSerializer,
    ProduitSerializer,
    ClientSerializer,
    VenteSerializer,
    VenteCreateSerializer,
    FournisseurSerializer,
    AchatSerializer,
    ProduitCreateWithAchatSerializer,
)


class CategorieViewSet(viewsets.ModelViewSet):
    queryset = Categorie.objects.all().order_by('nom')
    serializer_class = CategorieSerializer
    permission_classes = [AllowAny]
    filter_backends = [filters.SearchFilter]
    search_fields = ['nom', 'description']

    @action(detail=True, methods=['get'])
    def produits(self, request, pk=None):
        categorie = self.get_object()
        produits = categorie.produits.all()
        serializer = ProduitSerializer(produits, many=True)
        return Response(serializer.data)


class ProduitViewSet(viewsets.ModelViewSet):
    queryset = Produit.objects.all().order_by('-created_at')
    serializer_class = ProduitSerializer
    permission_classes = [AllowAny]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['categorie', 'fournisseur']
    search_fields = ['nom', 'description', 'code_barre']

    @action(detail=True, methods=['post'], url_path='ajouter_stock')
    def ajouter_stock(self, request, pk=None):
        produit = self.get_object()

        try:
            quantite = int(request.data.get('quantite', 0))
            fournisseur_id = request.data.get('fournisseur')
            prix_unitaire = Decimal(str(request.data.get('prix_unitaire', 0)))
            mode_paiement = request.data.get('mode_paiement', 'cash')
            montant_deja_verse = Decimal(str(request.data.get('montant_deja_verse', 0)))
            nombre_mois = request.data.get('nombre_mois')
            nombre_mois = int(nombre_mois) if nombre_mois not in [None, '', 'null'] else None
            date_prochain_paiement = request.data.get('date_prochain_paiement')
            notes = request.data.get('notes', '')

            if quantite <= 0:
                return Response(
                    {'erreur': "La quantité à ajouter doit être supérieure à 0."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if not fournisseur_id:
                return Response(
                    {'erreur': "Le fournisseur est obligatoire."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if prix_unitaire <= 0:
                return Response(
                    {'erreur': "Le prix unitaire doit être supérieur à 0."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            try:
                fournisseur = Fournisseur.objects.get(id=fournisseur_id)
            except Fournisseur.DoesNotExist:
                return Response(
                    {'erreur': "Fournisseur introuvable."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            montant_total = prix_unitaire * quantite

            if mode_paiement == 'cash':
                montant_deja_verse = montant_total
                reste_a_payer = Decimal("0.00")
                nombre_mois = None
                date_prochain_paiement = None

            elif mode_paiement == 'credit':
                if montant_deja_verse < 0:
                    return Response(
                        {'erreur': "Le montant déjà versé ne peut pas être négatif."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                if montant_deja_verse > montant_total:
                    return Response(
                        {'erreur': "Le montant déjà versé ne peut pas dépasser le montant total."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                if not nombre_mois:
                    return Response(
                        {'erreur': "Le nombre de mois est obligatoire pour un paiement à crédit."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                if not date_prochain_paiement:
                    return Response(
                        {'erreur': "La date du prochain paiement est obligatoire pour un paiement à crédit."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                reste_a_payer = montant_total - montant_deja_verse
            else:
                return Response(
                    {'erreur': "Mode de paiement invalide."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            with transaction.atomic():
                achat = Achat.objects.create(
                    fournisseur=fournisseur,
                    produit=produit,
                    quantite=quantite,
                    prix_unitaire=prix_unitaire,
                    mode_paiement=mode_paiement,
                    montant_total=montant_total,
                    montant_deja_verse=montant_deja_verse,
                    reste_a_payer=reste_a_payer,
                    nombre_mois=nombre_mois,
                    date_prochain_paiement=date_prochain_paiement if date_prochain_paiement else None,
                    notes=notes
                )

                produit.quantite_stock += quantite
                produit.prix_achat = prix_unitaire
                produit.fournisseur = fournisseur
                produit.save()

            return Response({
                'message': 'Stock ajouté avec succès.',
                'produit_id': produit.id,
                'nouveau_stock': produit.quantite_stock,
                'achat_id': achat.id,
                'montant_total': float(montant_total),
                'reste_a_payer': float(reste_a_payer),
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {'erreur': f"Erreur lors de l'ajout du stock : {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST
            )

    @action(detail=False, methods=['get'])
    def faible_stock(self, request):
        produits = Produit.objects.filter(quantite_stock__lte=F('seuil_alerte'))
        serializer = self.get_serializer(produits, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def rupture_stock(self, request):
        produits = Produit.objects.filter(quantite_stock=0)
        serializer = self.get_serializer(produits, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='creer-avec-achat')
    def creer_avec_achat(self, request):
        serializer = ProduitCreateWithAchatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        with transaction.atomic():
            produit = Produit.objects.create(
                nom=data['nom'],
                categorie=data['categorie'],
                fournisseur=data['fournisseur'],
                description=data.get('description'),
                prix_achat=data['prix_achat'],
                prix_vente=data['prix_vente'],
                quantite_stock=data['quantite_stock'],
                seuil_alerte=data.get('seuil_alerte', 10),
                code_barre=data.get('code_barre'),
                image=data.get('image'),
            )

            achat = Achat.objects.create(
                fournisseur=data['fournisseur'],
                produit=produit,
                quantite=data['quantite_stock'],
                prix_unitaire=data['prix_achat'],
                mode_paiement=data['mode_paiement'],
                montant_total=data['montant_total'],
                montant_deja_verse=data['montant_deja_verse'],
                reste_a_payer=data['reste_a_payer'],
                nombre_mois=data.get('nombre_mois'),
                date_prochain_paiement=data.get('date_prochain_paiement'),
                notes=data.get('notes'),
            )

        return Response({
            'message': 'Produit créé avec succès.',
            'produit': ProduitSerializer(produit).data,
            'achat': AchatSerializer(achat).data,
        }, status=status.HTTP_201_CREATED)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        produit = serializer.save()
        return Response(ProduitSerializer(produit).data, status=status.HTTP_201_CREATED)


class ClientViewSet(viewsets.ModelViewSet):
    queryset = Client.objects.all().order_by('nom', 'prenom')
    serializer_class = ClientSerializer
    permission_classes = [AllowAny]
    filter_backends = [filters.SearchFilter]
    search_fields = ['nom', 'prenom', 'email', 'telephone']


class VenteViewSet(viewsets.ModelViewSet):
    queryset = Vente.objects.all().order_by('-date_vente')
    permission_classes = [AllowAny]

    def get_serializer_class(self):
        if self.action == 'create':
            return VenteCreateSerializer
        return VenteSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            vente = serializer.save(
                utilisateur=request.user if request.user.is_authenticated else None
            )

        return Response(VenteSerializer(vente).data, status=status.HTTP_201_CREATED)


class FournisseurViewSet(viewsets.ModelViewSet):
    queryset = Fournisseur.objects.all().order_by('nom')
    serializer_class = FournisseurSerializer
    permission_classes = [AllowAny]


class AchatViewSet(viewsets.ModelViewSet):
    queryset = Achat.objects.all().order_by('-date_achat')
    serializer_class = AchatSerializer
    permission_classes = [AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            achat = serializer.save()
            produit = achat.produit
            produit.quantite_stock += achat.quantite
            produit.prix_achat = achat.prix_unitaire
            produit.fournisseur = achat.fournisseur
            produit.save()

        return Response(AchatSerializer(achat).data, status=status.HTTP_201_CREATED)


class StatistiquesView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        total_produits = Produit.objects.count()
        total_clients = Client.objects.count()
        total_fournisseurs = Fournisseur.objects.count()

        debut_mois = timezone.now().replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )
        ventes_mois = (
            Vente.objects.filter(date_vente__gte=debut_mois)
            .aggregate(Sum('total'))['total__sum'] or 0
        )

        produits_faible_stock = Produit.objects.filter(
            quantite_stock__lte=F('seuil_alerte')
        ).count()
        produits_rupture = Produit.objects.filter(quantite_stock=0).count()

        sept_jours = timezone.now() - timedelta(days=7)

        top_produits = (
            LigneVente.objects.filter(vente__date_vente__gte=sept_jours)
            .values('produit__nom')
            .annotate(
                total_vendu=Sum('quantite'),
                total_revenu=Sum(F('quantite') * F('prix_unitaire'))
            )
            .order_by('-total_vendu')[:5]
        )

        ventes_par_jour = (
            Vente.objects.filter(date_vente__gte=sept_jours)
            .annotate(jour=TruncDate('date_vente'))
            .values('jour')
            .annotate(total=Sum('total'), count=Count('id'))
            .order_by('jour')
        )

        ventes_par_jour_formatted = [
            {
                'jour': item['jour'].strftime('%Y-%m-%d') if item['jour'] else None,
                'total': float(item['total']) if item['total'] else 0,
                'count': item['count'],
            }
            for item in ventes_par_jour
        ]

        return Response({
            'total_produits': total_produits,
            'total_clients': total_clients,
            'total_fournisseurs': total_fournisseurs,
            'ventes_mois': float(ventes_mois),
            'produits_faible_stock': produits_faible_stock,
            'produits_rupture': produits_rupture,
            'top_produits': list(top_produits),
            'ventes_par_jour': ventes_par_jour_formatted,
        })


def facture_vente(request, pk):
    try:
        vente = Vente.objects.get(pk=pk)
    except Vente.DoesNotExist:
        return HttpResponse("Vente introuvable", status=404)

    pdf = generer_facture_pdf(vente)

    response = HttpResponse(pdf, content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="facture_{vente.id}.pdf"'

    return response


class RapportVentesView(APIView):
    def get(self, request):
        date_debut = request.GET.get('date_debut')
        date_fin = request.GET.get('date_fin')
        utilisateur_id = request.GET.get('utilisateur')
        produit_id = request.GET.get('produit')
        categorie_id = request.GET.get('categorie')
        mode_paiement = request.GET.get('mode_paiement')

        if not date_debut or not date_fin:
            return Response(
                {'error': 'Les paramètres date_debut et date_fin sont obligatoires.'},
                status=400
            )

        date_debut = parse_date(date_debut)
        date_fin = parse_date(date_fin)

        if not date_debut or not date_fin:
            return Response(
                {'error': 'Format de date invalide. Utilise YYYY-MM-DD.'},
                status=400
            )

        ventes = Vente.objects.filter(
            date_vente__date__gte=date_debut,
            date_vente__date__lte=date_fin
        )

        if utilisateur_id:
            ventes = ventes.filter(utilisateur_id=utilisateur_id)

        if mode_paiement:
            ventes = ventes.filter(mode_paiement=mode_paiement)

        if produit_id:
            ventes = ventes.filter(lignes__produit_id=produit_id).distinct()

        if categorie_id:
            ventes = ventes.filter(lignes__produit__categorie_id=categorie_id).distinct()

        ventes = ventes.select_related('client').prefetch_related('lignes__produit').order_by('-date_vente')

        total = ventes.aggregate(total=Sum('total'))['total'] or 0
        nombre = ventes.count()

        paiements = list(
            ventes.values('mode_paiement')
            .annotate(total=Sum('total'), count=Count('id'))
            .order_by('mode_paiement')
        )

        produits = list(
            LigneVente.objects.filter(vente__in=ventes)
            .values('produit__nom')
            .annotate(total_qte=Sum('quantite'))
            .order_by('-total_qte', 'produit__nom')
        )

        top_produits = produits[:5]

        pdf = generer_rapport_pdf(
            ventes=ventes,
            total=total,
            nombre=nombre,
            paiements=paiements,
            produits=produits,
            top_produits=top_produits,
            date_debut=date_debut,
            date_fin=date_fin,
        )

        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = f'inline; filename="rapport_ventes_{date_debut}_{date_fin}.pdf"'
        return response


class RapportVentesExcelView(APIView):
    def get(self, request):
        date_debut = request.GET.get('date_debut')
        date_fin = request.GET.get('date_fin')
        utilisateur_id = request.GET.get('utilisateur')
        produit_id = request.GET.get('produit')
        categorie_id = request.GET.get('categorie')
        mode_paiement = request.GET.get('mode_paiement')

        if not date_debut or not date_fin:
            return Response(
                {'error': 'Les paramètres date_debut et date_fin sont obligatoires.'},
                status=400
            )

        date_debut = parse_date(date_debut)
        date_fin = parse_date(date_fin)

        if not date_debut or not date_fin:
            return Response(
                {'error': 'Format de date invalide. Utilise YYYY-MM-DD.'},
                status=400
            )

        ventes = Vente.objects.filter(
            date_vente__date__gte=date_debut,
            date_vente__date__lte=date_fin
        )

        if utilisateur_id:
            ventes = ventes.filter(utilisateur_id=utilisateur_id)

        if mode_paiement:
            ventes = ventes.filter(mode_paiement=mode_paiement)

        if produit_id:
            ventes = ventes.filter(lignes__produit_id=produit_id).distinct()

        if categorie_id:
            ventes = ventes.filter(lignes__produit__categorie_id=categorie_id).distinct()

        ventes = ventes.select_related('client').prefetch_related('lignes__produit').order_by('-date_vente')

        total = ventes.aggregate(total=Sum('total'))['total'] or 0
        nombre = ventes.count()

        paiements = list(
            ventes.values('mode_paiement')
            .annotate(total=Sum('total'), count=Count('id'))
            .order_by('mode_paiement')
        )

        produits = list(
            LigneVente.objects.filter(vente__in=ventes)
            .values('produit__nom')
            .annotate(total_qte=Sum('quantite'))
            .order_by('-total_qte', 'produit__nom')
        )

        workbook = openpyxl.Workbook()

        ws1 = workbook.active
        ws1.title = "Résumé"

        ws1["A1"] = "RAPPORT DES VENTES"
        ws1["A1"].font = Font(bold=True, size=14)

        ws1["A3"] = "Date début"
        ws1["B3"] = str(date_debut)
        ws1["A4"] = "Date fin"
        ws1["B4"] = str(date_fin)
        ws1["A5"] = "Nombre de ventes"
        ws1["B5"] = nombre
        ws1["A6"] = "Total des ventes"
        ws1["B6"] = float(total)

        ws1["A8"] = "Mode de paiement"
        ws1["B8"] = "Nombre"
        ws1["C8"] = "Total"
        for cell in ["A8", "B8", "C8"]:
            ws1[cell].font = Font(bold=True)

        row = 9
        for p in paiements:
            ws1[f"A{row}"] = p["mode_paiement"]
            ws1[f"B{row}"] = p["count"]
            ws1[f"C{row}"] = float(p["total"] or 0)
            row += 1

        ws2 = workbook.create_sheet("Produits vendus")
        ws2["A1"] = "Produit"
        ws2["B1"] = "Quantité vendue"
        ws2["A1"].font = Font(bold=True)
        ws2["B1"].font = Font(bold=True)

        row = 2
        for p in produits:
            ws2[f"A{row}"] = p["produit__nom"]
            ws2[f"B{row}"] = p["total_qte"]
            row += 1

        ws3 = workbook.create_sheet("Détails ventes")
        headers = [
            "Vente ID", "Date", "Client", "Produit", "Quantité",
            "Prix unitaire", "Total ligne", "Total vente", "Mode paiement"
        ]
        for col, header in enumerate(headers, start=1):
            ws3.cell(row=1, column=col, value=header).font = Font(bold=True)

        row = 2
        for vente in ventes:
            if vente.client:
                client_nom = f"{vente.client.nom or ''} {vente.client.prenom or ''}".strip() or "Client non renseigné"
            else:
                client_nom = "Client non renseigné"

            for ligne in vente.lignes.all():
                ws3.cell(row=row, column=1, value=vente.id)
                ws3.cell(row=row, column=2, value=vente.date_vente.strftime('%Y-%m-%d %H:%M'))
                ws3.cell(row=row, column=3, value=client_nom)
                ws3.cell(row=row, column=4, value=ligne.produit.nom)
                ws3.cell(row=row, column=5, value=ligne.quantite)
                ws3.cell(row=row, column=6, value=float(ligne.prix_unitaire))
                ws3.cell(row=row, column=7, value=float(ligne.quantite * ligne.prix_unitaire))
                ws3.cell(row=row, column=8, value=float(vente.total))
                ws3.cell(row=row, column=9, value=vente.mode_paiement)
                row += 1

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = (
            f'attachment; filename="rapport_ventes_{date_debut}_{date_fin}.xlsx"'
        )

        workbook.save(response)
        return response


class RapportStatsView(APIView):
    def get(self, request):
        date_debut = request.GET.get('date_debut')
        date_fin = request.GET.get('date_fin')
        utilisateur_id = request.GET.get('utilisateur')
        produit_id = request.GET.get('produit')
        categorie_id = request.GET.get('categorie')
        mode_paiement = request.GET.get('mode_paiement')

        if not date_debut or not date_fin:
            return Response(
                {'error': 'Les paramètres date_debut et date_fin sont obligatoires.'},
                status=400
            )

        date_debut = parse_date(date_debut)
        date_fin = parse_date(date_fin)

        if not date_debut or not date_fin:
            return Response(
                {'error': 'Format de date invalide. Utilise YYYY-MM-DD.'},
                status=400
            )

        ventes = Vente.objects.filter(
            date_vente__date__gte=date_debut,
            date_vente__date__lte=date_fin
        )

        if utilisateur_id:
            ventes = ventes.filter(utilisateur_id=utilisateur_id)

        if mode_paiement:
            ventes = ventes.filter(mode_paiement=mode_paiement)

        if produit_id:
            ventes = ventes.filter(lignes__produit_id=produit_id).distinct()

        if categorie_id:
            ventes = ventes.filter(lignes__produit__categorie_id=categorie_id).distinct()

        ventes = ventes.select_related('client').prefetch_related('lignes__produit')

        total_ventes = ventes.aggregate(total=Sum('total'))['total'] or 0
        nombre_ventes = ventes.count()
        panier_moyen = total_ventes / nombre_ventes if nombre_ventes > 0 else 0

        nouveaux_clients = Client.objects.filter(
            created_at__date__gte=date_debut,
            created_at__date__lte=date_fin
        ).count()

        montant_recu_total = ventes.aggregate(total=Sum('montant_recu'))['total'] or 0
        monnaie_rendue_totale = ventes.aggregate(total=Sum('monnaie_rendue'))['total'] or 0

        benefice_estime = 0
        for vente in ventes:
            for ligne in vente.lignes.all():
                prix_achat = ligne.produit.prix_achat or 0
                benefice_estime += (ligne.prix_unitaire - prix_achat) * ligne.quantite

        top_produits = list(
            LigneVente.objects.filter(vente__in=ventes)
            .values('produit__nom')
            .annotate(
                sales=Sum('quantite'),
                revenue=Sum(F('quantite') * F('prix_unitaire'))
            )
            .order_by('-sales')[:10]
        )

        paiements = list(
            ventes.values('mode_paiement')
            .annotate(total=Sum('total'), count=Count('id'))
            .order_by('mode_paiement')
        )

        ventes_par_jour = list(
            ventes.annotate(jour=TruncDate('date_vente'))
            .values('jour')
            .annotate(total=Sum('total'), count=Count('id'))
            .order_by('jour')
        )

        benefice_vs_ca = []
        for item in ventes_par_jour:
            jour = item['jour']
            total_jour = item['total'] or 0

            benefice_jour = 0
            ventes_jour = ventes.filter(date_vente__date=jour)

            for vente in ventes_jour:
                for ligne in vente.lignes.all():
                    prix_achat = ligne.produit.prix_achat or 0
                    benefice_jour += (ligne.prix_unitaire - prix_achat) * ligne.quantite

            benefice_vs_ca.append({
                'jour': jour.strftime('%Y-%m-%d') if jour else '',
                'ca': float(total_jour),
                'benefice': float(benefice_jour),
            })

        return Response({
            'cards': {
                'chiffre_affaires': float(total_ventes),
                'ventes_totales': nombre_ventes,
                'panier_moyen': float(panier_moyen),
                'nouveaux_clients': nouveaux_clients,
                'benefice_estime': float(benefice_estime),
                'montant_recu_total': float(montant_recu_total),
                'monnaie_rendue_totale': float(monnaie_rendue_totale),
            },
            'top_produits': [
                {
                    'name': item['produit__nom'],
                    'sales': item['sales'],
                    'revenue': float(item['revenue'] or 0),
                }
                for item in top_produits
            ],
            'paiements': [
                {
                    'mode_paiement': item['mode_paiement'],
                    'count': item['count'],
                    'total': float(item['total'] or 0),
                }
                for item in paiements
            ],
            'ventes_par_jour': [
                {
                    'jour': item['jour'].strftime('%Y-%m-%d') if item['jour'] else '',
                    'total': float(item['total'] or 0),
                    'count': item['count'],
                }
                for item in ventes_par_jour
            ],
            'benefice_vs_ca': benefice_vs_ca,
        })


class SimpleUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name']


class UtilisateurListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        utilisateurs = User.objects.all().order_by('username')
        serializer = SimpleUserSerializer(utilisateurs, many=True)
        return Response(serializer.data)