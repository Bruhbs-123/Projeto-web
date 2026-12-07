from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.mixins import AccessMixin
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import Resolver404, resolve, reverse
from django.utils.http import url_has_allowed_host_and_scheme
from urllib.parse import parse_qs, urlsplit
from django.views.decorators.http import require_POST

from .demo import CONTAS_DEMO, obter_usuario_demo
from .forms import CadastroForm


def cadastro(request):
    if request.method == 'POST':
        form = CadastroForm(request.POST)
        if form.is_valid():
            usuario = form.save()
            login(request, usuario)
            messages.success(request, 'Conta criada com sucesso! Você já entrou no sistema.')
            return redirect('home')
    else:
        form = CadastroForm()
    return render(request, 'registration/cadastro.html', {'form': form})


def pagina_publica(endereco):
    try:
        rota = resolve(urlsplit(endereco).path)
    except Resolver404:
        return False
    if rota.url_name == 'login' or rota.app_name == 'admin':
        return False
    classe = getattr(rota.func, 'view_class', None)
    if classe and issubclass(classe, AccessMixin):
        return False
    return not hasattr(rota.func, 'redirect_field_name')


@require_POST
def entrar_demo(request, perfil):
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

    voltar = request.POST.get('next', '')
    if urlsplit(voltar).path == reverse('login'):
        voltar = parse_qs(urlsplit(voltar).query).get('next', [''])[0]
    if not url_has_allowed_host_and_scheme(voltar, allowed_hosts={request.get_host()}):
        voltar = 'home'
    elif perfil == 'visitante' and not pagina_publica(voltar):
        voltar = 'home'
    return redirect(voltar)


def csrf_falhou(request, reason=''):
    messages.warning(request, 'A página estava desatualizada (você trocou de perfil em outra aba?). '
                              'Ela foi recarregada: é só tentar de novo.')
    voltar = request.META.get('HTTP_REFERER', '')
    if not url_has_allowed_host_and_scheme(voltar, allowed_hosts={request.get_host()}):
        voltar = 'home'
    return redirect(voltar)
