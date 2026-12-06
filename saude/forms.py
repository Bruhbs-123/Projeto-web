from django import forms

from .models import HistoricoVacina


class HistoricoVacinaForm(forms.ModelForm):
    class Meta:
        model = HistoricoVacina
        fields = ['animal', 'nome_vacina', 'data_aplicacao', 'proxima_dose']
        labels = {
            'nome_vacina': 'Vacina', 'data_aplicacao': 'Data de aplicação', 'proxima_dose': 'Próxima dose',
        }
        widgets = {
            'data_aplicacao': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'proxima_dose': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        }
