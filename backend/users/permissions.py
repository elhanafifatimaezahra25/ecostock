from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdminRole(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == "ADMIN"


class IsAdminOrReadOnly(BasePermission):
    """Lecture pour tous les connectés, écriture pour l'Administrateur."""
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.method in SAFE_METHODS or request.user.role == "ADMIN"



class IsGestionnaireOrAdmin(BasePermission):
    """Lecture pour tous les connectés, écriture pour Administrateur et Gestionnaire."""
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return request.method in SAFE_METHODS or request.user.role in ("ADMIN", "GESTIONNAIRE")