from decimal import Decimal

from django.db import models
from django.db.models import Sum
from django.http import HttpResponse
from django.utils import timezone

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.exceptions import PermissionDenied
from rest_framework.views import APIView

from .models import (
    Agence,
    ProfilUtilisateur,
    PointJournalier,
    PretAgence,
    RemboursementPret,
    AjoutFondsRoulement,
)

from .serializers import (
    AgenceSerializer,
    ProfilUtilisateurSerializer,
    PointJournalierSerializer,
    PretAgenceSerializer,
    RemboursementPretSerializer,
    AjoutFondsRoulementSerializer,
)

from .utils import generer_pdf_pret, generer_pdf_point_journalier


def get_user_agence(user):
    if not user.is_authenticated:
        return None

    profil = getattr(user, 'profil_monnaie', None)

    if not profil or not profil.agence:
        return None

    return profil.agence


class AgenceViewSet(viewsets.ModelViewSet):
    queryset = Agence.objects.all().order_by('nom')
    serializer_class = AgenceSerializer
    permission_classes = [IsAuthenticated]


class ProfilUtilisateurViewSet(viewsets.ModelViewSet):
    queryset = ProfilUtilisateur.objects.select_related('user', 'agence').all()
    serializer_class = ProfilUtilisateurSerializer
    permission_classes = [IsAuthenticated]


