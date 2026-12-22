from django.contrib import admin

from .models import Fighter


@admin.register(Fighter)
class FighterAdmin(admin.ModelAdmin):
    """Listar, buscar, filtrar e corrigir atletas."""

    list_display = ("name", "nickname", "category", "record", "elo", "last_fight_date", "country")
    list_filter = ("category", "stance")
    search_fields = ("id", "name", "nickname", "country")
    readonly_fields = ("ufcstats_id", "corrected")
    ordering = ("-elo",)
    list_per_page = 50

    @admin.display(description="Campos corrigidos à mão")
    def corrected(self, obj):
        return ", ".join(obj.manual_fields) or "nenhum"

    def save_model(self, request, obj, form, change):
        # O que foi corrigido aqui deixa de ser sobrescrito pela atualização automática.
        # Compara com o banco: o formulário acusa mudança em campo JSON vazio sem ter havido.
        if change:
            before = Fighter.objects.get(pk=obj.pk)
            edited = {f for f in form.changed_data if (getattr(before, f) or None) != (getattr(obj, f) or None)}
            obj.manual_fields = sorted(set(obj.manual_fields) | edited)
        super().save_model(request, obj, form, change)
