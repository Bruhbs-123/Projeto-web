from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group, User


class CadastroForm(UserCreationForm):
    PERFIL_CHOICES = [
        ('Abrigo', 'Abrigo / ONG (cadastro animais para adoção)'),
        ('Tutor', 'Tutor (acompanho a saúde do meu pet)'),
    ]

    first_name = forms.CharField(label='Nome', max_length=150)
    email = forms.EmailField(label='E-mail')
    perfil = forms.ChoiceField(label='Perfil', choices=PERFIL_CHOICES, widget=forms.RadioSelect)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ['username', 'first_name', 'email']

    def save(self, commit=True):
        usuario = super().save(commit=commit)
        if commit:
            usuario.groups.add(Group.objects.get(name=self.cleaned_data['perfil']))
        return usuario
