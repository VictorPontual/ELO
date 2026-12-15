from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from contas.models import Pesquisador
from contas.views import PesquisadorEditForm, PesquisadorForm, orcid_valido


class OrcidTests(SimpleTestCase):
    def test_digito_verificador(self):
        self.assertTrue(orcid_valido('0000-0002-1825-0097'))
        self.assertTrue(orcid_valido('0000-0002-1694-233X'))
        self.assertFalse(orcid_valido('0000-0002-1825-0098'))


class FormularioPesquisadorTests(TestCase):
    def _dados(self, **extra):
        dados = {'nome': 'Bia Souza', 'email': 'bia@exemplo.org', 'vinculo': 'Residente do HUB',
                 'orcid': '0000-0002-1825-0097'}
        dados.update(extra)
        return dados

    def test_cadastro_grava_vinculo_e_orcid(self):
        form = PesquisadorForm(data=self._dados())
        self.assertTrue(form.is_valid(), form.errors)
        p = form.save()
        self.assertEqual(p.vinculo_id, 'Residente do HUB')
        self.assertTrue(p.vinculo.conta_como_membro_hu)
        self.assertEqual(p.orcid, '0000-0002-1825-0097')

    def test_orcid_opcional_normalizado_e_validado(self):
        self.assertTrue(PesquisadorForm(data=self._dados(orcid='')).is_valid())
        form = PesquisadorForm(data=self._dados(orcid='https://orcid.org/000000021825 0097'.replace(' ', '')))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['orcid'], '0000-0002-1825-0097')
        for ruim in ('0000-0002-1825-0098', '1234', '0000-0002-1825-009Y'):
            form = PesquisadorForm(data=self._dados(orcid=ruim))
            self.assertFalse(form.is_valid(), ruim)
            self.assertIn('orcid', form.errors)

    def test_vinculos_da_proposta_com_marcacao(self):
        from projetos.models import VinculoPesquisador
        PesquisadorForm()
        membros = set(VinculoPesquisador.objects.filter(conta_como_membro_hu=True)
                      .values_list('nome_vinculo', flat=True))
        self.assertEqual(membros, {
            'Servidor HUB', 'Docente da UnB com atuação no HU', 'Residente do HUB',
            'Profissional do HUB com outro vínculo'})
        self.assertEqual(VinculoPesquisador.objects.count(), 9)

    def test_edicao_troca_o_vinculo(self):
        p = PesquisadorForm(data=self._dados()).save()
        dados = self._dados(vinculo='Graduando', formacao='graduacao', orcid='')
        form = PesquisadorEditForm(data=dados, instance=p)
        self.assertTrue(form.is_valid(), form.errors)
        p = form.save()
        p.refresh_from_db()
        self.assertEqual((p.vinculo_id, p.orcid), ('Graduando', ''))


class TelasPesquisadorTests(TestCase):
    def test_paginas_mostram_vinculo_e_orcid(self):
        admin = User.objects.create_superuser('adm3', 'adm3@exemplo.org', 'x')
        self.client.force_login(admin)
        self.assertContains(self.client.get(reverse('cadastro')), 'name="orcid"')
        p = PesquisadorForm(data={'nome': 'Caio', 'email': 'caio@exemplo.org',
                                  'vinculo': 'Servidor HUB', 'orcid': ''}).save()
        self.assertContains(self.client.get(reverse('editar_pesquisador', args=[p.pk])), 'name="vinculo"')
        self.assertContains(self.client.get(reverse('lista_pesquisadores')), 'Servidor HUB')
