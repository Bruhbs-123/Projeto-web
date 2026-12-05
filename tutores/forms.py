from django import forms

from .models import Tutor


class TutorForm(forms.ModelForm):
    class Meta:
        model = Tutor
        fields = ["nome", "email", "telefone", "cep", "endereco"]
        labels = {"email": "E-mail", "cep": "CEP", "endereco": "Endereço"}
