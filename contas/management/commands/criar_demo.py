"""Comando: python manage.py criar_demo

Preenche o sistema com dados de exemplo para a apresentação: abrigos, tutores,
animais com foto, uma adoção, vacinas (uma atrasada e uma agendada) e consultas.
Pode rodar quantas vezes quiser: o que já existe não é duplicado.
"""
from datetime import date, datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from animais.models import Adocao, Animal
from contas.demo import ABRIGO_DEMO, CONTAS_DEMO, TUTOR_DEMO, obter_usuario_demo
from saude.models import Consulta, HistoricoVacina
from tutores.models import Abrigo, Tutor

# O primeiro abrigo e a primeira tutora são os das contas de demonstração.
ABRIGOS = [
    ABRIGO_DEMO,
    {'nome': 'ONG Miados e Latidos', 'responsavel': 'Pedro Lima', 'email': 'ola@miadoselatidos.exemplo',
     'telefone': '(11) 3333-2002', 'cep': '01001000', 'endereco': 'Praça da Sé, Sé, São Paulo, SP',
     'foto_url': 'https://cdn2.thecatapi.com/images/b7k.jpg',
     'descricao': 'ONG de São Paulo que cuida de gatos e cães idosos até a adoção responsável.'},
]

TUTORES = [
    TUTOR_DEMO,
    {'nome': 'Marcos Alves', 'email': 'marcos.alves@exemplo.com', 'telefone': '(11) 99999-0002',
     'cep': '01001000', 'endereco': 'Praça da Sé, Sé, São Paulo, SP'},
]

# Fotos vindas da própria Dog API / Cat API.
ANIMAIS = [
    {'nome': 'Thor', 'especie': 'cachorro', 'raca': 'Alaskan Husky', 'idade': 3, 'porte': 'G', 'cep': '70040010',
     'descricao': 'Brincalhão, adora correr e se dá bem com crianças.', 'abrigo': 0,
     'foto_url': 'https://cdn2.thedogapi.com/images/DJ_glutgg.jpg'},
    {'nome': 'Pipoca', 'especie': 'cachorro', 'raca': 'Affenpinscher', 'idade': 2, 'porte': 'P', 'cep': '70040010',
     'descricao': 'Pequena e carinhosa, ideal para apartamento.', 'abrigo': 0,
     'foto_url': 'https://cdn4.thedogapi.com/optimized/ox50ZwWo3v.jpg'},
    {'nome': 'Duque', 'especie': 'cachorro', 'raca': 'Airedale Terrier', 'idade': 5, 'porte': 'M', 'cep': '01001000',
     'descricao': 'Calmo e muito leal.', 'abrigo': 1,
     'foto_url': 'https://cdn2.thedogapi.com/images/ryqWuE_1T.jpg'},
    {'nome': 'Neve', 'especie': 'cachorro', 'raca': 'American Eskimo Dog', 'idade': 1, 'porte': 'M', 'cep': '01001000',
     'descricao': 'Filhote cheio de energia.', 'abrigo': 1, 'status': 'em_processo',
     'foto_url': 'https://cdn4.thedogapi.com/optimized/FpTUahuFwc.jpg'},
    {'nome': 'Luna', 'especie': 'gato', 'raca': 'Bengal', 'idade': 2, 'porte': 'P', 'cep': '70040010',
     'descricao': 'Curiosa e independente.', 'abrigo': 0,
     'foto_url': 'https://cdn2.thecatapi.com/images/d5r.jpg'},
    {'nome': 'Floco', 'especie': 'gato', 'raca': 'Persian', 'idade': 4, 'porte': 'P', 'cep': '01001000',
     'descricao': 'Tranquilo, gosta de colo.', 'abrigo': 1,
     'foto_url': 'https://cdn2.thecatapi.com/images/d1a.jpg'},
    {'nome': 'Bento', 'especie': 'cachorro', 'raca': 'Afghan Hound', 'idade': 6, 'porte': 'G', 'cep': '70040010',
     'descricao': 'Adotado pela Ana em demonstração.', 'abrigo': 0,
     'foto_url': 'https://cdn4.thedogapi.com/optimized/RtPH6hO5gs.jpg'},
]


class Command(BaseCommand):
    help = 'Cria dados e contas de demonstração para a apresentação.'

    def handle(self, *args, **options):
        hoje = date.today()

        for perfil in CONTAS_DEMO:
            obter_usuario_demo(perfil)

        abrigos = [Abrigo.objects.get_or_create(email=a['email'], defaults=a)[0] for a in ABRIGOS]
        for abrigo, dados in zip(abrigos, ABRIGOS):
            if not abrigo.foto_url:
                abrigo.foto_url, abrigo.descricao = dados['foto_url'], dados['descricao']
                abrigo.save()
        tutores = [Tutor.objects.get_or_create(email=t['email'], defaults=t)[0] for t in TUTORES]

        animais = {}
        for dados in ANIMAIS:
            dados = dict(dados, abrigo=abrigos[dados['abrigo']])
            animal, _ = Animal.objects.get_or_create(nome=dados['nome'], especie=dados['especie'], defaults=dados)
            animais[animal.nome] = animal

        # Uma adoção já registrada (o Bento foi adotado pela Ana).
        bento = animais['Bento']
        if not bento.adocoes.exists():
            Adocao.objects.create(animal=bento, tutor=tutores[0], data=hoje - timedelta(days=5),
                                  observacoes='Adoção de demonstração.')

        # Vacinas: uma atrasada e uma agendada, para o calendário de pendentes.
        HistoricoVacina.objects.get_or_create(
            animal=bento, nome_vacina='V10',
            defaults={'data_aplicacao': hoje - timedelta(days=380), 'proxima_dose': hoje - timedelta(days=15)},
        )
        HistoricoVacina.objects.get_or_create(
            animal=bento, nome_vacina='Antirrábica',
            defaults={'data_aplicacao': hoje - timedelta(days=200), 'proxima_dose': hoje + timedelta(days=20)},
        )
        HistoricoVacina.objects.get_or_create(
            animal=animais['Luna'], nome_vacina='Tríplice felina',
            defaults={'data_aplicacao': hoje - timedelta(days=30), 'proxima_dose': hoje + timedelta(days=335)},
        )

        quando = timezone.make_aware(datetime.combine(hoje - timedelta(days=3), time(14, 30)))
        Consulta.objects.get_or_create(
            animal=bento, veterinario='Dra. Paula Mendes',
            defaults={'data_consulta': quando, 'diagnostico': 'Check-up pós-adoção: saudável.',
                      'observacoes': 'Retorno em 6 meses.'},
        )

        self.stdout.write(self.style.SUCCESS(
            f'Demonstração pronta: {Abrigo.objects.count()} abrigos, {Tutor.objects.count()} tutores, '
            f'{Animal.objects.count()} animais. Contas: demo_abrigo (Abrigo Patas Felizes) e demo_tutor (Ana Ribeiro).'
        ))
