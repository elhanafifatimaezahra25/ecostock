from rest_framework import viewsets
from users.permissions import IsAdminOrReadOnly
from .models import Entrepot, Fournisseur
from .serializers import EntrepotSerializer, FournisseurSerializer


class EntrepotViewSet(viewsets.ModelViewSet):
    queryset = Entrepot.objects.all().order_by("code")
    serializer_class = EntrepotSerializer
    permission_classes = [IsAdminOrReadOnly]


class FournisseurViewSet(viewsets.ModelViewSet):
    queryset = Fournisseur.objects.all().order_by("nom")
    serializer_class = FournisseurSerializer
    permission_classes = [IsAdminOrReadOnly]