from rest_framework.routers import DefaultRouter

from .views import MouvementStockViewSet, StockViewSet
from .views import AlerteViewSet, MouvementStockViewSet, StockViewSet, TransfertViewSet

router = DefaultRouter()
router.register("mouvements", MouvementStockViewSet)
router.register("stocks", StockViewSet)
router.register("transferts", TransfertViewSet)
router.register("alertes", AlerteViewSet, basename="alerte")

urlpatterns = router.urls