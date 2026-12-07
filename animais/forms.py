from django import forms

from .models import Adocao, Animal, SolicitacaoAdocao


TAMANHO_MAXIMO_FOTO = 5 * 1024 * 1024


class AnimalForm(forms.ModelForm):
    class Meta:
        model = Animal
        fields = ["nome", "especie", "raca", "idade", "porte", "descricao",
                  "cep", "foto", "foto_url", "abrigo", "status"]
        widgets = {"foto": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"})}
        help_texts = {
            "foto": "Foto real do animal (JPG, PNG ou WEBP, até 5 MB). É ela que aparece para quem quer adotar.",
            "foto_url": "Usada só se você não enviar a foto. Ao escolher a raça, o site sugere uma foto "
                        "ilustrativa (Dog API / Cat API), que aparece com o aviso \"Foto ilustrativa da raça\".",
        }

    def clean_foto(self):
        foto = self.cleaned_data.get("foto")
        if foto and hasattr(foto, "size") and foto.size > TAMANHO_MAXIMO_FOTO:
            raise forms.ValidationError("A foto passa de 5 MB. Envie uma imagem menor.")
        return foto


class AdocaoForm(forms.ModelForm):
    class Meta:
        model = Adocao
        fields = ["animal", "tutor", "data", "observacoes"]
        widgets = {"data": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["animal"].queryset = Animal.objects.filter(status__in=["disponivel", "em_processo"])


class SolicitacaoForm(forms.ModelForm):

    class Meta:
        model = SolicitacaoAdocao
        fields = ["mensagem"]
        widgets = {"mensagem": forms.Textarea(attrs={"rows": 4})}
        help_texts = {"mensagem": "Opcional. Ex.: onde você mora (casa ou apartamento), se tem outros "
                                  "animais e por que quer adotar. Ajuda o abrigo a responder mais rápido."}
