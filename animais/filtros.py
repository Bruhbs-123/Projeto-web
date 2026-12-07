"""Filtros de busca de animais.

Filtros aceitos: especie, porte, idade_max, cep e abrigo (id).
Usado em dois lugares, para as duas buscas funcionarem igual:
- na tela de busca (AnimalListView)
- na API pública (AnimalViewSet)
"""


def filtrar_animais(animais, params):
    """Recebe uma lista de animais (QuerySet) e os parâmetros da URL; devolve a lista filtrada."""
    especie = params.get("especie")
    if especie:
        animais = animais.filter(especie=especie)

    porte = params.get("porte")
    if porte:
        animais = animais.filter(porte=porte.upper())

    idade_max = params.get("idade_max")
    if idade_max and idade_max.isdigit():
        animais = animais.filter(idade__lte=int(idade_max))

    cep = params.get("cep")
    if cep:
        # Mesma região = mesmos 5 primeiros dígitos do CEP.
        animais = animais.filter(cep__startswith=cep.replace("-", "")[:5])

    abrigo = params.get("abrigo")
    if abrigo and abrigo.isdigit():
        animais = animais.filter(abrigo_id=int(abrigo))

    return animais
