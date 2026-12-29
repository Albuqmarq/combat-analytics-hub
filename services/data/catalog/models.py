from django.db import models


class Fighter(models.Model):
    """Um atleta do catálogo. É o dono dos dados (migrations + Admin ficam aqui).
    Os campos escalares viram colunas (editáveis no Admin); stats e radar, que são
    estruturas aninhadas derivadas, ficam como JSON.

    Medida que a fonte nao tem fica vazia (null): nunca recebe um valor padrao."""

    id = models.CharField("Identificador", primary_key=True, max_length=120)
    ufcstats_id = models.CharField("ID no UFC Stats", max_length=16, blank=True, default="", db_index=True)
    name = models.CharField("Nome", max_length=120, db_index=True)
    nickname = models.CharField("Apelido", max_length=120, null=True, blank=True)
    category = models.CharField("Categoria", max_length=60, db_index=True, null=True, blank=True)
    record = models.CharField("Cartel", max_length=20, blank=True, default="")
    records = models.JSONField("Cartel por categoria", default=list, blank=True)
    country = models.CharField("País", max_length=60, null=True, blank=True)
    flag = models.CharField("Bandeira", max_length=16, null=True, blank=True)
    photo = models.JSONField("Foto (com autor e licença)", null=True, blank=True)

    birth_date = models.DateField("Nascimento", null=True, blank=True)
    last_fight_date = models.DateField("Última luta", null=True, blank=True, db_index=True)
    height_cm = models.FloatField("Altura (cm)", null=True, blank=True)
    reach_cm = models.FloatField("Envergadura (cm)", null=True, blank=True)
    weight_kg = models.FloatField("Peso (kg)", null=True, blank=True)
    stance = models.CharField("Base", max_length=20, null=True, blank=True)

    elo = models.FloatField("Rating Elo", default=1500, db_index=True)
    streak = models.IntegerField("Sequência", default=0)
    num_fights = models.IntegerField("Nº de lutas", default=0)
    win_rate = models.FloatField("Taxa de vitória", null=True, blank=True)
    finish_rate = models.FloatField("Taxa de finalização", null=True, blank=True)

    rolling = models.JSONField("Médias das últimas 5 lutas", default=dict, blank=True)
    stats = models.JSONField("Stats de carreira", default=dict, blank=True)
    radar = models.JSONField("Perfil de estilo", default=list, blank=True)
    last_fights = models.JSONField("Últimas lutas", default=list, blank=True)

    manual_fields = models.JSONField(
        "Campos corrigidos à mão", default=list, blank=True, editable=False,
        help_text="A atualização automática não sobrescreve estes campos.",
    )

    class Meta:
        ordering = ["-elo"]
        verbose_name = "Lutador"
        verbose_name_plural = "Lutadores"

    def __str__(self):
        return self.name
