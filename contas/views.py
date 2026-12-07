from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from animais.models import Animal

from .demo import CONTAS_DEMO, obter_usuario_demo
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
            messages.success(request, 'Conta criada com sucesso! Você já entrou no sistema.')
            return redirect('home')
    else:
        form = CadastroForm()
    return render(request, 'registration/cadastro.html', {'form': form})


@require_POST
def entrar_demo(request, perfil):
    """Modo demonstração: troca de perfil com um clique, sem senha."""
    if not settings.DEMO_MODE:
        raise Http404()

    if perfil == 'visitante':
        logout(request)
        messages.info(request, 'Modo demonstração: agora você está vendo o site como visitante (sem login).')
    elif perfil in CONTAS_DEMO:
        usuario = obter_usuario_demo(perfil)
        login(request, usuario, backend='django.contrib.auth.backends.ModelBackend')
        messages.info(request, f'Modo demonstração: agora você está vendo o site como {usuario.first_name}.')
    else:
        raise Http404()

    # Volta para a página onde a pessoa estava (só se for deste mesmo site).
    voltar = request.POST.get('next', '')
    if not url_has_allowed_host_and_scheme(voltar, allowed_hosts={request.get_host()}):
        voltar = 'home'
    return redirect(voltar)
