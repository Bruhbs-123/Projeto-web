from django.contrib.auth import login
from django.shortcuts import redirect, render

from animais.models import Animal

from .forms import CadastroForm


def home(request):
    disponiveis = Animal.objects.filter(status='disponivel')
    return render(request, 'home.html', {
        'total_disponiveis': disponiveis.count(),
        'total_adotados': Animal.objects.filter(status='adotado').count(),
        'destaques': disponiveis.order_by('-id')[:6],
    })


def cadastro(request):
    if request.method == 'POST':
        form = CadastroForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)  # já entra logado depois de se cadastrar
            return redirect('home')
    else:
        form = CadastroForm()
    return render(request, 'registration/cadastro.html', {'form': form})
