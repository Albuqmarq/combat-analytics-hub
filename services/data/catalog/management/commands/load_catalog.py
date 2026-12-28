import json
import os

from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.fields import JSON_TO_MODEL
from catalog.models import Fighter


class Command(BaseCommand):
    help = "Atualiza o banco com o catálogo em JSON, preservando o que foi corrigido no Admin."

    def add_arguments(self, parser):
        parser.add_argument("--path", default=os.getenv("CATALOG_JSON", "/seed/fighters.json"))

    def handle(self, *args, **opts):
        if not os.path.exists(opts["path"]):
            self.stderr.write(self.style.WARNING(f"JSON nao encontrado em {opts['path']}; nada carregado."))
            return
        with open(opts["path"], encoding="utf-8") as fh:
            data = json.load(fh)
        if not data:
            self.stderr.write(self.style.WARNING("Catalogo vazio; banco mantido como esta."))
            return

        columns = [c for c in JSON_TO_MODEL.values() if c != "id"]
        with transaction.atomic():
            current = Fighter.objects.in_bulk()
            create, update = [], []
            for item in data:
                values = {column: item[key] for key, column in JSON_TO_MODEL.items() if key in item}
                fighter = current.get(item["id"])
                if fighter is None:
                    create.append(Fighter(**values))
                    continue
                for column, value in values.items():
                    if column not in fighter.manual_fields:
                        setattr(fighter, column, value)
                update.append(fighter)
            Fighter.objects.bulk_create(create, batch_size=500)
            Fighter.objects.bulk_update(update, columns, batch_size=200)
            # Quem saiu do catálogo é removido, a não ser que alguém o tenha corrigido à mão.
            stale = Fighter.objects.exclude(id__in=[d["id"] for d in data]).filter(manual_fields=[])
            removed, _ = stale.delete()
        self.stdout.write(self.style.SUCCESS(
            f"Catalogo: {len(create)} novos, {len(update)} atualizados, {removed} removidos."
        ))
