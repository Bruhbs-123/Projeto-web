from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group, User

from tutores.models import Abrigo, Tutor

# Para cada perfil, qual cadastro fica ligado à conta.
MODELO_DO_PERFIL = {'Abrigo': Abrigo, 'Tutor': Tutor}


class CadastroForm(UserCreationForm):
    PERFIL_CHOICES = [
        ('Abrigo', 'Abrigo / ONG (cadastro animais para adoção e cuido da saúde deles)'),
        ('Tutor', 'Tutor (acompanho a saúde do pet que adotei)'),
    ]

    first_name = forms.CharField(label='Nome (pessoa ou abrigo)', max_length=100)
    email = forms.EmailField(
        label='E-mail',
        help_text='Se você adotou um pet, use o mesmo e-mail que o abrigo cadastrou: '
                  'assim o pet já aparece na sua conta.',
    )
    telefone = forms.CharField(label='Telefone', max_length=20)
    perfil = forms.ChoiceField(label='Perfil', choices=PERFIL_CHOICES, widget=forms.RadioSelect)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ['username', 'first_name', 'email']

    def clean(self):
        dados = super().clean()
        modelo = MODELO_DO_PERFIL.get(dados.get('perfil'))
        email = dados.get('email')
        if modelo and email and modelo.objects.filter(email__iexact=email, usuario__isnull=False).exists():
            self.add_error('email', 'Já existe uma conta ligada a este e-mail.')
        return dados

    def save(self, commit=True):
        usuario = super().save(commit=commit)
        if commit:
            perfil = self.cleaned_data['perfil']
            usuario.groups.add(Group.objects.get(name=perfil))
            # Liga a conta ao cadastro de abrigo/tutor. Se o abrigo já tinha cadastrado
            # este tutor (com o mesmo e-mail), aproveita o cadastro e os pets dele.
            modelo = MODELO_DO_PERFIL[perfil]
            cadastro = modelo.objects.filter(email__iexact=self.cleaned_data['email']).first()
            if cadastro is None:
                cadastro = modelo(email=self.cleaned_data['email'])
            cadastro.nome = cadastro.nome or self.cleaned_data['first_name']
            cadastro.telefone = cadastro.telefone or self.cleaned_data['telefone']
            cadastro.usuario = usuario
            cadastro.save()
        return usuario
