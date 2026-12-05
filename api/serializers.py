import re
from datetime import date

from rest_framework import serializers

from animais.models import Animal
from saude.models import HistoricoVacina
from tutores.models import Tutor


class AnimalSerializer(serializers.ModelSerializer):
    especie_nome = serializers.CharField(source='get_especie_display', read_only=True)
    porte_nome = serializers.CharField(source='get_porte_display', read_only=True)

    class Meta:
        model = Animal
        fields = [
            'id', 'nome', 'especie', 'especie_nome', 'raca', 'idade',
            'porte', 'porte_nome', 'descricao', 'cep', 'foto_url',
            'disponivel_adocao', 'tutor', 'data_adocao',
        ]
        # O tutor aparece só pelo id: os dados pessoais dele não são expostos.
        extra_kwargs = {'tutor': {'required': False, 'allow_null': True}}

    def validate_idade(self, valor):
        if valor < 0 or valor > 40:
            raise serializers.ValidationError('A idade deve estar entre 0 e 40 anos.')
        return valor

    def validate_cep(self, valor):
        cep = re.sub(r'\D', '', valor or '')
        if len(cep) != 8:
            raise serializers.ValidationError('O CEP deve ter 8 dígitos.')
        return cep

    def validate_data_adocao(self, valor):
        if valor and valor > date.today():
            raise serializers.ValidationError('A data de adoção não pode ser futura.')
        return valor


class TutorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tutor
        fields = ['id', 'nome', 'email', 'telefone', 'endereco', 'cep']

    def validate_cep(self, valor):
        if not valor:
            return valor
        cep = re.sub(r'\D', '', valor)
        if len(cep) != 8:
            raise serializers.ValidationError('O CEP deve ter 8 dígitos.')
        return cep


class VacinaSerializer(serializers.ModelSerializer):
    animal_nome = serializers.CharField(source='animal.nome', read_only=True)

    class Meta:
        model = HistoricoVacina
        fields = ['id', 'animal', 'animal_nome', 'nome_vacina', 'data_aplicacao', 'proxima_dose']

    def validate(self, dados):
        # Mesmas regras do model (HistoricoVacina.clean)
        aplicacao = dados.get('data_aplicacao', getattr(self.instance, 'data_aplicacao', None))
        proxima = dados.get('proxima_dose', getattr(self.instance, 'proxima_dose', None))
        if aplicacao and aplicacao > date.today():
            raise serializers.ValidationError({'data_aplicacao': 'A data de aplicação não pode ser futura.'})
        if aplicacao and proxima and proxima <= aplicacao:
            raise serializers.ValidationError({'proxima_dose': 'A próxima dose deve ser depois da aplicação.'})
        return dados
