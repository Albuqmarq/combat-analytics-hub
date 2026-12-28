from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0002_dados_reais"),
    ]

    operations = [
        migrations.AddField(
            model_name="fighter",
            name="records",
            field=models.JSONField(blank=True, default=list, verbose_name="Cartel por categoria"),
        ),
    ]
