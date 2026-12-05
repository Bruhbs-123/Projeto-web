from django.contrib import admin
from django.urls import include, path
from django.utils.csp import CSP
from django.views.decorators.csp import csp_override
from django.views.generic import RedirectView
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from . import views

# O Swagger UI e o Redoc usam script e estilo inline: política mais branda só nessas duas rotas.
CSP_DOCUMENTACAO = {
    'default-src': [CSP.SELF],
    'script-src': [CSP.SELF, CSP.UNSAFE_INLINE],
    'style-src': [CSP.SELF, CSP.UNSAFE_INLINE],
    'img-src': [CSP.SELF, 'data:'],
    'worker-src': [CSP.SELF, 'blob:'],
    'connect-src': [CSP.SELF],
    'frame-ancestors': [CSP.NONE],
}

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='animal-list', permanent=False)),
    path('admin/', admin.site.urls),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('animais/', include('animais.urls')),
    path('tutores/', include('tutores.urls')),
    path('saude/', include('saude.urls')),

    # --- API REST ---
    path('api/', include('api.urls')),
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # --- Documentação da API ---
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', csp_override(CSP_DOCUMENTACAO)(
        SpectacularSwaggerView.as_view(url_name='schema')), name='swagger-ui'),
    path('api/redoc/', csp_override(CSP_DOCUMENTACAO)(
        SpectacularRedocView.as_view(url_name='schema')), name='redoc'),
]
