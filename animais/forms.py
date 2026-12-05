import re
from datetime import date

from django import forms

from .models import Animal


class AnimalForm(forms.ModelForm):
    class Meta:
        model = Animal
        fields = ['nome', 'especie', 'raca', 'idade', 'porte', 'descricao',
                  'cep', 'foto_url', 'tutor', 'disponivel_adocao', 'data_adocao']
        labels = {
            'especie': 'Espécie', 'raca': 'Raça', 'descricao': 'Descrição', 'cep': 'CEP',
            'foto_url': 'Foto (URL)', 'disponivel_adocao': 'Disponível para adoção',
            'data_adocao': 'Data da adoção',
        }
        widgets = {
            'data_adocao': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'descricao': forms.Textarea(attrs={'rows': 3}),
        }

    def clean_idade(self):
        idade = self.cleaned_data['idade']
        if idade < 0 or idade > 40:
            raise forms.ValidationError('A idade deve estar entre 0 e 40 anos.')
        return idade

    def clean_cep(self):
        cep = re.sub(r'\D', '', self.cleaned_data.get('cep') or '')
        if len(cep) != 8:
            raise forms.ValidationError('O CEP deve ter 8 dígitos.')
        return cep

    def clean_data_adocao(self):
        data = self.cleaned_data.get('data_adocao')
        if data and data > date.today():
            raise forms.ValidationError('A data de adoção não pode ser futura.')
        return data
