from datetime import date

from django.contrib.auth.mixins import PermissionRequiredMixin
from django.db.models import Exists, OuterRef
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .forms import ConsultaForm, HistoricoVacinaForm
from .models import Consulta, HistoricoVacina


# ---------- Vacinas ----------

class VacinaListView(ListView):
    model = HistoricoVacina
    context_object_name = 'vacinas'

    def get_queryset(self):
        return HistoricoVacina.objects.select_related('animal').order_by('-data_aplicacao')


class VacinaCreateView(PermissionRequiredMixin, CreateView):
    permission_required = 'saude.add_historicovacina'
    model = HistoricoVacina
    form_class = HistoricoVacinaForm
    success_url = reverse_lazy('saude:vacina_list')


class VacinaUpdateView(PermissionRequiredMixin, UpdateView):
    permission_required = 'saude.change_historicovacina'
    model = HistoricoVacina
    form_class = HistoricoVacinaForm
    success_url = reverse_lazy('saude:vacina_list')


class VacinaDeleteView(PermissionRequiredMixin, DeleteView):
    permission_required = 'saude.delete_historicovacina'
    model = HistoricoVacina
    success_url = reverse_lazy('saude:vacina_list')


# ---------- Consultas ----------

class ConsultaListView(ListView):
    model = Consulta
    context_object_name = 'consultas'

    def get_queryset(self):
        return Consulta.objects.select_related('animal').order_by('-data_consulta')


class ConsultaCreateView(PermissionRequiredMixin, CreateView):
    permission_required = 'saude.add_consulta'
    model = Consulta
    form_class = ConsultaForm
    success_url = reverse_lazy('saude:consulta_list')


class ConsultaUpdateView(PermissionRequiredMixin, UpdateView):
    permission_required = 'saude.change_consulta'
    model = Consulta
    form_class = ConsultaForm
    success_url = reverse_lazy('saude:consulta_list')


class ConsultaDeleteView(PermissionRequiredMixin, DeleteView):
    permission_required = 'saude.delete_consulta'
    model = Consulta
    success_url = reverse_lazy('saude:consulta_list')


# ---------- Relatório ----------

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
