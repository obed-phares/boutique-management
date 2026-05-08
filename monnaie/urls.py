from rest_framework.routers import DefaultRouter
from django.urls import path

from .views import (
    AgenceViewSet,
    ProfilUtilisateurViewSet,
    PointJournalierViewSet,
    PretAgenceViewSet,
    RemboursementPretViewSet,
    AjoutFondsRoulementViewSet,
    DashboardMonnaieView,
    PointJournalierPdfView,
)

router = DefaultRouter()
router.register(r'agences', AgenceViewSet, basename='agence')
router.register(r'profils-monnaie', ProfilUtilisateurViewSet, basename='profil-monnaie')
router.register(r'points-journaliers', PointJournalierViewSet, basename='point-journalier')
router.register(r'prets-agences', PretAgenceViewSet, basename='pret-agence')
router.register(r'remboursements-prets', RemboursementPretViewSet, basename='remboursement-pret')
router.register(r'ajouts-fonds', AjoutFondsRoulementViewSet, basename='ajout-fonds')

urlpatterns = router.urls + [
    path('dashboard-monnaie/', DashboardMonnaieView.as_view(), name='dashboard-monnaie'),
    path('points-journaliers/<int:pk>/pdf/', PointJournalierPdfView.as_view(), name='point-journalier-pdf'),
]