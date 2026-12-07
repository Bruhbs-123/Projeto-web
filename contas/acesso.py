"""Regra de "quem cuida de quem".

Os perfis (grupos) dizem O QUE cada um pode fazer: um Abrigo cadastra animais,
qualquer perfil pode registrar vacinas etc. Este arquivo diz DE QUEM são os dados:

- O abrigo é dono dos animais que cadastrou. Só ele edita ou exclui esses animais
  e registra a adoção deles.
- A saúde (vacinas e consultas) é de quem está cuidando do animal agora:
    * antes da adoção, o abrigo que tem o animal;
    * depois da adoção, o tutor que adotou.
- Os outros (outros abrigos, outros tutores, visitantes) não veem nem editam
  a saúde do animal.
- O administrador (superusuário) vê e edita tudo.
"""
from django.db.models import Q

from animais.models import Animal


def abrigo_do_usuario(usuario):
    """O abrigo ligado à conta, ou None."""
    return getattr(usuario, 'abrigo', None) if usuario.is_authenticated else None


def tutor_do_usuario(usuario):
    """O tutor ligado à conta, ou None."""
    return getattr(usuario, 'tutor', None) if usuario.is_authenticated else None


def animais_do_abrigo(usuario):
    """Animais que esta conta pode editar, excluir e dar para adoção."""
    if usuario.is_superuser:
        return Animal.objects.all()
    abrigo = abrigo_do_usuario(usuario)
    if abrigo is None:
        return Animal.objects.none()
    return Animal.objects.filter(abrigo=abrigo)


def animais_sob_cuidado(usuario):
    """Animais cuja saúde esta conta pode ver e editar."""
    if usuario.is_superuser:
        return Animal.objects.all()
    filtro = Q(pk__in=[])  # começa vazio ("nenhum animal")
    abrigo = abrigo_do_usuario(usuario)
    if abrigo is not None:
        filtro |= Q(abrigo=abrigo) & ~Q(status='adotado')
    tutor = tutor_do_usuario(usuario)
    if tutor is not None:
        filtro |= Q(tutor=tutor, status='adotado')
    return Animal.objects.filter(filtro)


def cuida_do_animal(usuario, animal):
    """True se a conta pode ver e editar a saúde deste animal."""
    return animais_sob_cuidado(usuario).filter(pk=animal.pk).exists()
