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
    path("", AnimalListView.as_view(template_name="home.html"), name="home"),
    path("contas/", include("contas.urls")),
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

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
