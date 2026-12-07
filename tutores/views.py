from django.contrib.auth.mixins import PermissionRequiredMixin
from django.http import JsonResponse
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .models import Abrigo, Tutor
from .services import ViaCEPError, buscar_endereco


# ---------- Tutores ----------

class TutorListView(ListView):
    model = Tutor


class TutorCreateView(PermissionRequiredMixin, CreateView):
    permission_required = "tutores.add_tutor"
    model = Tutor
    fields = "__all__"
    success_url = reverse_lazy("tutor-list")


class TutorUpdateView(PermissionRequiredMixin, UpdateView):
    permission_required = "tutores.change_tutor"
    model = Tutor
    fields = "__all__"
    success_url = reverse_lazy("tutor-list")


class TutorDeleteView(PermissionRequiredMixin, DeleteView):
    permission_required = "tutores.delete_tutor"
    model = Tutor
    success_url = reverse_lazy("tutor-list")


# ---------- Abrigos ----------

class AbrigoListView(ListView):
    model = Abrigo


class AbrigoCreateView(PermissionRequiredMixin, CreateView):
    permission_required = "tutores.add_abrigo"
    model = Abrigo
    fields = "__all__"
    success_url = reverse_lazy("abrigo-list")


class AbrigoUpdateView(PermissionRequiredMixin, UpdateView):
    permission_required = "tutores.change_abrigo"
    model = Abrigo
    fields = "__all__"
    success_url = reverse_lazy("abrigo-list")


class AbrigoDeleteView(PermissionRequiredMixin, DeleteView):
    permission_required = "tutores.delete_abrigo"
    model = Abrigo
    success_url = reverse_lazy("abrigo-list")


# ---------- Endpoint do CEP (usado pelo JavaScript dos formulários) ----------

def consultar_cep(request, cep):
    try:
        return JsonResponse(buscar_endereco(cep))
    except ViaCEPError as e:
        return JsonResponse({"erro": str(e)}, status=400)
