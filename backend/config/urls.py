from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenRefreshView
from users.views import EcoTokenView, me

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/login/", EcoTokenView.as_view()),
    path("api/auth/refresh/", TokenRefreshView.as_view()),
    path("api/auth/me/", me),
    path("api/", include("referentiel.urls")),
    path("api/", include("catalogue.urls")),
    path("api/", include("stocks.urls")),
    path("api/", include("commandes.urls")),

]