class PointJournalierViewSet(viewsets.ModelViewSet):
    serializer_class = PointJournalierSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        agence = get_user_agence(self.request.user)

        if not agence:
            return PointJournalier.objects.none()

        return PointJournalier.objects.filter(
            agence=agence
        ).select_related('agence', 'utilisateur')

    def create(self, request, *args, **kwargs):
        agence = get_user_agence(request.user)

        if not agence:
            raise PermissionDenied("Utilisateur sans agence.")

        data = request.data
        date_point = data.get('date_point')

        if not date_point:
            return Response(
                {"error": "La date du point journalier est obligatoire."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if PointJournalier.objects.filter(agence=agence, date_point=date_point).exists():
            return Response(
                {"error": "Un point journalier existe déjà pour cette agence à cette date."},
                status=status.HTTP_400_BAD_REQUEST
            )

        mtn = Decimal(str(data.get('mtn', 0) or 0))
        orange = Decimal(str(data.get('orange', 0) or 0))
        moov = Decimal(str(data.get('moov', 0) or 0))
        wave = Decimal(str(data.get('wave', 0) or 0))
        especes = Decimal(str(data.get('especes', 0) or 0))

        fonds_total = mtn + orange + moov + wave + especes

        prets_envoyes = PretAgence.objects.filter(
            agence_source=agence,
            statut='accepte',
            date_validation__date=date_point
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')

        prets_recus = PretAgence.objects.filter(
            agence_destination=agence,
            statut='accepte',
            date_validation__date=date_point
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')

        ajouts_fonds = AjoutFondsRoulement.objects.filter(
            agence=agence,
            date_ajout__date=date_point
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')

        remboursements_envoyes = RemboursementPret.objects.filter(
            pret__agence_destination=agence,
            date_remboursement__date=date_point
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')

        remboursements_recus = RemboursementPret.objects.filter(
            pret__agence_source=agence,
            date_remboursement__date=date_point
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')

        fonds_corrige = (
            fonds_total
            - prets_envoyes
            + prets_recus
            + ajouts_fonds
            - remboursements_envoyes
            + remboursements_recus
        )

        point_veille = PointJournalier.objects.filter(
            agence=agence,
            date_point__lt=date_point
        ).order_by('-date_point').first()

        if point_veille:
            fonds_veille = point_veille.fonds_corrige
            ecart = fonds_corrige - fonds_veille
        else:
            fonds_veille = fonds_corrige
            ecart = Decimal('0.00')

        if ecart == 0:
            statut_point = 'juste'
        elif ecart > 0:
            statut_point = 'surplus'
        else:
            statut_point = 'manque'

        point = PointJournalier.objects.create(
            agence=agence,
            utilisateur=request.user,
            date_point=date_point,

            mtn=mtn,
            orange=orange,
            moov=moov,
            wave=wave,
            especes=especes,

            fonds_total=fonds_total,
            prets_envoyes=prets_envoyes,
            prets_recus=prets_recus,
            ajouts_fonds=ajouts_fonds,
            remboursements_envoyes=remboursements_envoyes,
            remboursements_recus=remboursements_recus,

            fonds_corrige=fonds_corrige,
            fonds_veille=fonds_veille,
            ecart=ecart,
            statut=statut_point,
            commentaire=data.get('commentaire', '')
        )

        serializer = self.get_serializer(point)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        return Response(
            {"error": "Modification interdite après validation du point journalier."},
            status=status.HTTP_403_FORBIDDEN
        )

    def partial_update(self, request, *args, **kwargs):
        return Response(
            {"error": "Modification interdite après validation du point journalier."},
            status=status.HTTP_403_FORBIDDEN
        )

    def destroy(self, request, *args, **kwargs):
        return Response(
            {"error": "Suppression interdite pour un point journalier."},
            status=status.HTTP_403_FORBIDDEN
        )


class PointJournalierPdfView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        agence = get_user_agence(request.user)

        if not agence:
            raise PermissionDenied("Utilisateur sans agence.")

        try:
            point = PointJournalier.objects.select_related(
                'agence',
                'utilisateur'
            ).get(pk=pk, agence=agence)
        except PointJournalier.DoesNotExist:
            return Response(
                {"error": "Point journalier introuvable."},
                status=status.HTTP_404_NOT_FOUND
            )

        pdf = generer_pdf_point_journalier(point)

        response = HttpResponse(pdf, content_type='application/pdf')
        response['Content-Disposition'] = f'inline; filename="point_{point.id}.pdf"'

        return response


class PretAgenceViewSet(viewsets.ModelViewSet):
    serializer_class = PretAgenceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        agence = get_user_agence(self.request.user)

        if not agence:
            return PretAgence.objects.none()

        return PretAgence.objects.filter(
            models.Q(agence_source=agence) |
            models.Q(agence_destination=agence)
        ).select_related(
            'agence_source',
            'agence_destination',
            'utilisateur_source',
            'utilisateur_destination'
        )

    def perform_create(self, serializer):
        agence = get_user_agence(self.request.user)

        if not agence:
            raise PermissionDenied("Utilisateur sans agence.")

        agence_destination = serializer.validated_data.get('agence_destination')

        if agence_destination == agence:
            raise PermissionDenied("Impossible de faire un prêt à sa propre agence.")

        serializer.save(
            agence_source=agence,
            utilisateur_source=self.request.user,
            statut='en_attente'
        )

    @action(detail=True, methods=['post'])
    def accepter(self, request, pk=None):
        pret = self.get_object()
        agence = get_user_agence(request.user)

        if not agence:
            raise PermissionDenied("Utilisateur sans agence.")

        if pret.agence_destination != agence:
            raise PermissionDenied("Seule l’agence destination peut accepter ce prêt.")

        if pret.statut != 'en_attente':
            return Response(
                {"error": "Ce prêt n’est plus en attente."},
                status=status.HTTP_400_BAD_REQUEST
            )

        pret.statut = 'accepte'
        pret.utilisateur_destination = request.user
        pret.date_validation = timezone.now()
        pret.save()

        pdf_source = generer_pdf_pret(pret, 'source')
        pdf_destination = generer_pdf_pret(pret, 'destination')

        pret.pdf_source.save(pdf_source.name, pdf_source, save=False)
        pret.pdf_destination.save(pdf_destination.name, pdf_destination, save=False)
        pret.save()

        return Response({
            "message": "Prêt accepté avec succès.",
            "pret": PretAgenceSerializer(pret).data
        })

    @action(detail=True, methods=['post'])
    def refuser(self, request, pk=None):
        pret = self.get_object()
        agence = get_user_agence(request.user)

        if not agence:
            raise PermissionDenied("Utilisateur sans agence.")

        if pret.agence_destination != agence:
            raise PermissionDenied("Seule l’agence destination peut refuser ce prêt.")

        if pret.statut != 'en_attente':
            return Response(
                {"error": "Ce prêt n’est plus en attente."},
                status=status.HTTP_400_BAD_REQUEST
            )

        pret.statut = 'refuse'
        pret.utilisateur_destination = request.user
        pret.date_validation = timezone.now()
        pret.save()

        return Response({
            "message": "Prêt refusé.",
            "pret": PretAgenceSerializer(pret).data
        })

class RemboursementPretViewSet(viewsets.ModelViewSet):
    serializer_class = RemboursementPretSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        agence = get_user_agence(self.request.user)

        if not agence:
            return RemboursementPret.objects.none()

        return RemboursementPret.objects.filter(
            models.Q(pret__agence_source=agence) |
            models.Q(pret__agence_destination=agence)
        ).select_related(
            'pret',
            'pret__agence_source',
            'pret__agence_destination',
            'utilisateur',
            'utilisateur_validation'
        )

    # 🔥 CREATION REMBOURSEMENT
    def perform_create(self, serializer):
        agence = get_user_agence(self.request.user)

        if not agence:
            raise PermissionDenied("Utilisateur sans agence.")

        pret = serializer.validated_data.get('pret')

        # ✅ SEULE AGENCE DESTINATION PEUT REMBOURSER
        if pret.agence_destination != agence:
            raise PermissionDenied(
                "Seule l’agence ayant reçu le prêt peut effectuer un remboursement."
            )

        # ❌ prêt déjà soldé
        if pret.est_totalement_rembourse:
            raise PermissionDenied("Ce prêt est déjà totalement remboursé.")

        serializer.save(
            utilisateur=self.request.user,
            statut='en_attente'
        )

    # 🔥 VALIDATION REMBOURSEMENT
    @action(detail=True, methods=['post'])
    def valider(self, request, pk=None):
        remboursement = self.get_object()
        agence = get_user_agence(request.user)

        if remboursement.statut != 'en_attente':
            return Response(
                {"error": "Ce remboursement est déjà traité."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # ✅ SEULE AGENCE SOURCE VALIDE
        if remboursement.pret.agence_source != agence:
            raise PermissionDenied(
                "Seule l’agence qui a émis le prêt peut valider."
            )

        remboursement.statut = 'valide'
        remboursement.utilisateur_validation = request.user
        remboursement.date_validation = timezone.now()
        remboursement.save()

        # 🔥 MAJ DU PRET
        pret = remboursement.pret

        total_rembourse = pret.remboursements.filter(
            statut='valide'
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')

        if total_rembourse >= pret.montant:
            pret.statut = 'rembourse_total'
        elif total_rembourse > 0:
            pret.statut = 'rembourse_partiel'

        pret.save()

        return Response({"message": "Remboursement validé avec succès."})

    # 🔥 REFUS REMBOURSEMENT
    @action(detail=True, methods=['post'])
    def refuser(self, request, pk=None):
        remboursement = self.get_object()
        agence = get_user_agence(request.user)

        if remboursement.statut != 'en_attente':
            return Response(
                {"error": "Ce remboursement est déjà traité."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if remboursement.pret.agence_source != agence:
            raise PermissionDenied("Seule l’agence source peut refuser.")

        remboursement.statut = 'refuse'
        remboursement.utilisateur_validation = request.user
        remboursement.date_validation = timezone.now()
        remboursement.commentaire_validation = request.data.get('commentaire', '')
        remboursement.save()

        return Response({"message": "Remboursement refusé."})


class AjoutFondsRoulementViewSet(viewsets.ModelViewSet):
    serializer_class = AjoutFondsRoulementSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        agence = get_user_agence(self.request.user)

        if not agence:
            return AjoutFondsRoulement.objects.none()

        return AjoutFondsRoulement.objects.filter(
            agence=agence
        ).select_related('agence', 'utilisateur')

    def perform_create(self, serializer):
        agence = get_user_agence(self.request.user)

        if not agence:
            raise PermissionDenied("Utilisateur sans agence.")

        serializer.save(
            agence=agence,
            utilisateur=self.request.user
        )


class DashboardMonnaieView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        agence = get_user_agence(request.user)

        if not agence:
            return Response(
                {"error": "Aucune agence associée à cet utilisateur."},
                status=status.HTTP_400_BAD_REQUEST
            )

        dernier_point = PointJournalier.objects.filter(
            agence=agence
        ).order_by('-date_point').first()

        prets_en_attente_envoyes = PretAgence.objects.filter(
            agence_source=agence,
            statut='en_attente'
        ).count()

        prets_en_attente_recus = PretAgence.objects.filter(
            agence_destination=agence,
            statut='en_attente'
        ).count()

        prets_envoyes_total = PretAgence.objects.filter(
            agence_source=agence,
            statut='accepte'
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')

        prets_recus_total = PretAgence.objects.filter(
            agence_destination=agence,
            statut='accepte'
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')

        ajouts_fonds_total = AjoutFondsRoulement.objects.filter(
            agence=agence
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')

        remboursements_envoyes_total = RemboursementPret.objects.filter(
            pret__agence_destination=agence
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')

        remboursements_recus_total = RemboursementPret.objects.filter(
            pret__agence_source=agence
        ).aggregate(total=Sum('montant'))['total'] or Decimal('0.00')

        return Response({
            "agence": agence.nom,
            "dernier_point_date": dernier_point.date_point if dernier_point else None,
            "fonds_total": dernier_point.fonds_total if dernier_point else Decimal('0.00'),
            "fonds_corrige": dernier_point.fonds_corrige if dernier_point else Decimal('0.00'),
            "ecart": dernier_point.ecart if dernier_point else Decimal('0.00'),
            "statut": dernier_point.statut if dernier_point else None,
            "prets_en_attente_envoyes": prets_en_attente_envoyes,
            "prets_en_attente_recus": prets_en_attente_recus,
            "prets_envoyes_total": prets_envoyes_total,
            "prets_recus_total": prets_recus_total,
            "ajouts_fonds_total": ajouts_fonds_total,
            "remboursements_envoyes_total": remboursements_envoyes_total,
            "remboursements_recus_total": remboursements_recus_total,
        })