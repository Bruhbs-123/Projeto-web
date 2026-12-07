from django.urls import path
from . import views

urlpatterns = [
    path("", views.AnimalListView.as_view(), name="animal-list"),
    path("novo/", views.AnimalCreateView.as_view(), name="animal-create"),
    path("<int:pk>/", views.AnimalDetailView.as_view(), name="animal-detail"),
    path("<int:pk>/editar/", views.AnimalUpdateView.as_view(), name="animal-update"),
    path("<int:pk>/excluir/", views.AnimalDeleteView.as_view(), name="animal-delete"),
    path("adocoes/", views.AdocaoListView.as_view(), name="adocao-list"),
    path("adocoes/nova/", views.AdocaoCreateView.as_view(), name="adocao-create"),
    # Pedidos de adoção (UC06): o tutor pede pelo site e o abrigo aprova ou recusa.
    path("<int:pk>/quero-adotar/", views.solicitar_adocao, name="solicitar-adocao"),
    path("pedidos/", views.SolicitacaoListView.as_view(), name="solicitacao-list"),
    path("pedidos/<int:pk>/<str:acao>/", views.responder_solicitacao, name="solicitacao-responder"),
    path("racas/<str:especie>/", views.racas, name="animal-racas"),
    path("foto/<str:especie>/<str:raca_id>/", views.foto, name="animal-foto"),
    path("relatorio/adocoes/", views.relatorio_adocoes, name="animal-relatorio-adocoes"),
]
