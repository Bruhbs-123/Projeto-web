from datetime import date

from django.contrib.auth.mixins import PermissionRequiredMixin
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from . import services
from .filtros import filtrar_animais
from .forms import AdocaoForm, AnimalForm
from .models import Adocao, Animal


class AnimalListView(ListView):
    """Tela de busca: qualquer pessoa pode ver e filtrar."""

    model = Animal
    paginate_by = 12

    def get_queryset(self):
        animais = Animal.objects.select_related("abrigo").order_by("-id")
        status = self.request.GET.get("status", "disponivel")
        if status != "todos":
            animais = animais.filter(status=status)
        return filtrar_animais(animais, self.request.GET)

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["filtros"] = self.request.GET
        contexto["status_atual"] = self.request.GET.get("status", "disponivel")
        contexto["especies"] = Animal.ESPECIE_CHOICES
        contexto["portes"] = Animal.PORTE_CHOICES
        contexto["status_opcoes"] = Animal.STATUS_CHOICES
        return contexto


class AnimalDetailView(DetailView):
    """Ficha do animal, com histórico de vacinas e consultas."""

    model = Animal


class AnimalCreateView(PermissionRequiredMixin, CreateView):
    permission_required = "animais.add_animal"
    model = Animal
    form_class = AnimalForm
    success_url = reverse_lazy("animal-list")


class AnimalUpdateView(PermissionRequiredMixin, UpdateView):
    permission_required = "animais.change_animal"
    model = Animal
    form_class = AnimalForm
    success_url = reverse_lazy("animal-list")


class AnimalDeleteView(PermissionRequiredMixin, DeleteView):
    permission_required = "animais.delete_animal"
    model = Animal
    success_url = reverse_lazy("animal-list")


class AdocaoListView(ListView):
    model = Adocao
    context_object_name = "adocoes"

    def get_queryset(self):
        return Adocao.objects.select_related("animal", "tutor").order_by("-data")


class AdocaoCreateView(PermissionRequiredMixin, CreateView):
    permission_required = "animais.add_adocao"
    model = Adocao
    form_class = AdocaoForm
    success_url = reverse_lazy("adocao-list")

    def get_initial(self):
        # Vindo da ficha do animal (?animal=3), o animal já aparece escolhido.
        return {"animal": self.request.GET.get("animal")}


def racas(request, especie):
    try:
        lista = services.listar_racas(especie)
    except services.ErroAPI as e:
        return JsonResponse({"erro": str(e)}, status=400)
    return JsonResponse({"racas": lista})


def foto(request, especie, raca_id):
    try:
        url = services.buscar_foto(especie, raca_id)
    except services.ErroAPI as e:
        return JsonResponse({"erro": str(e)}, status=400)
    if url is None:
        return JsonResponse({"foto_url": None, "aviso": "Essa raça não tem foto disponível."})
    return JsonResponse({"foto_url": url})


def relatorio_adocoes(request):
    hoje = date.today()
    mes_texto = request.GET.get("mes", hoje.strftime("%Y-%m"))

    try:
        ano, mes = map(int, mes_texto.split("-"))
        date(ano, mes, 1)
    except ValueError:
        ano, mes = hoje.year, hoje.month
        mes_texto = hoje.strftime("%Y-%m")

    adocoes = (
        Adocao.objects
        .filter(data__year=ano, data__month=mes)
        .select_related("animal", "tutor")
        .order_by("data")
    )

    return render(request, "animais/relatorio_adocoes.html", {
        "adocoes": adocoes,
        "mes_texto": mes_texto,
        "ano": ano,
        "mes": mes,
    })
