from rest_framework import viewsets
from rest_framework.pagination import PageNumberPagination

from .filtros import filtrar_animais
from .models import Animal
from .serializers import AnimalSerializer


class Paginacao(PageNumberPagination):
    page_size = 10


class AnimalViewSet(viewsets.ReadOnlyModelViewSet):
    """API pública: lista e detalha os animais disponíveis para adoção.

    Filtros opcionais na URL: ?especie=gato&porte=P&idade_max=3&cep=70000000
    """

    serializer_class = AnimalSerializer
    pagination_class = Paginacao

    def get_queryset(self):
        animais = Animal.objects.filter(status="disponivel").order_by("id")
        return filtrar_animais(animais, self.request.query_params)
