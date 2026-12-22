import json
import tempfile
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management import call_command
from django.forms.models import model_to_dict
from django.test import TestCase, override_settings

from .models import Fighter


@override_settings(STORAGES={
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
})
class CatalogTests(TestCase):
    def load(self, *fighters):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "fighters.json"
            path.write_text(json.dumps(fighters), encoding="utf-8")
            call_command("load_catalog", path=str(path), verbosity=0)

    def edit(self, fighter, **changes):
        self.client.force_login(User.objects.create_superuser("admin", password="x"))
        data = {}
        for key, value in {**model_to_dict(fighter), **changes}.items():
            data[key] = json.dumps(value) if isinstance(value, (dict, list)) else "" if value is None else value
        data["photo"] = json.dumps(fighter.photo)
        response = self.client.post(f"/admin/catalog/fighter/{fighter.pk}/change/", data)
        self.assertEqual(response.status_code, 302, getattr(response, "context", None) and response.context["errors"])

    def test_correcao_do_admin_sobrevive_a_atualizacao(self):
        self.load({"id": "ana", "name": "Ana", "record": "1-0", "elo": 1500})
        self.edit(Fighter.objects.get(pk="ana"), country="Brasil")
        self.assertEqual(Fighter.objects.get(pk="ana").manual_fields, ["country"])
        self.load({"id": "ana", "name": "Ana", "record": "2-0", "elo": 1520, "country": None})
        ana = Fighter.objects.get(pk="ana")
        self.assertEqual((ana.country, ana.record), ("Brasil", "2-0"))

    def test_quem_sai_do_catalogo_so_fica_se_foi_corrigido(self):
        self.load({"id": "ana", "name": "Ana"}, {"id": "bia", "name": "Bia"})
        Fighter.objects.filter(pk="ana").update(manual_fields=["country"])
        self.load({"id": "cris", "name": "Cris"})
        self.assertEqual(set(Fighter.objects.values_list("id", flat=True)), {"ana", "cris"})

    def test_ausente_sai_como_null(self):
        self.load({"id": "ana", "name": "Ana", "reachCm": None})
        self.assertIsNone(self.client.get("/api/catalog/").json()[0]["reachCm"])

    def test_recarga_exige_chave(self):
        self.assertEqual(self.client.post("/api/catalog/reload/").status_code, 403)
