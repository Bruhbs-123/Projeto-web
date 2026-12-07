from datetime import date

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models

from tutores.models import Abrigo, Tutor


class Animal(models.Model):
    PORTE_CHOICES = [
        ('P', 'Pequeno'),
        ('M', 'Médio'),
        ('G', 'Grande'),
    ]

    ESPECIE_CHOICES = [
        ('cachorro', 'Cachorro'),
        ('gato', 'Gato'),
        ('outro', 'Outro'),
    ]

    STATUS_CHOICES = [
        ('disponivel', 'Disponível'),
        ('em_processo', 'Em processo'),
        ('adotado', 'Adotado'),
        ('inativo', 'Inativo'),
    ]

    nome = models.CharField(max_length=100)
    especie = models.CharField(max_length=20, choices=ESPECIE_CHOICES)
    raca = models.CharField(max_length=50, blank=True, null=True)
    idade = models.IntegerField(help_text="Idade em anos")
    porte = models.CharField(max_length=1, choices=PORTE_CHOICES)
    descricao = models.TextField(blank=True, null=True)
    cep = models.CharField(max_length=9, help_text="CEP de onde o animal se encontra")
    # Foto real, enviada pelo abrigo (arquivo salvo em media/animais/). É a que importa para quem adota.
    foto = models.ImageField("Foto do animal", upload_to="animais/", blank=True, null=True,
                             validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"])])
    # Foto ilustrativa da raça (Dog API / Cat API): só aparece se o abrigo não enviou a foto real.
    foto_url = models.URLField("Foto ilustrativa da raça (endereço)", blank=True, null=True)
    abrigo = models.ForeignKey(Abrigo, on_delete=models.SET_NULL, null=True, blank=True, related_name='animais')
    tutor = models.ForeignKey(Tutor, on_delete=models.SET_NULL, null=True, blank=True, related_name='animais')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='disponivel')

    class Meta:
        verbose_name_plural = "animais"

    def __str__(self):
        return f"{self.nome} ({self.especie})"

    @property
    def foto_principal(self):
        """A foto mostrada no site: a real, se houver; senão, a ilustrativa da raça."""
        if self.foto:
            return self.foto.url
        return self.foto_url or ""

    @property
    def foto_ilustrativa(self):
        """True quando a foto mostrada é só da raça (não é o próprio animal)."""
        return not self.foto and bool(self.foto_url)


class Adocao(models.Model):
    """Registro de uma adoção: qual animal foi para qual tutor e quando."""

    animal = models.ForeignKey(Animal, on_delete=models.CASCADE, related_name='adocoes')
    tutor = models.ForeignKey(Tutor, on_delete=models.CASCADE, related_name='adocoes')
    data = models.DateField(default=date.today)
    observacoes = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "adoção"
        verbose_name_plural = "adoções"

    def clean(self):
        if self.data and self.data > date.today():
            raise ValidationError("A data da adoção não pode ser futura.")
        if self.animal_id and not self.pk and self.animal.status in ('adotado', 'inativo'):
            raise ValidationError("Este animal não está disponível para adoção.")

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # Registrar a adoção também atualiza o animal.
        self.animal.status = 'adotado'
        self.animal.tutor = self.tutor
        self.animal.save()
        # Fecha os pedidos de adoção deste animal: o de quem adotou fica "aprovado"; algum outro, "recusado".
        self.animal.solicitacoes.filter(status__in=['pendente', 'aprovada'], tutor=self.tutor).update(status='aprovada')
        self.animal.solicitacoes.filter(status='pendente').update(status='recusada')

    def __str__(self):
        return f"{self.animal.nome} adotado por {self.tutor.nome}"


class SolicitacaoAdocao(models.Model):
    """Pedido de adoção feito por um tutor pelo site (caso de uso UC06 - Solicitar Adoção).

    Fluxo: o tutor clica em "Quero adotar" -> o pedido fica "pendente" e o animal "Em processo"
    -> o abrigo aprova (e registra a adoção) ou recusa (o animal volta a ficar disponível).
    O tutor também pode cancelar enquanto o pedido está pendente.
    """

    STATUS_CHOICES = [
        ('pendente', 'Aguardando o abrigo'),
        ('aprovada', 'Aprovado'),
        ('recusada', 'Recusado'),
        ('cancelada', 'Cancelado pelo adotante'),
    ]

    animal = models.ForeignKey(Animal, on_delete=models.CASCADE, related_name='solicitacoes')
    tutor = models.ForeignKey(Tutor, on_delete=models.CASCADE, related_name='solicitacoes')
    mensagem = models.TextField("Conte um pouco sobre você", blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pendente')
    criada_em = models.DateTimeField("pedido em", auto_now_add=True)

    class Meta:
        verbose_name = "pedido de adoção"
        verbose_name_plural = "pedidos de adoção"
        ordering = ['-criada_em']
        constraints = [
            # Regra do UC06: um animal não pode ter dois pedidos em andamento ao mesmo tempo.
            # Garantida pelo próprio banco de dados, mesmo que duas pessoas cliquem juntas.
            models.UniqueConstraint(fields=['animal'], condition=models.Q(status='pendente'),
                                    name='um_pedido_pendente_por_animal'),
        ]

    def __str__(self):
        return f"{self.tutor.nome} quer adotar {self.animal.nome} ({self.get_status_display()})"
