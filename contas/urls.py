from django.urls import include, path

from . import views

urlpatterns = [
    path('cadastro/', views.cadastro, name='cadastro'),
    # login/, logout/ e troca de senha prontos do Django
    path('', include('django.contrib.auth.urls')),
]
