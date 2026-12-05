from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView

from .forms import TutorForm
from .models import Tutor
from .services import buscar_endereco, ViaCEPError


# Tutores têm dados pessoais (e-mail, telefone, endereço): todas as telas exigem login.
class TutorListView(LoginRequiredMixin, ListView):
    model = Tutor
    paginate_by = 20

    def get_queryset(self):
        queryset = Tutor.objects.all().order_by("nome")
        nome = self.request.GET.get("nome", "").strip()
        if nome:
            queryset = queryset.filter(nome__icontains=nome)
        return queryset


class TutorCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Tutor
    form_class = TutorForm
    success_url = reverse_lazy("tutor-list")
    success_message = "Tutor %(nome)s cadastrado com sucesso."


class TutorUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Tutor
    form_class = TutorForm
    success_url = reverse_lazy("tutor-list")
    success_message = "Tutor %(nome)s alterado com sucesso."


class TutorDeleteView(LoginRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Tutor
    success_url = reverse_lazy("tutor-list")
    success_message = "Tutor excluído com sucesso."


@login_required
def consultar_cep(request, cep):
    try:
        return JsonResponse(buscar_endereco(cep))
    except ViaCEPError as e:
        return JsonResponse({"erro": str(e)}, status=400)
