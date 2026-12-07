"""
URL configuration for adote_app project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path, include
from django.contrib import admin
from django.views.generic import RedirectView
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from animais.api import AnimalViewSet
from animais.views import AnimalListView

router = DefaultRouter()
router.register("animais", AnimalViewSet, basename="api-animais")

urlpatterns = [
    # Página inicial = busca de pets (mesma view de /animais/, com o template da página inicial).
    path("", AnimalListView.as_view(template_name="home.html"), name="home"),
    path("contas/", include("contas.urls")),
    # API REST, versão 1. A documentação é gerada a partir do próprio código.
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="api-schema"), name="api-docs"),
    path("api/v1/redoc/", SpectacularRedocView.as_view(url_name="api-schema"), name="api-redoc"),
    path("api/v1/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/v1/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/v1/", include(router.urls)),
    path("api/", RedirectView.as_view(pattern_name="api-docs", permanent=False)),
    path('admin/', admin.site.urls),
    path("animais/", include("animais.urls")),
    path("tutores/", include("tutores.urls")),
    path('saude/', include('saude.urls')),
]

# Em desenvolvimento (DEBUG), o próprio Django entrega as fotos enviadas.
# Em produção, quem entrega a pasta media/ é o servidor (ex.: PythonAnywhere, aba Web > Static files).
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
