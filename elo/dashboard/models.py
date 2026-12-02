from zoneinfo import ZoneInfo

from django.db import models

FUSO_BRASILIA = ZoneInfo('America/Sao_Paulo')


class Retrato(models.Model):
    """Cópia dos dados do dashboard num momento (projetos, fomento e o que mais
    existir no banco), para dar para ver os números de antes.

    Um retrato novo só é gravado quando os dados mudam (ver `retratos.atualizar`).
    """

    ORIGEM_AUTOMATICA = 'automatica'
    ORIGEM_CARGA = 'carga'
    ORIGEM_MANUAL = 'manual'
    ORIGENS = [
        (ORIGEM_AUTOMATICA, 'Automática (mudança notada ao abrir o dashboard)'),
        (ORIGEM_CARGA, 'Carga da planilha'),
        (ORIGEM_MANUAL, 'Atualização manual'),
    ]

    criado_em = models.DateTimeField(auto_now_add=True, db_index=True)
    origem = models.CharField(max_length=20, choices=ORIGENS)
    descricao = models.CharField(max_length=255, blank=True)
    projetos = models.PositiveIntegerField(default=0)
    assinatura = models.CharField(max_length=64)  # sha256 dos dados, para notar mudança
    dados = models.JSONField()

    class Meta:
        ordering = ['-criado_em', '-id']
        verbose_name = 'Retrato dos indicadores'
        verbose_name_plural = 'Retratos dos indicadores'

    def __str__(self):
        return f'{self.criado_em_brasilia:%d/%m/%Y %H:%M} · {self.get_origem_display()}'

    @property
    def criado_em_brasilia(self):
        """O projeto guarda as horas em UTC; para exibir e para o "hoje" do retrato."""
        return self.criado_em.astimezone(FUSO_BRASILIA)
