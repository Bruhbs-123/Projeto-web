from django.contrib import admin

from .models import Abrigo, Tutor


@admin.register(Tutor)
class TutorAdmin(admin.ModelAdmin):
    list_display = ("nome", "email", "telefone", "cep")
    search_fields = ("nome", "email")


@admin.register(Abrigo)
class AbrigoAdmin(admin.ModelAdmin):
    list_display = ("nome", "responsavel", "email", "telefone")
    search_fields = ("nome", "email")
