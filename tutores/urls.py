from django.urls import path
from . import views

urlpatterns = [
    path("", views.TutorListView.as_view(), name="tutor-list"),
    path("novo/", views.TutorCreateView.as_view(), name="tutor-create"),
    path("<int:pk>/editar/", views.TutorUpdateView.as_view(), name="tutor-update"),
    path("<int:pk>/excluir/", views.TutorDeleteView.as_view(), name="tutor-delete"),
    path("abrigos/", views.AbrigoListView.as_view(), name="abrigo-list"),
    path("abrigos/novo/", views.AbrigoCreateView.as_view(), name="abrigo-create"),
    path("abrigos/<int:pk>/editar/", views.AbrigoUpdateView.as_view(), name="abrigo-update"),
    path("abrigos/<int:pk>/excluir/", views.AbrigoDeleteView.as_view(), name="abrigo-delete"),
    path("cep/<str:cep>/", views.consultar_cep, name="consultar-cep"),
]
