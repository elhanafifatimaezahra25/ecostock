from rest_framework.routers import DefaultRouter

from .views import MouvementStockViewSet, StockViewSet

router = DefaultRouter()
router.register("mouvements", MouvementStockViewSet)
router.register("stocks", StockViewSet)

urlpatterns = router.urls