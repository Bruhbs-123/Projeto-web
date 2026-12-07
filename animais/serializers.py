from rest_framework import serializers

from .models import Animal


class AnimalSerializer(serializers.ModelSerializer):
    porte_nome = serializers.CharField(source="get_porte_display", read_only=True)
    especie_nome = serializers.CharField(source="get_especie_display", read_only=True)
    abrigo_nome = serializers.CharField(source="abrigo.nome", read_only=True, default=None, allow_null=True)

    class Meta:
        model = Animal
        fields = [
            "id", "nome", "especie", "especie_nome", "raca", "idade",
            "porte", "porte_nome", "descricao", "cep", "foto_url", "abrigo_nome",
        ]
