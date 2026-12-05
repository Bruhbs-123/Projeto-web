from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST


def proximo_seguro(request, padrao='animal-list'):
    """Só redireciona para o ?next= se ele for deste mesmo site."""
    destino = request.POST.get('next') or request.GET.get('next')
    if destino and url_has_allowed_host_and_scheme(
        destino, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return destino
    return padrao


# Página de login
def login_view(request):
    if request.user.is_authenticated:
        return redirect('animal-list')
    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        # Método para verificar as credenciais
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)  # cria a sessão
            messages.success(request, f'Bem-vindo(a), {user.username}!')
            return redirect(proximo_seguro(request))
        messages.error(request, 'Usuário ou senha inválidos.')
    return render(request, 'login.html', {'next': request.GET.get('next', '')})


# Logout (só por POST, para não sair da conta por um simples link)
@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, 'Você saiu da sua conta.')
    return redirect('login')
