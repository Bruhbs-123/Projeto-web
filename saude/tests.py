from datetime import date, timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from django.contrib.auth.models import Group, User

from animais.models import Adocao, Animal
from tutores.models import Abrigo, Tutor

from .models import Consulta, HistoricoVacina


def criar_animal(nome='Rex', abrigo=None):
    return Animal.objects.create(
        nome=nome, especie='cachorro', idade=3, porte='M', cep='01001000', abrigo=abrigo,
    )


def conta_de_abrigo(nome='Patas'):
    usuario = User.objects.create_user(username=f'abrigo_{nome}', password='senha-teste-123')
    usuario.groups.add(Group.objects.get(name='Abrigo'))
    abrigo = Abrigo.objects.create(nome=nome, email=f'{nome}@exemplo.com', telefone='1', usuario=usuario)
    return usuario, abrigo


def conta_de_tutor(nome='Ana'):
    usuario = User.objects.create_user(username=f'tutor_{nome}', password='senha-teste-123')
    usuario.groups.add(Group.objects.get(name='Tutor'))
    tutor = Tutor.objects.create(nome=nome, email=f'{nome}@exemplo.com', telefone='1', usuario=usuario)
    return usuario, tutor


class ValidacaoVacinaTests(TestCase):
    def setUp(self):
        self.animal = criar_animal()

    def test_vacina_valida_passa(self):
        v = HistoricoVacina(
            animal=self.animal,
            nome_vacina='Antirrábica',
            data_aplicacao=date.today() - timedelta(days=10),
            proxima_dose=date.today() + timedelta(days=355),
        )
        v.clean()

    def test_proxima_dose_em_branco_passa(self):
        v = HistoricoVacina(
            animal=self.animal,
            nome_vacina='Giárdia',
            data_aplicacao=date.today(),
        )
        v.clean()

    def test_aplicacao_futura_gera_erro(self):
        v = HistoricoVacina(
            animal=self.animal,
            nome_vacina='V10',
            data_aplicacao=date.today() + timedelta(days=1),
        )
        with self.assertRaises(ValidationError):
            v.clean()

    def test_proxima_dose_antes_da_aplicacao_gera_erro(self):
        v = HistoricoVacina(
            animal=self.animal,
            nome_vacina='V10',
            data_aplicacao=date.today(),
            proxima_dose=date.today() - timedelta(days=1),
        )
        with self.assertRaises(ValidationError):
            v.clean()

    def test_proxima_dose_igual_a_aplicacao_gera_erro(self):
        v = HistoricoVacina(
            animal=self.animal,
            nome_vacina='V10',
            data_aplicacao=date.today(),
            proxima_dose=date.today(),
        )
        with self.assertRaises(ValidationError):
            v.clean()


class VacinasPendentesTests(TestCase):
    def setUp(self):
        usuario, abrigo = conta_de_abrigo()
        self.animal = criar_animal(abrigo=abrigo)
        self.client.force_login(usuario)
        self.hoje = date.today()

    def pendentes(self):
        resposta = self.client.get(reverse('saude:vacinas_pendentes'))
        self.assertEqual(resposta.status_code, 200)
        return list(resposta.context['pendentes'])

    def test_vacina_com_proxima_dose_aparece(self):
        HistoricoVacina.objects.create(
            animal=self.animal, nome_vacina='Antirrábica',
            data_aplicacao=self.hoje - timedelta(days=60),
            proxima_dose=self.hoje - timedelta(days=30),
        )
        self.assertEqual(len(self.pendentes()), 1)

    def test_vacina_sem_proxima_dose_nao_aparece(self):
        HistoricoVacina.objects.create(
            animal=self.animal, nome_vacina='Giárdia',
            data_aplicacao=self.hoje - timedelta(days=60),
        )
        self.assertEqual(self.pendentes(), [])

    def test_pendencia_some_quando_vacina_e_reaplicada(self):
        HistoricoVacina.objects.create(
            animal=self.animal, nome_vacina='Antirrábica',
            data_aplicacao=self.hoje - timedelta(days=60),
            proxima_dose=self.hoje - timedelta(days=30),
        )
        HistoricoVacina.objects.create(
            animal=self.animal, nome_vacina='Antirrábica',
            data_aplicacao=self.hoje - timedelta(days=30),
        )
        self.assertEqual(self.pendentes(), [])

