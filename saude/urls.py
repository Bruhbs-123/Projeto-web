from django.urls import path

from . import views

app_name = 'saude'

urlpatterns = [
    path('vacinas/', views.VacinaListView.as_view(), name='vacina_list'),
    path('vacinas/nova/', views.VacinaCreateView.as_view(), name='vacina_create'),
    path('vacinas/<int:pk>/editar/', views.VacinaUpdateView.as_view(), name='vacina_update'),
    path('vacinas/<int:pk>/excluir/', views.VacinaDeleteView.as_view(), name='vacina_delete'),
    path('vacinas/pendentes/', views.vacinas_pendentes, name='vacinas_pendentes'),
    path('consultas/', views.ConsultaListView.as_view(), name='consulta_list'),
    path('consultas/nova/', views.ConsultaCreateView.as_view(), name='consulta_create'),
    path('consultas/<int:pk>/editar/', views.ConsultaUpdateView.as_view(), name='consulta_update'),
    path('consultas/<int:pk>/excluir/', views.ConsultaDeleteView.as_view(), name='consulta_delete'),
]
