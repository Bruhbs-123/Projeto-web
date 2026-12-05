from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.http import JsonResponse
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView

from . import services
from .busca import filtrar_animais
from .forms import AnimalForm
from .models import Animal


class AnimalListView(ListView):
    """Lista e busca de animais (pública). Sem login, só os disponíveis."""
    model = Animal
    paginate_by = 20

    def get_queryset(self):
        queryset = Animal.objects.all().order_by("nome")
        if not self.request.user.is_authenticated:
            queryset = queryset.filter(disponivel_adocao=True)
        queryset, self.erros_busca = filtrar_animais(queryset, self.request.GET)
        for mensagem in self.erros_busca.values():
            messages.warning(self.request, mensagem)
        return queryset

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        filtros = self.request.GET.copy()
        filtros.pop("page", None)
        contexto.update({
            "especies": Animal.ESPECIE_CHOICES,
            "portes": Animal.PORTE_CHOICES,
            "busca": self.request.GET,
            "filtros_url": filtros.urlencode(),
        })
        return contexto


class AnimalCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    model = Animal
    form_class = AnimalForm
    success_url = reverse_lazy("animal-list")
    success_message = "Animal %(nome)s cadastrado com sucesso."


class AnimalUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    model = Animal
    form_class = AnimalForm
    success_url = reverse_lazy("animal-list")
    success_message = "Animal %(nome)s alterado com sucesso."


class AnimalDeleteView(LoginRequiredMixin, SuccessMessageMixin, DeleteView):
    model = Animal
    success_url = reverse_lazy("animal-list")
    success_message = "Animal excluído com sucesso."


@login_required
def racas(request, especie):
    try:
        lista = services.listar_racas(especie)
    except services.ErroAPI as e:
        return JsonResponse({"erro": str(e)}, status=400)
    return JsonResponse({"racas": lista})


@login_required
def foto(request, especie, raca_id):
    try:
        url = services.buscar_foto(especie, raca_id)
    except services.ErroAPI as e:
        return JsonResponse({"erro": str(e)}, status=400)
    if url is None:
        return JsonResponse({"foto_url": None, "aviso": "Essa raça não tem foto disponível."})
    return JsonResponse({"foto_url": url})


@login_required
def relatorio_adocoes(request):
    hoje = date.today()
    mes_texto = request.GET.get("mes", hoje.strftime("%Y-%m"))

    try:
        ano, mes = map(int, mes_texto.split("-"))
        date(ano, mes, 1)
    except ValueError:
        ano, mes = hoje.year, hoje.month
        mes_texto = hoje.strftime("%Y-%m")

    adotados = (
        Animal.objects
        .filter(data_adocao__year=ano, data_adocao__month=mes)
        .select_related("tutor")
        .order_by("data_adocao")
    )

    return render(request, "animais/relatorio_adocoes.html", {
        "adotados": adotados,
        "mes_texto": mes_texto,
        "ano": ano,
        "mes": mes,
    })