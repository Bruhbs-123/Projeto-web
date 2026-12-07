import datetime

import django.db.models.deletion
from django.db import migrations, models


def copiar_dados_antigos(apps, schema_editor):
    """Converte os campos antigos para os novos antes de apagá-los.

    - disponivel_adocao=True  -> status 'disponivel'
    - disponivel_adocao=False -> status 'adotado'
    - animal adotado com data_adocao e tutor -> vira um registro de Adocao
    """
    Animal = apps.get_model('animais', 'Animal')
    Adocao = apps.get_model('animais', 'Adocao')
    for animal in Animal.objects.all():
        if animal.disponivel_adocao:
            animal.status = 'disponivel'
        else:
            animal.status = 'adotado'
            if animal.data_adocao and animal.tutor_id:
                Adocao.objects.create(animal=animal, tutor_id=animal.tutor_id, data=animal.data_adocao)
        animal.save()


class Migration(migrations.Migration):

    dependencies = [
        ('animais', '0002_animal_data_adocao'),
        ('tutores', '0002_abrigo_alter_tutor_options'),
    ]

    operations = [
        migrations.AlterModelOptions(
            name='animal',
            options={'verbose_name_plural': 'animais'},
        ),
        # 1. Cria os campos e a tabela novos
        migrations.AddField(
            model_name='animal',
            name='abrigo',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='animais', to='tutores.abrigo'),
        ),
        migrations.AddField(
            model_name='animal',
            name='status',
            field=models.CharField(choices=[('disponivel', 'Disponível'), ('em_processo', 'Em processo'), ('adotado', 'Adotado'), ('inativo', 'Inativo')], default='disponivel', max_length=20),
        ),
        migrations.CreateModel(
            name='Adocao',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('data', models.DateField(default=datetime.date.today)),
                ('observacoes', models.TextField(blank=True, null=True)),
                ('animal', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='adocoes', to='animais.animal')),
                ('tutor', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='adocoes', to='tutores.tutor')),
            ],
            options={
                'verbose_name': 'adoção',
                'verbose_name_plural': 'adoções',
            },
        ),
        # 2. Copia os dados dos campos antigos para os novos
        migrations.RunPython(copiar_dados_antigos, migrations.RunPython.noop),
        # 3. Só então apaga os campos antigos
        migrations.RemoveField(
            model_name='animal',
            name='data_adocao',
        ),
        migrations.RemoveField(
            model_name='animal',
            name='disponivel_adocao',
        ),
    ]
