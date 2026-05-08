from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views
from .views import (
    facture_vente,
    RapportVentesView,
    RapportVentesExcelView,
    RapportStatsView,
    UtilisateurListView,
)

router = DefaultRouter()
router.register(r'categories', views.CategorieViewSet)
router.register(r'produits', views.ProduitViewSet)
router.register(r'clients', views.ClientViewSet)
router.register(r'ventes', views.VenteViewSet)
router.register(r'fournisseurs', views.FournisseurViewSet)
router.register(r'achats', views.AchatViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('statistiques/', views.StatistiquesView.as_view(), name='statistiques'),
    path('ventes/<int:pk>/facture/', facture_vente, name='facture-vente'),
    path('rapports/ventes/', RapportVentesView.as_view(), name='rapport-ventes'),
    path('rapports/ventes/excel/', RapportVentesExcelView.as_view(), name='rapport-ventes-excel'),
    path('rapports/stats/', RapportStatsView.as_view(), name='rapport-stats'),
    path('utilisateurs/', UtilisateurListView.as_view(), name='utilisateurs-list'),
]