import csv
from datetime import date

from contas.mensagens import MensagensMixin
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView

from contas.acesso import abrigo_do_usuario, animais_do_abrigo, cuida_do_animal, tutor_do_usuario

from . import services
from .filtros import filtrar_animais
from .forms import AdocaoForm, AnimalForm, SolicitacaoForm
from tutores.models import Abrigo

from .models import Adocao, Animal, SolicitacaoAdocao


class AnimalListView(ListView):
    """Tela de busca: qualquer pessoa pode ver e filtrar.

    É também a página inicial ("/"), com o template home.html (ver adote_app/urls.py).
    """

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
        # Números do topo da página inicial.
        contexto["total_disponiveis"] = Animal.objects.filter(status="disponivel").count()
        contexto["total_adotados"] = Animal.objects.filter(status="adotado").count()
        return contexto


class AnimalDetailView(DetailView):
    """Ficha do animal. A saúde só aparece para quem cuida dele."""

    model = Animal

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        usuario = self.request.user
        animal = self.object
        contexto["cuida_do_animal"] = cuida_do_animal(usuario, animal)
        contexto["e_dono"] = animais_do_abrigo(usuario).filter(pk=animal.pk).exists()

        # Pedido de adoção (UC06): o botão "Quero adotar" aparece para visitantes e tutores,
        # nunca para abrigos (eles registram a adoção, não pedem).
        tutor = tutor_do_usuario(usuario)
        contexto["meu_pedido"] = (animal.solicitacoes.filter(tutor=tutor).first() if tutor else None)
        contexto["pode_pedir"] = (animal.status == "disponivel" and abrigo_do_usuario(usuario) is None
                                  and not usuario.is_superuser)
        if animal.status == "em_processo":
            # Fluxo alternativo 3a: animal já em processo -> sugere animais parecidos.
            contexto["parecidos"] = (Animal.objects.filter(status="disponivel", especie=animal.especie)
                                     .exclude(pk=animal.pk).order_by("-id")[:3])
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
        # Vindo do cadastro de um adotante novo (?tutor=7), o adotante já aparece escolhido.
        return {"animal": self.request.GET.get("animal"), "tutor": self.request.GET.get("tutor")}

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


# ---------- Pedidos de adoção (caso de uso UC06 - Solicitar Adoção) ----------

def avisar_abrigo(pedido):
    """Passo 5 do UC06: o abrigo é avisado por e-mail (em desenvolvimento, o e-mail aparece no terminal)."""
    abrigo = pedido.animal.abrigo
    if abrigo is None or not abrigo.email:
        return
    tutor = pedido.tutor
    send_mail(
        subject=f"Novo pedido de adoção: {pedido.animal.nome}",
        message=(f"{tutor.nome} quer adotar {pedido.animal.nome}.\n\n"
                 f"Contato: {tutor.email} / {tutor.telefone}\n"
                 f"Mensagem: {pedido.mensagem or '-'}\n\n"
                 "Responda pelo site, em \"Pedidos de adoção\"."),
        from_email=None,  # usa o DEFAULT_FROM_EMAIL do settings
        recipient_list=[abrigo.email],
        fail_silently=True,  # se o e-mail falhar, o pedido continua registrado
    )


@login_required  # visitante vai para o login (que tem os botões de demonstração) e volta para cá
def solicitar_adocao(request, pk):
    animal = get_object_or_404(Animal, pk=pk)
    voltar = redirect("animal-detail", pk=animal.pk)

    tutor = tutor_do_usuario(request.user)
    if tutor is None:
        messages.error(request, "Só quem tem conta de adotante (tutor) pode pedir para adotar.")
        return voltar
    if animal.status != "disponivel":
        messages.warning(request, f"{animal.nome} já tem um pedido de adoção em andamento ou não está "
                                  "disponível. Veja animais parecidos logo abaixo.")
        return voltar

    form = SolicitacaoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                # Passos 3 e 4: confere se ainda está disponível e já marca "Em processo", num comando só.
                # Se outra pessoa pediu no mesmo instante, nenhuma linha é alterada e o pedido não é criado.
                if not Animal.objects.filter(pk=animal.pk, status="disponivel").update(status="em_processo"):
                    raise IntegrityError("animal não está mais disponível")
                pedido = form.save(commit=False)
                pedido.animal = animal
                pedido.tutor = tutor
                pedido.save()
        except IntegrityError:
            # Fluxo de exceção E1: nada é gravado e o animal continua como estava.
            messages.error(request, f"Outra pessoa acabou de pedir para adotar {animal.nome}. Veja animais parecidos.")
            return voltar
        avisar_abrigo(pedido)
        quem = animal.abrigo or "O abrigo"
        messages.success(request, f"Pedido enviado! {quem} vai entrar em contato pelo seu e-mail ou telefone.")
        return redirect("solicitacao-list")

    return render(request, "animais/solicitacao_form.html", {"form": form, "animal": animal, "tutor": tutor})


class SolicitacaoListView(LoginRequiredMixin, ListView):
    """Abrigo: pedidos recebidos para os seus animais. Tutor: os pedidos que ele fez."""

    template_name = "animais/solicitacao_list.html"
    context_object_name = "pedidos"

    def get_queryset(self):
        usuario = self.request.user
        pedidos = SolicitacaoAdocao.objects.select_related("animal", "animal__abrigo", "tutor")
        if usuario.is_superuser or abrigo_do_usuario(usuario):
            return pedidos.filter(animal__in=animais_do_abrigo(usuario))
        tutor = tutor_do_usuario(usuario)
        return pedidos.filter(tutor=tutor) if tutor else pedidos.none()

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        usuario = self.request.user
        contexto["e_abrigo"] = usuario.is_superuser or abrigo_do_usuario(usuario) is not None
        return contexto


@login_required
@require_POST
def responder_solicitacao(request, pk, acao):
    """Aprovar ou recusar (abrigo dono do animal) e cancelar (o tutor que pediu). Só pedidos pendentes."""
    usuario = request.user
    if acao in ("aprovar", "recusar"):
        pedido = get_object_or_404(SolicitacaoAdocao, pk=pk, status="pendente",
                                   animal__in=animais_do_abrigo(usuario))
    elif acao == "cancelar":
        pedido = get_object_or_404(SolicitacaoAdocao, pk=pk, status="pendente",
                                   tutor=tutor_do_usuario(usuario))
    else:
        return redirect("solicitacao-list")
    animal = pedido.animal

    if acao == "aprovar":
        pedido.status = "aprovada"
        pedido.save()
        # O animal continua "Em processo" até a adoção ser registrada (com data e observações).
        messages.success(request, f"Pedido aprovado! Agora registre a adoção de {animal.nome}.")
        return redirect(f"{reverse('adocao-create')}?animal={animal.pk}&tutor={pedido.tutor.pk}")

    pedido.status = "recusada" if acao == "recusar" else "cancelada"
    pedido.save()
    if animal.status == "em_processo":
        animal.status = "disponivel"  # volta para a busca
        animal.save()
    texto = "recusado" if acao == "recusar" else "cancelado"
    messages.success(request, f"Pedido {texto}. {animal.nome} voltou a ficar disponível para adoção.")
    return redirect("solicitacao-list")
