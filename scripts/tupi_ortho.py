"""Conversão para a ortografia de Gerardi (2023) da treebank e do calendário do catecismo.

A grafia de 1618 não tem função própria: ela não escreve a oclusiva glotal, e por isso nenhuma regra
a converte. A lista comentada das regras está em `orthography/rules.tsv`.
"""
import re
import unicodedata as U

VS = '[aeiouɨãẽĩõũ]\u0303?'          # ɨ̃ não tem forma pré-composta


def _strip_stress(s):
    """Tira os acentos de intensidade e mantém o til."""
    s = ''.join(c for c in U.normalize('NFD', s) if c not in '\u0301\u0300')
    s = re.sub('([eo])\u0302', '\\1\u0303', s)      # ê ô valem ẽ õ
    return U.normalize('NFC', s)


def tb_to_book(s):
    """Grafia da treebank ou do calendário -> ortografia do livro."""
    s = U.normalize('NFC', s)
    s = re.sub("[’‘']", 'ʔ', s)
    s = re.sub(r'(?<=[áéóɨ])u\b|(?<=[skr]o)u\b', 'w', s)             # iʃóu -> isow
    s = _strip_stress(s).replace('ɲ', 'j')
    s = re.sub(r'(?<=[bdkmnprstβ])ʔ', '', s, flags=re.I)             # Nd’eʔi -> Neʔi
    s = re.sub(rf'([kp])[wu](?=[aeã])', r'\1ʷ', s)
    s = re.sub(rf'pj(?={VS})', 'pʲ', s)
    s = re.sub(r'(?<=[iɨ])ʃ', 's', s)
    s = re.sub(r'(m)b(?![rl])', r'\1', s, flags=re.I)                # nomes ficam: Ambrosio
    s = re.sub(r'(n)d(?![rl])', r'\1', s, flags=re.I)                # nomes ficam: Andre
    s = s.replace('maʔenua', 'maʔenwa')                              # lembrar-se, por decisão do autor
    return s
