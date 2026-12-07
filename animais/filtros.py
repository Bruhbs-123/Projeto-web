def filtrar_animais(animais, params):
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
        animais = animais.filter(cep__startswith=cep.replace("-", "")[:5])

    abrigo = params.get("abrigo")
    if abrigo and abrigo.isdigit():
        animais = animais.filter(abrigo_id=int(abrigo))

    return animais
