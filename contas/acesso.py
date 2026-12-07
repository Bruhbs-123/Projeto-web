from django.db.models import Q

from animais.models import Animal


def abrigo_do_usuario(usuario):
    return getattr(usuario, 'abrigo', None) if usuario.is_authenticated else None


def tutor_do_usuario(usuario):
    return getattr(usuario, 'tutor', None) if usuario.is_authenticated else None


def animais_do_abrigo(usuario):
    if usuario.is_superuser:
        return Animal.objects.all()
    abrigo = abrigo_do_usuario(usuario)
    if abrigo is None:
        return Animal.objects.none()
    return Animal.objects.filter(abrigo=abrigo)


def animais_sob_cuidado(usuario):
    if usuario.is_superuser:
        return Animal.objects.all()
    filtro = Q(pk__in=[])
    abrigo = abrigo_do_usuario(usuario)
    if abrigo is not None:
        filtro |= Q(abrigo=abrigo) & ~Q(status='adotado')
    tutor = tutor_do_usuario(usuario)
    if tutor is not None:
        filtro |= Q(tutor=tutor, status='adotado')
    return Animal.objects.filter(filtro)


def cuida_do_animal(usuario, animal):
    return animais_sob_cuidado(usuario).filter(pk=animal.pk).exists()
