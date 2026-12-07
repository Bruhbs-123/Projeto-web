"""Mensagens de sucesso e de erro nas telas de cadastro, edição e exclusão.

É o mesmo que os slides fazem à mão nas views em função:
    messages.success(request, "Produto cadastrado com sucesso!")
    messages.error(request, "Erro ao cadastrar o produto. Verifique os dados informados.")

Nas views em classe, o Django já tem o SuccessMessageMixin para a mensagem de
sucesso (atributo success_message). Este mixin acrescenta a mensagem de erro.
"""
from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin


class MensagensMixin(SuccessMessageMixin):
    error_message = 'Não foi possível salvar. Confira os campos destacados.'

    def form_invalid(self, form):
        messages.error(self.request, self.error_message)
        return super().form_invalid(form)
