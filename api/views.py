from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework_simplejwt.authentication import JWTAuthentication

from animais.busca import filtrar_animais
from animais.models import Animal
from saude.models import HistoricoVacina
from tutores.models import Tutor

from .serializers import AnimalSerializer, TutorSerializer, VacinaSerializer

FILTROS_ANIMAIS = [
    OpenApiParameter('especie', OpenApiTypes.STR, description='cachorro, gato ou outro'),
    OpenApiParameter('porte', OpenApiTypes.STR, description='P (pequeno), M (médio) ou G (grande)'),
    OpenApiParameter('idade', OpenApiTypes.INT, description='Idade em anos'),
    OpenApiParameter('cep', OpenApiTypes.STR, description='CEP com 8 dígitos (com ou sem traço)'),
]


@extend_schema_view(
    list=extend_schema(
        summary='Lista os animais disponíveis para adoção',
        description='Público. Com token, lista também os animais já adotados. Filtros combináveis; 20 por página.',
        parameters=FILTROS_ANIMAIS,
    ),
    retrieve=extend_schema(summary='Detalhes de um animal'),
    create=extend_schema(summary='Cadastra um animal (exige token)'),
    update=extend_schema(summary='Altera um animal (exige token)'),
    partial_update=extend_schema(summary='Altera parte de um animal (exige token)'),
    destroy=extend_schema(summary='Exclui um animal (exige token)'),
)
class AnimalViewSet(viewsets.ModelViewSet):
    serializer_class = AnimalSerializer

    # Consulta pública; cadastrar, alterar e excluir exige token JWT válido
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnly]

    # Sobrescrevendo o método para aplicar os filtros da busca
    def get_queryset(self):
        queryset = Animal.objects.all().order_by('nome')
        if not self.request.user.is_authenticated:
            queryset = queryset.filter(disponivel_adocao=True)

        if self.action == 'list':
            queryset, erros = filtrar_animais(queryset, self.request.query_params)
            if erros:
                raise ValidationError(erros)
        return queryset

    @extend_schema(
        summary='Retorna as vacinas do animal (exige token)',
        description='Permite consultar, pelo ID do animal, o histórico de vacinas vinculado a ele.',
        responses={200: VacinaSerializer(many=True)},
    )
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def vacinas(self, request, pk=None):
        animal = self.get_object()
        vacinas = animal.vacinas.all().order_by('-data_aplicacao')
        return Response({
            'animal': animal.nome,
            'vacinas': VacinaSerializer(vacinas, many=True).data,
        })


@extend_schema_view(
    list=extend_schema(summary='Lista os tutores (exige token)'),
    retrieve=extend_schema(summary='Detalhes de um tutor (exige token)'),
    create=extend_schema(summary='Cadastra um tutor (exige token)'),
    update=extend_schema(summary='Altera um tutor (exige token)'),
    partial_update=extend_schema(summary='Altera parte de um tutor (exige token)'),
    destroy=extend_schema(summary='Exclui um tutor (exige token)'),
)
class TutorViewSet(viewsets.ModelViewSet):
    queryset = Tutor.objects.all().order_by('nome')
    serializer_class = TutorSerializer

    # Tutores têm dados pessoais: tudo exige token JWT
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        nome = self.request.query_params.get('nome')
        if nome:
            return self.queryset.filter(nome__icontains=nome)
        return self.queryset


@extend_schema_view(
    list=extend_schema(
        summary='Lista as vacinas aplicadas (exige token)',
        parameters=[OpenApiParameter('animal', OpenApiTypes.INT, description='ID do animal')],
    ),
    retrieve=extend_schema(summary='Detalhes de uma vacina (exige token)'),
    create=extend_schema(summary='Registra uma vacina (exige token)'),
    update=extend_schema(summary='Altera uma vacina (exige token)'),
    partial_update=extend_schema(summary='Altera parte de uma vacina (exige token)'),
    destroy=extend_schema(summary='Exclui uma vacina (exige token)'),
)
class VacinaViewSet(viewsets.ModelViewSet):
    queryset = HistoricoVacina.objects.select_related('animal').order_by('-data_aplicacao')
    serializer_class = VacinaSerializer

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        animal = self.request.query_params.get('animal')
        if animal:
            if not animal.isdigit():
                raise ValidationError({'animal': 'Informe o ID numérico do animal.'})
            return self.queryset.filter(animal_id=int(animal))
        return self.queryset
