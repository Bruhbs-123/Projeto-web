from datetime import date

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Exists, OuterRef
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import HistoricoVacinaForm
from .models import HistoricoVacina


class VacinaListView(LoginRequiredMixin, ListView):
    model = HistoricoVacina
    context_object_name = 'vacinas'

    def get_queryset(self):
        return HistoricoVacina.objects.select_related('animal').order_by('-data_aplicacao')


class VacinaCreateView(LoginRequiredMixin, SuccessMessageMixin, CreateView):
    success_message = "Vacina registrada com sucesso."
    model = HistoricoVacina
    form_class = HistoricoVacinaForm
    success_url = reverse_lazy('saude:vacina_list')


class VacinaUpdateView(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
    success_message = "Vacina alterada com sucesso."
    model = HistoricoVacina
    form_class = HistoricoVacinaForm
    success_url = reverse_lazy('saude:vacina_list')


class VacinaDeleteView(LoginRequiredMixin, SuccessMessageMixin, DeleteView):
    success_message = "Vacina excluída com sucesso."
    model = HistoricoVacina
    success_url = reverse_lazy('saude:vacina_list')


@login_required
def vacinas_pendentes(request):
    hoje = date.today()

    aplicada_depois = HistoricoVacina.objects.filter(
        animal=OuterRef("animal"),
        nome_vacina=OuterRef("nome_vacina"),
        data_aplicacao__gt=OuterRef("data_aplicacao"),
    )

    pendentes = (
        HistoricoVacina.objects
        .filter(proxima_dose__isnull=False)
        .annotate(ja_aplicada=Exists(aplicada_depois))
        .filter(ja_aplicada=False)
        .select_related("animal")
        .order_by("proxima_dose")
    )

    return render(request, "saude/vacinas_pendentes.html", {
        "pendentes": pendentes,
        "hoje": hoje,
    })
