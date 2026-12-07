from django import forms

from .models import Consulta, HistoricoVacina


class HistoricoVacinaForm(forms.ModelForm):
    class Meta:
        model = HistoricoVacina
        fields = ['animal', 'nome_vacina', 'data_aplicacao', 'proxima_dose']
        widgets = {
            'data_aplicacao': forms.DateInput(attrs={'type': 'date'}),
            'proxima_dose': forms.DateInput(attrs={'type': 'date'}),
        }


class ConsultaForm(forms.ModelForm):
    class Meta:
        model = Consulta
        fields = ['animal', 'data_consulta', 'veterinario', 'diagnostico', 'observacoes']
        widgets = {
            'data_consulta': forms.DateTimeInput(attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'),
        }