class ConsultaTests(TestCase):
    def test_tutor_registra_consulta_do_pet_que_adotou(self):
        _, abrigo = conta_de_abrigo()
        usuario, tutor = conta_de_tutor()
        animal = criar_animal(abrigo=abrigo)
        Adocao.objects.create(animal=animal, tutor=tutor)
        self.client.force_login(usuario)
        resposta = self.client.post(reverse('saude:consulta_create'), {
            'animal': animal.pk, 'data_consulta': '2026-11-20T14:30',
            'veterinario': 'Dra. Paula', 'diagnostico': 'Saudável',
        })
        self.assertRedirects(resposta, reverse('saude:consulta_list'))
        self.assertEqual(Consulta.objects.count(), 1)

    def test_visitante_nao_ve_lista_de_consultas(self):
        resposta = self.client.get(reverse('saude:consulta_list'))
        self.assertRedirects(resposta, reverse('login') + '?next=' + reverse('saude:consulta_list'))


class QuemCuidaDoAnimalTests(TestCase):
    """A saúde é de quem cuida do animal: o abrigo antes da adoção, o tutor depois."""

    def setUp(self):
        self.conta_patas, self.patas = conta_de_abrigo('Patas')
        self.conta_miados, self.miados = conta_de_abrigo('Miados')
        self.conta_ana, self.ana = conta_de_tutor('Ana')
        self.rex = criar_animal('Rex', abrigo=self.patas)
        self.vacina = HistoricoVacina.objects.create(
            animal=self.rex, nome_vacina='V10', data_aplicacao=date.today() - timedelta(days=5))

    def nova_vacina(self):
        return self.client.post(reverse('saude:vacina_create'), {
            'animal': self.rex.pk, 'nome_vacina': 'Antirrábica',
            'data_aplicacao': date.today().isoformat(),
        })

    def test_abrigo_registra_vacina_do_seu_animal(self):
        self.client.force_login(self.conta_patas)
        self.assertRedirects(self.nova_vacina(), reverse('saude:vacina_list'))
        self.assertEqual(self.rex.vacinas.count(), 2)

    def test_outro_abrigo_nao_ve_nem_edita(self):
        self.client.force_login(self.conta_miados)
        self.assertEqual(self.nova_vacina().status_code, 200)  # volta com erro no campo animal
        self.assertEqual(self.rex.vacinas.count(), 1)
        self.assertEqual(self.client.get(reverse('saude:vacina_update', args=[self.vacina.pk])).status_code, 404)
        self.assertNotContains(self.client.get(reverse('saude:vacina_list')), 'V10')

    def test_depois_da_adocao_a_saude_passa_para_o_tutor(self):
        Adocao.objects.create(animal=self.rex, tutor=self.ana)
        self.client.force_login(self.conta_patas)
        self.assertEqual(self.client.get(reverse('saude:vacina_update', args=[self.vacina.pk])).status_code, 404)
        self.client.force_login(self.conta_ana)
        self.assertEqual(self.client.get(reverse('saude:vacina_update', args=[self.vacina.pk])).status_code, 200)
        self.assertContains(self.client.get(reverse('saude:vacina_list')), 'V10')

    def test_tutor_nao_ve_pet_que_nao_adotou(self):
        self.client.force_login(self.conta_ana)
        self.assertNotContains(self.client.get(reverse('saude:vacina_list')), 'V10')

    def test_ficha_esconde_saude_de_quem_nao_cuida(self):
        url = reverse('animal-detail', args=[self.rex.pk])
        self.assertNotContains(self.client.get(url), 'V10')  # visitante
        self.client.force_login(self.conta_miados)
        self.assertNotContains(self.client.get(url), 'V10')
        self.client.force_login(self.conta_patas)
        self.assertContains(self.client.get(url), 'V10')
