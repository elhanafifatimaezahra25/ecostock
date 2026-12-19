"""Tests de l'authentification JWT et des rôles (ECO-24)."""
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from .models import User


class AuthentificationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("gest", password="motdepasse", role="GESTIONNAIRE")

    def login(self, password="motdepasse"):
        return self.client.post("/api/auth/login/", {"username": "gest", "password": password}, format="json")

    def test_login_renvoie_access_et_refresh(self):
        r = self.login()
        self.assertEqual(r.status_code, 200)
        self.assertIn("access", r.data)
        self.assertIn("refresh", r.data)

    def test_le_token_contient_le_role_et_le_nom(self):
        token = AccessToken(self.login().data["access"])
        self.assertEqual(token["role"], "GESTIONNAIRE")
        self.assertEqual(token["username"], "gest")

    def test_mauvais_mot_de_passe_refuse(self):
        self.assertEqual(self.login(password="faux").status_code, 401)

    def test_refresh_donne_un_nouveau_access(self):
        refresh = self.login().data["refresh"]
        r = self.client.post("/api/auth/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertIn("access", r.data)

    def test_me_avec_token(self):
        access = self.login().data["access"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        r = self.client.get("/api/auth/me/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data, {"id": self.user.id, "username": "gest", "role": "GESTIONNAIRE"})

    def test_me_sans_token_refuse(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_token_invalide_refuse(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer nimportequoi")
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_role_par_defaut_gestionnaire(self):
        self.assertEqual(User.objects.create_user("nouveau", password="x").role, "GESTIONNAIRE")
