from django import forms

from .models import Adocao, Animal


class AnimalForm(forms.ModelForm):
    class Meta:
        model = Animal
        fields = ["nome", "especie", "raca", "idade", "porte", "descricao",
                  "cep", "foto_url", "abrigo", "status"]
        help_texts = {
            "foto_url": "Endereço da imagem (geralmente termina em .jpg ou .png). "
                        "No navegador: clique com o botão direito na foto e escolha "
                        "\"Copiar endereço da imagem\".",
        }


class AdocaoForm(forms.ModelForm):
    class Meta:
        model = Adocao
        fields = ["animal", "tutor", "data", "observacoes"]
        widgets = {"data": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Só aparecem no menu animais que ainda podem ser adotados.
        self.fields["animal"].queryset = Animal.objects.filter(status__in=["disponivel", "em_processo"])
