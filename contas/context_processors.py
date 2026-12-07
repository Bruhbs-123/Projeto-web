from django.conf import settings


def demo(request):
    """Deixa a variável DEMO_MODE disponível em todos os templates."""
    return {'DEMO_MODE': settings.DEMO_MODE}
