from rest_framework.routers import DefaultRouter
from .views import CategorieViewSet, ProduitViewSet

router = DefaultRouter()
router.register("categories", CategorieViewSet)
router.register("produits", ProduitViewSet)

urlpatterns = router.urls