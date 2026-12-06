import re

from .models import Animal

ESPECIES = [valor for valor, _ in Animal.ESPECIE_CHOICES]
PORTES = [valor for valor, _ in Animal.PORTE_CHOICES]


def filtrar_animais(queryset, parametros):
    erros = {}

    especie = (parametros.get('especie') or '').strip().lower()
    if especie:
        if especie in ESPECIES:
            queryset = queryset.filter(especie=especie)
        else:
            erros['especie'] = f"Espécie inválida. Use: {', '.join(ESPECIES)}."

    porte = (parametros.get('porte') or '').strip().upper()
    if porte:
        if porte in PORTES:
            queryset = queryset.filter(porte=porte)
        else:
            erros['porte'] = f"Porte inválido. Use: {', '.join(PORTES)}."

    idade = (parametros.get('idade') or '').strip()
    if idade:
        if idade.isdigit():
            queryset = queryset.filter(idade=int(idade))
        else:
            erros['idade'] = 'A idade deve ser um número inteiro (anos).'

    cep = re.sub(r'\D', '', parametros.get('cep') or '')
    if parametros.get('cep'):
        if len(cep) == 8:
            queryset = queryset.filter(cep__in=[cep, f'{cep[:5]}-{cep[5:]}'])
        else:
            erros['cep'] = 'O CEP deve ter 8 dígitos.'

    return queryset, erros
