from contas.mensagens import MensagensMixin
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.db.models import Count, Q
from django.http import JsonResponse
from django.urls import reverse, reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from .models import Abrigo, Tutor
from .services import ViaCEPError, buscar_endereco


CAMPOS_TUTOR = ["nome", "email", "telefone", "cep", "endereco"]
CAMPOS_ABRIGO = ["nome", "responsavel", "email", "telefone", "cep", "endereco", "foto_url", "descricao"]


class TutoresVisiveisMixin:

    def get_queryset(self):
        usuario = self.request.user
        if usuario.is_superuser or hasattr(usuario, "abrigo"):
            return Tutor.objects.order_by("nome")
        return Tutor.objects.filter(usuario=usuario)


class TutorListView(LoginRequiredMixin, TutoresVisiveisMixin, ListView):
    model = Tutor


class TutoresEditaveisMixin:

    def get_queryset(self):
        usuario = self.request.user
        if usuario.is_superuser:
            return Tutor.objects.all()
        if hasattr(usuario, "abrigo"):
            return Tutor.objects.filter(usuario__isnull=True)
        return Tutor.objects.filter(usuario=usuario)


class TutorCreateView(PermissionRequiredMixin, MensagensMixin, CreateView):

    permission_required = "tutores.add_tutor"
    model = Tutor
    fields = CAMPOS_TUTOR
    success_message = 'Adotante "%(nome)s" cadastrado com sucesso!'

    def proximo(self):
        proximo = self.request.GET.get("next", "")
        if url_has_allowed_host_and_scheme(proximo, allowed_hosts={self.request.get_host()}):
            return proximo
        return ""

    def get_success_url(self):
        proximo = self.proximo()
        if proximo:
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


class AbrigoListView(ListView):
    model = Abrigo

    def get_queryset(self):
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
        if not hasattr(self.request.user, "abrigo"):
            form.instance.usuario = self.request.user
        return super().form_valid(form)


class SoMeuAbrigoMixin:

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


def consultar_cep(request, cep):
    try:
        return JsonResponse(buscar_endereco(cep))
    except ViaCEPError as e:
        return JsonResponse({"erro": str(e)}, status=400)
