from django.contrib import admin

from .models import Consulta, HistoricoVacina


@admin.register(HistoricoVacina)
class HistoricoVacinaAdmin(admin.ModelAdmin):
    list_display = ('animal', 'nome_vacina', 'data_aplicacao', 'proxima_dose')
    search_fields = ('animal__nome', 'nome_vacina')


@admin.register(Consulta)
class ConsultaAdmin(admin.ModelAdmin):
    list_display = ('animal', 'data_consulta', 'veterinario')
    search_fields = ('animal__nome', 'veterinario')
