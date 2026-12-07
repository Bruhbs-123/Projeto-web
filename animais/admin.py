from django.contrib import admin

from .models import Adocao, Animal


@admin.register(Animal)
class AnimalAdmin(admin.ModelAdmin):
    list_display = ("nome", "especie", "porte", "idade", "status", "abrigo", "tutor")
    list_filter = ("status", "especie", "porte")
    search_fields = ("nome", "raca")


@admin.register(Adocao)
class AdocaoAdmin(admin.ModelAdmin):
    list_display = ("animal", "tutor", "data")
    list_filter = ("data",)
