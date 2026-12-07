from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiExample, OpenApiParameter, OpenApiResponse, extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticatedOrReadOnly
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.pagination import PageNumberPagination

from .filtros import filtrar_animais
from .models import Animal
from .serializers import AnimalSerializer


class Paginacao(PageNumberPagination):
    page_size = 10


# Parâmetros de busca aceitos na lista (os mesmos da tela de busca, em animais/filtros.py).
# Ficam declarados aqui para aparecerem na documentação Swagger.
FILTROS = [
    OpenApiParameter("especie", OpenApiTypes.STR, enum=["cachorro", "gato", "outro"],
                     description="Espécie do animal."),
    OpenApiParameter("porte", OpenApiTypes.STR, enum=["P", "M", "G"],
                     description="Porte: P (pequeno), M (médio) ou G (grande). Aceita minúscula."),
    OpenApiParameter("idade_max", OpenApiTypes.INT,
                     description="Idade máxima, em anos."),
    OpenApiParameter("cep", OpenApiTypes.STR,
                     description="CEP de referência. Traz animais da mesma região "
                                 "(mesmos 5 primeiros dígitos). Aceita com ou sem hífen.",
                     examples=[OpenApiExample("CEP de Brasília", value="70000-000")]),
    OpenApiParameter("abrigo", OpenApiTypes.INT,
                     description="Id do abrigo: traz só os animais desse abrigo."),
]


@extend_schema_view(
    list=extend_schema(
        summary="Listar animais disponíveis (público)",
        description="Lista os animais disponíveis para adoção, 10 por página. "
                    "Os filtros podem ser combinados; filtro com valor inválido é ignorado.",
        parameters=FILTROS,
    ),
    create=extend_schema(summary="Cadastrar um animal (exige token)"),
    update=extend_schema(summary="Alterar um animal (exige token)"),
    partial_update=extend_schema(summary="Alterar parte de um animal (exige token)"),
    destroy=extend_schema(summary="Excluir um animal (exige token)"),
    retrieve=extend_schema(
        summary="Detalhar um animal",
        description="Detalhes de um animal disponível para adoção.",
        responses={
            200: AnimalSerializer,
            404: OpenApiResponse(description="Animal não existe ou não está disponível para adoção."),
        },
    ),
)
class AnimalViewSet(viewsets.ModelViewSet):
    """API pública: lista e detalha os animais disponíveis para adoção.

    Filtros opcionais na URL: ?especie=gato&porte=P&idade_max=3&cep=70000000&abrigo=1
    """

    serializer_class = AnimalSerializer
    pagination_class = Paginacao
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        if self.request.user.is_authenticated:
            animais = Animal.objects.all().order_by("id")
        else:
            animais = Animal.objects.filter(status="disponivel").order_by("id")
        if self.action == "list":
            return filtrar_animais(animais, self.request.query_params)
        return animais
