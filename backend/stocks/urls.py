from rest_framework.routers import DefaultRouter

from .views import MouvementStockViewSet, StockViewSet
from .views import MouvementStockViewSet, StockViewSet, TransfertViewSet

router = DefaultRouter()
router.register("mouvements", MouvementStockViewSet)
router.register("stocks", StockViewSet)
router.register("transferts", TransfertViewSet)

urlpatterns = router.urls