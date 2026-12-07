from django.conf import settings


def demo(request):
    """Deixa a variável DEMO_MODE disponível em todos os templates."""
    return {'DEMO_MODE': settings.DEMO_MODE}


def pedidos_pendentes(request):
    """Quantos pedidos de adoção esperam resposta do abrigo (aparece no menu, como um aviso)."""
    usuario = getattr(request, 'user', None)
    if usuario is None or not usuario.is_authenticated:
        return {}
    from animais.models import SolicitacaoAdocao
    from .acesso import abrigo_do_usuario, animais_do_abrigo
    if not (usuario.is_superuser or abrigo_do_usuario(usuario)):
        return {}
    total = SolicitacaoAdocao.objects.filter(status='pendente', animal__in=animais_do_abrigo(usuario)).count()
    return {'PEDIDOS_PENDENTES': total}


# Em qual item do menu cada página fica (para destacar o item da página atual).
SECOES = {
    'inicio': {'home', 'animal-list', 'animal-detail', 'animal-create', 'animal-update', 'animal-delete',
               'solicitar-adocao'},
    'abrigos': {'abrigo-list', 'abrigo-create', 'abrigo-update', 'abrigo-delete'},
    'adocoes': {'solicitacao-list', 'adocao-list', 'adocao-create', 'animal-relatorio-adocoes',
                'tutor-list', 'tutor-create', 'tutor-update', 'tutor-delete'},
}


def navegacao(request):
    """Diz ao menu qual seção está aberta (SECAO) e qual aba interna (ABA)."""
    rota = getattr(request, 'resolver_match', None)
    if rota is None:
        return {}
    if rota.namespace == 'saude':
        return {'SECAO': 'saude', 'ABA': rota.url_name}
    secao = next((nome for nome, rotas in SECOES.items() if rota.url_name in rotas), '')
    usuario = getattr(request, 'user', None)
    eh_abrigo = usuario is not None and usuario.is_authenticated and (
        usuario.is_superuser or hasattr(usuario, 'abrigo'))
    if secao == 'adocoes' and not eh_abrigo:
        # Para o tutor, "Meus pedidos" é item próprio e o cadastro fica no menu da conta.
        secao = 'pedidos' if rota.url_name == 'solicitacao-list' else 'conta'
    return {'SECAO': secao, 'ABA': rota.url_name}
