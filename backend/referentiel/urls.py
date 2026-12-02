from rest_framework.routers import DefaultRouter
from .views import EntrepotViewSet, FournisseurViewSet

router = DefaultRouter()
router.register("entrepots", EntrepotViewSet)
router.register("fournisseurs", FournisseurViewSet)

urlpatterns = router.urls