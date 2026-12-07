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
            login(request, usuario)  # já entra logado depois de se cadastrar
            messages.success(request, 'Conta criada com sucesso! Você já entrou no sistema.')
            return redirect('home')
    else:
        form = CadastroForm()
    return render(request, 'registration/cadastro.html', {'form': form})


def pagina_publica(endereco):
    """Diz se uma página do site abre sem login (usado ao virar visitante).

    - Views em classe protegidas herdam de AccessMixin (LoginRequiredMixin, PermissionRequiredMixin).
    - Views em função com @login_required / @permission_required ganham o atributo redirect_field_name.
    - A tela de login e o /admin/ também não servem para o visitante.
    """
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
    # Clicou na barra estando na tela de login: segue para a página que a pessoa queria abrir.
    if urlsplit(voltar).path == reverse('login'):
        voltar = parse_qs(urlsplit(voltar).query).get('next', [''])[0]
    if not url_has_allowed_host_and_scheme(voltar, allowed_hosts={request.get_host()}):
        voltar = 'home'
    # Visitante numa página privada (ex.: Adotantes) cairia na tela de login: vai para a página inicial.
    elif perfil == 'visitante' and not pagina_publica(voltar):
        voltar = 'home'
    return redirect(voltar)


def csrf_falhou(request, reason=''):
    """Página amigável quando o código de segurança do formulário (CSRF) está vencido.

    Acontece, por exemplo, quando a pessoa troca de perfil numa aba e depois clica
    num botão de outra aba aberta antes da troca: o Django gera um código novo a cada
    login, e o da página antiga deixa de valer. Em vez da página crua de "403 Proibido",
    voltamos para a página anterior com um aviso; é só clicar de novo.
    """
    messages.warning(request, 'A página estava desatualizada (você trocou de perfil em outra aba?). '
                              'Ela foi recarregada: é só tentar de novo.')
    voltar = request.META.get('HTTP_REFERER', '')
    if not url_has_allowed_host_and_scheme(voltar, allowed_hosts={request.get_host()}):
        voltar = 'home'
    return redirect(voltar)
