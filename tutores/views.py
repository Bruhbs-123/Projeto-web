from contas.mensagens import MensagensMixin
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Count, Q
from django.http import JsonResponse
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .models import Abrigo, Tutor
from .services import ViaCEPError, buscar_endereco


# O campo "usuario" (conta de login) fica de fora: ele é ligado no cadastro da conta.
CAMPOS_TUTOR = ["nome", "email", "telefone", "cep", "endereco"]
CAMPOS_ABRIGO = ["nome", "responsavel", "email", "telefone", "cep", "endereco", "foto_url", "descricao"]


# ---------- Tutores ----------

class TutoresVisiveisMixin:
    """Dados de tutores (e-mail, telefone, endereço) são pessoais (LGPD).

    - Abrigo e administrador veem todos (precisam escolher o adotante).
    - O tutor vê e edita só o próprio cadastro.
    - Visitante não vê nada (vai para o login).
    """

    def get_queryset(self):
        usuario = self.request.user
        if usuario.is_superuser or hasattr(usuario, "abrigo"):
            return Tutor.objects.order_by("nome")
        return Tutor.objects.filter(usuario=usuario)


class TutorListView(LoginRequiredMixin, TutoresVisiveisMixin, ListView):
    model = Tutor


class TutoresEditaveisMixin:
    """Quem pode alterar (ou excluir) um cadastro de tutor:

    - administrador: todos;
    - o próprio tutor: o seu;
    - abrigo: só quem ainda não tem conta, ou seja, o adotante que o abrigo cadastrou
      na hora da adoção. Depois que a pessoa cria a conta, os dados passam a ser dela.
    """

    def get_queryset(self):
        usuario = self.request.user
        if usuario.is_superuser:
            return Tutor.objects.all()
        if hasattr(usuario, "abrigo"):
            return Tutor.objects.filter(usuario__isnull=True)
        return Tutor.objects.filter(usuario=usuario)


class TutorCreateView(PermissionRequiredMixin, MensagensMixin, CreateView):
    """O abrigo cadastra o adotante na hora da adoção (ele ainda não tem conta no site)."""

    permission_required = "tutores.add_tutor"
    model = Tutor
    fields = CAMPOS_TUTOR
    success_message = 'Adotante "%(nome)s" cadastrado com sucesso!'

    def proximo(self):
        """Para onde voltar depois de salvar (ex.: a tela de adoção), se for um endereço do próprio site."""
        proximo = self.request.GET.get("next", "")
        if url_has_allowed_host_and_scheme(proximo, allowed_hosts={self.request.get_host()}):
            return proximo
        return ""

    def get_success_url(self):
        proximo = self.proximo()
        if proximo:
            # Volta para a adoção já com o adotante novo escolhido.
            separador = "&" if "?" in proximo else "?"
            return f"{proximo}{separador}tutor={self.object.pk}"
        return reverse("tutor-list")

    def get_context_data(self, **kwargs):
        contexto = super().get_context_data(**kwargs)
        contexto["proximo"] = self.proximo()
        return contexto


class TutorUpdateView(PermissionRequiredMixin, TutoresEditaveisMixin, MensagensMixin, UpdateView):
    permission_required = "tutores.change_tutor"
    model = Tutor
    fields = CAMPOS_TUTOR
    success_url = reverse_lazy("tutor-list")
    success_message = 'Cadastro de "%(nome)s" atualizado com sucesso!'


class TutorDeleteView(PermissionRequiredMixin, TutoresEditaveisMixin, MensagensMixin, DeleteView):
    permission_required = "tutores.delete_tutor"
    model = Tutor
    success_url = reverse_lazy("tutor-list")
    success_message = 'Tutor excluído com sucesso.'


# ---------- Abrigos ----------

class AbrigoListView(ListView):
    model = Abrigo

    def get_queryset(self):
        # Conta os animais de cada abrigo direto no banco (uma consulta só).
        return Abrigo.objects.annotate(
            total_disponiveis=Count("animais", filter=Q(animais__status="disponivel")),
            total_adotados=Count("animais", filter=Q(animais__status="adotado")),
        ).order_by("nome")


class AbrigoCreateView(PermissionRequiredMixin, MensagensMixin, CreateView):
    permission_required = "tutores.add_abrigo"
    model = Abrigo
    fields = CAMPOS_ABRIGO
    success_url = reverse_lazy("abrigo-list")
    success_message = 'Abrigo "%(nome)s" cadastrado com sucesso!'

    def form_valid(self, form):
        # Conta de abrigo ainda sem cadastro: o abrigo criado passa a ser dela.
        if not hasattr(self.request.user, "abrigo"):
            form.instance.usuario = self.request.user
        return super().form_valid(form)


class SoMeuAbrigoMixin:
    """Cada abrigo só edita/exclui o próprio cadastro (o admin edita todos)."""

    def get_queryset(self):
        if self.request.user.is_superuser:
            return Abrigo.objects.all()
        return Abrigo.objects.filter(usuario=self.request.user)


class AbrigoUpdateView(PermissionRequiredMixin, SoMeuAbrigoMixin, MensagensMixin, UpdateView):
    permission_required = "tutores.change_abrigo"
    model = Abrigo
    fields = CAMPOS_ABRIGO
    success_url = reverse_lazy("abrigo-list")
    success_message = 'Abrigo "%(nome)s" atualizado com sucesso!'


class AbrigoDeleteView(PermissionRequiredMixin, SoMeuAbrigoMixin, MensagensMixin, DeleteView):
    permission_required = "tutores.delete_abrigo"
    model = Abrigo
    success_url = reverse_lazy("abrigo-list")
    success_message = 'Abrigo excluído com sucesso.'


# ---------- Endpoint do CEP (usado pelo JavaScript dos formulários) ----------

def consultar_cep(request, cep):
    try:
        return JsonResponse(buscar_endereco(cep))
    except ViaCEPError as e:
        return JsonResponse({"erro": str(e)}, status=400)
