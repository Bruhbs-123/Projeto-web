from django.contrib import admin

from .models import Animal


@admin.register(Animal)
class AnimalAdmin(admin.ModelAdmin):
    list_display = ('nome', 'especie', 'raca', 'idade', 'porte', 'cep', 'disponivel_adocao', 'tutor')
    list_filter = ('especie', 'porte', 'disponivel_adocao')
    search_fields = ('nome', 'raca', 'cep')
