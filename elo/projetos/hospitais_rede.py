"""Hospitais da Rede HU Brasil (antiga Rede Ebserh).

Fonte: páginas oficiais gov.br/hubrasil/pt-br/hospitais-universitarios e as
subpáginas por região (consulta de 14/12/2026). A página cita 46 hospitais, mas
só 42 têm nome nas páginas; os que faltarem entram pelo botão de criar.

Sem dependência do Django: usado pela migração que carrega a lista.
"""
import unicodedata

HUB = 'HUB-UnB'

# (sigla, nome) por região.
HOSPITAIS = [
    # Centro-Oeste
    ('HC-UFG', 'Hospital das Clínicas da UFG'),
    ('HUB-UnB', 'Hospital Universitário de Brasília'),
    ('HUJM-UFMT', 'Hospital Universitário Júlio Müller'),
    ('Humap-UFMS', 'Hospital Universitário Maria Aparecida Pedrossian'),
    ('HU-UFCAT', 'Hospital Universitário da Universidade Federal de Catalão - Adib Elias'),
    ('HU-UFGD', 'Hospital Universitário da Grande Dourados'),
    # Nordeste
    ('CH-UFC', 'Complexo Hospitalar da UFC'),
    ('HC-UFPE', 'Hospital das Clínicas da UFPE'),
    ('Huab-UFRN', 'Hospital Universitário Ana Bezerra'),
    ('HUAC-UFCG', 'Hospital Universitário Alcides Carneiro'),
    ('HUJB-UFCG', 'Hospital Universitário Júlio Bandeira'),
    ('HUL-UFS', 'Hospital Universitário de Lagarto'),
    ('HULW-UFPB', 'Hospital Universitário Lauro Wanderley'),
    ('Huol-UFRN', 'Hospital Universitário Onofre Lopes'),
    ('HUPAA-Ufal', 'Hospital Universitário Professor Alberto Antunes'),
    ('Hupes-UFBA', 'Hospital Universitário Professor Edgard Santos'),
    ('HU-UFMA', 'Hospital Universitário da UFMA'),
    ('HU-UFPI', 'Hospital Universitário do Piauí'),
    ('HU-UFS', 'Hospital Universitário da UFS'),
    ('HU-Univasf', 'Hospital de Ensino Dr. Washington Antônio de Barros'),
    ('MCO-UFBA', 'Maternidade Climério de Oliveira'),
    ('MEJC-UFRN', 'Maternidade Escola Januário Cicco'),
    # Norte
    ('CHU-UFPA', 'Complexo Hospitalar Universitário da UFPA'),
    ('HDT-UFNT', 'Hospital de Doenças Tropicais da UFNT'),
    ('HUGV-Ufam', 'Hospital Universitário Getúlio Vargas'),
    ('HU-UFRR', 'Hospital Universitário da Universidade Federal de Roraima'),
    ('HU-Unifap', 'Hospital Universitário da Unifap'),
    # Sudeste
    ('CH-UFRJ', 'Complexo Hospitalar da Universidade Federal do Rio de Janeiro'),
    ('HC-UFMG', 'Hospital das Clínicas da UFMG'),
    ('HC-UFTM', 'Hospital de Clínicas da UFTM'),
    ('HC-UFU', 'Hospital de Clínicas da Universidade Federal de Uberlândia'),
    ('Huap-UFF', 'Hospital Universitário Antônio Pedro'),
    ('Hucam-Ufes', 'Hospital Universitário Cassiano Antônio Moraes'),
    ('Huse-Unirio', 'Hospital Universitário dos Servidores do Estado'),
    ('HU-UFJF', 'Hospital Universitário da UFJF'),
    ('HU-UFSCar', 'Hospital Universitário da UFSCar'),
    ('HU-UFSJ', 'Hospital Universitário da Universidade Federal de São João del-Rei'),
    # Sul
    ('CHC-UFPR', 'Complexo do Hospital de Clínicas da UFPR'),
    ('HE-UFPel', 'Hospital Escola da UFPel'),
    ('HU-Furg', 'Hospital Universitário Dr. Miguel Riet Corrêa Jr.'),
    ('HUSM-UFSM', 'Hospital Universitário de Santa Maria'),
    ('HU-UFSC', 'Hospital Universitário da UFSC'),
]


def rotulo(sigla, nome):
    return f'{sigla} – {nome}'


def _norm(texto):
    texto = unicodedata.normalize('NFKD', str(texto or '')).encode('ascii', 'ignore').decode()
    return ' '.join(texto.lower().replace('–', '-').split())


def correspondente(nome_existente):
    """Rótulo oficial que corresponde a um nome digitado, ou None se não houver
    correspondência clara (sigla ou nome completo iguais, ou o rótulo oficial)."""
    alvo = _norm(nome_existente)
    if not alvo:
        return None
    for sigla, nome in HOSPITAIS:
        candidatos = {_norm(sigla), _norm(nome), _norm(rotulo(sigla, nome))}
        if alvo in candidatos:
            return rotulo(sigla, nome)
        # "HC-UFG - Hospital das Clínicas..." ou "HC-UFG (Goiânia)": começa pela sigla.
        if alvo.startswith(_norm(sigla) + ' ') or alvo.startswith(_norm(sigla) + '-') or alvo.startswith(_norm(sigla) + '('):
            return rotulo(sigla, nome)
    return None


def eh_hub(nome):
    return _norm(nome).startswith(_norm(HUB))
