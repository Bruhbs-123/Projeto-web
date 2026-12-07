from contas.mensagens import MensagensMixin
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Count, Q
from django.http import JsonResponse
from django.urls import reverse_lazy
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


class TutorCreateView(PermissionRequiredMixin, MensagensMixin, CreateView):
    permission_required = "tutores.add_tutor"
    model = Tutor
    fields = CAMPOS_TUTOR
    success_url = reverse_lazy("tutor-list")
    success_message = 'Tutor "%(nome)s" cadastrado com sucesso!'


class TutorUpdateView(PermissionRequiredMixin, TutoresVisiveisMixin, MensagensMixin, UpdateView):
    permission_required = "tutores.change_tutor"
    model = Tutor
    fields = CAMPOS_TUTOR
    success_url = reverse_lazy("tutor-list")
    success_message = 'Cadastro de "%(nome)s" atualizado com sucesso!'


class TutorDeleteView(PermissionRequiredMixin, TutoresVisiveisMixin, MensagensMixin, DeleteView):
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
