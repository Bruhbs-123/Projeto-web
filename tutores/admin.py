from django.contrib import admin

from .models import Tutor


@admin.register(Tutor)
class TutorAdmin(admin.ModelAdmin):
    list_display = ('nome', 'email', 'telefone', 'cep')
    search_fields = ('nome', 'email')
