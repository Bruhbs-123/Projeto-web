from rest_framework import serializers

from .models import Animal


class AnimalSerializer(serializers.ModelSerializer):
    porte_nome = serializers.CharField(source="get_porte_display", read_only=True)
    especie_nome = serializers.CharField(source="get_especie_display", read_only=True)
    abrigo_nome = serializers.CharField(source="abrigo.nome", read_only=True, default=None, allow_null=True)
    # foto: endereço completo da foto real (null se o abrigo não enviou).
    # foto_ilustrativa: true quando só existe a foto da raça (foto_url), que não é o próprio animal.
    foto = serializers.ImageField(read_only=True)
    foto_ilustrativa = serializers.BooleanField(read_only=True)

    class Meta:
        model = Animal
        fields = [
            "id", "nome", "especie", "especie_nome", "raca", "idade",
            "porte", "porte_nome", "descricao", "cep", "foto", "foto_url", "foto_ilustrativa", "abrigo_nome",
            "status",
        ]
        read_only_fields = ["status"]

    def validate_idade(self, valor):
        if valor < 0 or valor > 40:
            raise serializers.ValidationError("A idade deve estar entre 0 e 40 anos.")
        return valor

    def validate_cep(self, valor):
        digitos = "".join(c for c in valor if c.isdigit())
        if len(digitos) != 8:
            raise serializers.ValidationError("O CEP deve ter 8 dígitos.")
        return f"{digitos[:5]}-{digitos[5:]}"
