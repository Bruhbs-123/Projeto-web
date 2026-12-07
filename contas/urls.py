from django.urls import include, path

from . import views

urlpatterns = [
    path('cadastro/', views.cadastro, name='cadastro'),
    path('demo/<str:perfil>/', views.entrar_demo, name='entrar-demo'),
    path('', include('django.contrib.auth.urls')),
]
