from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    AlerteViewSet,
    MouvementStockViewSet,
    StockViewSet,
    TransfertViewSet,
    ValorisationExportView,
    ValorisationView,
    PrevisionView,
    RotationView,
)

router = DefaultRouter()
router.register("mouvements", MouvementStockViewSet)
router.register("stocks", StockViewSet)
router.register("transferts", TransfertViewSet)
router.register("alertes", AlerteViewSet, basename="alerte")

urlpatterns = router.urls + [
    path("valorisation/", ValorisationView.as_view(), name="valorisation"),
    path("valorisation/export/", ValorisationExportView.as_view(), name="valorisation-export"),
    path("previsions/", PrevisionView.as_view(), name="previsions"),
    path("rotation/", RotationView.as_view(), name="rotation"),
]