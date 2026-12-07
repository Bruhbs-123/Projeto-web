from datetime import date

from django.contrib.auth.decorators import login_required
from contas.mensagens import MensagensMixin
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Exists, OuterRef
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from contas.acesso import animais_sob_cuidado

from .forms import ConsultaForm, HistoricoVacinaForm
from .models import Consulta, HistoricoVacina


class SoMeusAnimaisMixin:
    """Cada um só vê e edita a saúde dos animais sob seus cuidados.

    - Listas, edição e exclusão: registros de outros animais nem aparecem (404).
    - Formulário: o menu "Animal" só oferece os animais sob seus cuidados.
    """

    def get_queryset(self):
        return (super().get_queryset()
                .filter(animal__in=animais_sob_cuidado(self.request.user))
                .select_related('animal'))

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        form.fields['animal'].queryset = animais_sob_cuidado(self.request.user).order_by('nome')
        return form

    def get_initial(self):
        # Vindo da ficha do animal (?animal=3), o animal já aparece escolhido.
        return {**super().get_initial(), 'animal': self.request.GET.get('animal')}


# ---------- Vacinas ----------

class VacinaListView(LoginRequiredMixin, SoMeusAnimaisMixin, ListView):
    model = HistoricoVacina
    context_object_name = 'vacinas'
    ordering = '-data_aplicacao'


class VacinaCreateView(PermissionRequiredMixin, SoMeusAnimaisMixin, MensagensMixin, CreateView):
    permission_required = 'saude.add_historicovacina'
    model = HistoricoVacina
    form_class = HistoricoVacinaForm
    success_url = reverse_lazy('saude:vacina_list')
    success_message = 'Vacina "%(nome_vacina)s" registrada com sucesso!'


class VacinaUpdateView(PermissionRequiredMixin, SoMeusAnimaisMixin, MensagensMixin, UpdateView):
    permission_required = 'saude.change_historicovacina'
    model = HistoricoVacina
    form_class = HistoricoVacinaForm
    success_url = reverse_lazy('saude:vacina_list')
    success_message = 'Vacina "%(nome_vacina)s" atualizada com sucesso!'


class VacinaDeleteView(PermissionRequiredMixin, SoMeusAnimaisMixin, MensagensMixin, DeleteView):
    permission_required = 'saude.delete_historicovacina'
    model = HistoricoVacina
    success_url = reverse_lazy('saude:vacina_list')
    success_message = 'Vacina excluída com sucesso.'


# ---------- Consultas ----------

class ConsultaListView(LoginRequiredMixin, SoMeusAnimaisMixin, ListView):
    model = Consulta
    context_object_name = 'consultas'
    ordering = '-data_consulta'


class ConsultaCreateView(PermissionRequiredMixin, SoMeusAnimaisMixin, MensagensMixin, CreateView):
    permission_required = 'saude.add_consulta'
    model = Consulta
    form_class = ConsultaForm
    success_url = reverse_lazy('saude:consulta_list')
    success_message = 'Consulta registrada com sucesso!'


class ConsultaUpdateView(PermissionRequiredMixin, SoMeusAnimaisMixin, MensagensMixin, UpdateView):
    permission_required = 'saude.change_consulta'
    model = Consulta
    form_class = ConsultaForm
    success_url = reverse_lazy('saude:consulta_list')
    success_message = 'Consulta atualizada com sucesso!'


class ConsultaDeleteView(PermissionRequiredMixin, SoMeusAnimaisMixin, MensagensMixin, DeleteView):
    permission_required = 'saude.delete_consulta'
    model = Consulta
    success_url = reverse_lazy('saude:consulta_list')
    success_message = 'Consulta excluída com sucesso.'


# ---------- Relatório ----------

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
        .filter(animal__in=animais_sob_cuidado(request.user))  # só os meus animais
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
