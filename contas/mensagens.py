from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin


class MensagensMixin(SuccessMessageMixin):
    error_message = 'Não foi possível salvar. Confira os campos destacados.'

    def form_invalid(self, form):
        messages.error(self.request, self.error_message)
        return super().form_invalid(form)
