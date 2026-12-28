import os
import secrets

from django.core.management import call_command
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .fields import JSON_TO_MODEL
from .models import Fighter


@api_view(["GET"])
def health(request):
    return Response({"status": "ok", "service": "data"})


@api_view(["GET"])
def catalog(request):
    """Catálogo completo, no formato JSON que o gateway consome."""
    rows = Fighter.objects.values(*JSON_TO_MODEL.values())
    return Response([{key: row[column] for key, column in JSON_TO_MODEL.items()} for row in rows])


@api_view(["POST"])
def reload_catalog(request):
    """Recarrega o banco a partir do JSON. Chamado pelo MLOps ao fim da atualização."""
    expected = os.getenv("INTERNAL_API_KEY", "")
    if not expected or not secrets.compare_digest(request.headers.get("x-internal-api-key", ""), expected):
        return Response({"detail": "Acesso negado"}, status=403)
    call_command("load_catalog")
    return Response({"status": "ok", "total": Fighter.objects.count()})
