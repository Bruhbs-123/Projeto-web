import csv
from datetime import date

from contas.mensagens import MensagensMixin
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import PermissionRequiredMixin
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from contas.acesso import abrigo_do_usuario, animais_do_abrigo, cuida_do_animal

from . import services
from .filtros import filtrar_animais
from .forms import AdocaoForm, AnimalForm
from tutores.models import Abrigo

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
        abrigo_id = self.request.GET.get("abrigo", "")
        contexto["abrigo_filtrado"] = Abrigo.objects.filter(pk=abrigo_id).first() if abrigo_id.isdigit() else None
        return contexto


class AnimalDetailView(DetailView):
    """Ficha do animal. A saúde só aparece para quem cuida dele."""

    model = Animal

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        usuario = self.request.user
        contexto["cuida_do_animal"] = cuida_do_animal(usuario, self.object)
        contexto["e_dono"] = animais_do_abrigo(usuario).filter(pk=self.object.pk).exists()
        return contexto


class AbrigoDonoMixin:
    """O abrigo só edita/exclui os próprios animais e não escolhe o abrigo no formulário."""

    def get_queryset(self):
        return animais_do_abrigo(self.request.user)

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        if not self.request.user.is_superuser:
            form.fields.pop("abrigo", None)  # o abrigo é sempre o da conta
        return form


class AnimalCreateView(PermissionRequiredMixin, AbrigoDonoMixin, MensagensMixin, CreateView):
    permission_required = "animais.add_animal"
    model = Animal
    form_class = AnimalForm
    success_url = reverse_lazy("animal-list")
    success_message = 'Animal "%(nome)s" cadastrado com sucesso!'

    def form_valid(self, form):
        if not self.request.user.is_superuser:
            form.instance.abrigo = abrigo_do_usuario(self.request.user)
        return super().form_valid(form)


class AnimalUpdateView(PermissionRequiredMixin, AbrigoDonoMixin, MensagensMixin, UpdateView):
    permission_required = "animais.change_animal"
    model = Animal
    form_class = AnimalForm
    success_url = reverse_lazy("animal-list")
    success_message = 'Animal "%(nome)s" atualizado com sucesso!'


class AnimalDeleteView(PermissionRequiredMixin, AbrigoDonoMixin, MensagensMixin, DeleteView):
    permission_required = "animais.delete_animal"
    model = Animal
    success_url = reverse_lazy("animal-list")
    success_message = 'Animal excluído com sucesso.'


class AdocaoListView(ListView):
    model = Adocao
    context_object_name = "adocoes"

    def get_queryset(self):
        return Adocao.objects.select_related("animal", "tutor").order_by("-data")


class AdocaoCreateView(PermissionRequiredMixin, MensagensMixin, CreateView):
    permission_required = "animais.add_adocao"
    model = Adocao
    form_class = AdocaoForm
    success_url = reverse_lazy("adocao-list")
    success_message = 'Adoção registrada com sucesso! O animal agora aparece como "Adotado".'

    def get_initial(self):
        # Vindo da ficha do animal (?animal=3), o animal já aparece escolhido.
        return {"animal": self.request.GET.get("animal")}

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # O abrigo só registra a adoção dos próprios animais.
        form.fields["animal"].queryset = form.fields["animal"].queryset.filter(
            pk__in=animais_do_abrigo(self.request.user))
        return form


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


# O relatório mostra o nome dos tutores (dado pessoal): só abrigo e administrador.
# Visitante vai para o login; quem está logado sem permissão (tutor) recebe 403.
@login_required
@permission_required("animais.view_adocao", raise_exception=True)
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

    if request.GET.get("formato") == "csv":
        return relatorio_adocoes_csv(adocoes, mes_texto)

    return render(request, "animais/relatorio_adocoes.html", {
        "adocoes": adocoes,
        "mes_texto": mes_texto,
        "ano": ano,
        "mes": mes,
    })


def relatorio_adocoes_csv(adocoes, mes_texto):
    """Exporta o relatório em CSV, para abrir no Excel ou no Google Planilhas."""
    resposta = HttpResponse(content_type="text/csv; charset=utf-8")
    resposta["Content-Disposition"] = f'attachment; filename="adocoes-{mes_texto}.csv"'
    resposta.write("\ufeff")  # marca de UTF-8: faz o Excel mostrar os acentos certos

    planilha = csv.writer(resposta, delimiter=";")  # ";" é o separador do Excel em português
    planilha.writerow(["Animal", "Espécie", "Raça", "Tutor", "Data da adoção"])
    for adocao in adocoes:
        planilha.writerow([
            adocao.animal.nome,
            adocao.animal.get_especie_display(),
            adocao.animal.raca or "-",
            adocao.tutor.nome,
            adocao.data.strftime("%d/%m/%Y"),
        ])
    return resposta
