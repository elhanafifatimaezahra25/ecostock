from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    AlerteViewSet,
    MouvementStockViewSet,
    StockViewSet,
    TransfertViewSet,
    ValorisationView,
)

router = DefaultRouter()
router.register("mouvements", MouvementStockViewSet)
router.register("stocks", StockViewSet)
router.register("transferts", TransfertViewSet)
router.register("alertes", AlerteViewSet, basename="alerte")

urlpatterns = router.urls + [
    path("valorisation/", ValorisationView.as_view(), name="valorisation"),
]