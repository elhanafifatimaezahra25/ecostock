from rest_framework.routers import DefaultRouter
from .views import BonCommandeViewSet

router = DefaultRouter()
router.register("commandes", BonCommandeViewSet, basename="commande")

urlpatterns = router.urls