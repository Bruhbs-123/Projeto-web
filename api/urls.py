from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AnimalViewSet, TutorViewSet, VacinaViewSet

router = DefaultRouter()
router.register(r'animais', AnimalViewSet, basename='api-animal')
router.register(r'tutores', TutorViewSet, basename='api-tutor')
router.register(r'vacinas', VacinaViewSet, basename='api-vacina')

urlpatterns = [
    path('', include(router.urls)),
]
