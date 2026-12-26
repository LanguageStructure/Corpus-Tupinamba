"""Texto na ortografia do livro, calculado na hora da geração do site.

As regras estão em `tupi_ortho.py` (lista comentada em `orthography/rules.tsv`). O resultado não é
gravado nos arquivos canônicos: quando uma regra muda, basta gerar o site de novo.
"""
import copy
from difflib import SequenceMatcher

import common as C
from tupi_ortho import tb_to_book

# Nomes próprios estrangeiros a que as regras não se aplicam.
KEEP = {'Andre'}
# Semelhança mínima para que a frase da treebank valha como versão da unidade inteira.
MIN_WHOLE = .9


def word(form):
    return form if form in KEEP or form == '_' else tb_to_book(form)


def sentence(s):
    """Cópia da sentença com FORM, LEMMA e `text` na ortografia do livro."""
    out = copy.deepcopy(s)
    if s.get('status') != 'fonte':
        return out
    for r in out.rows:
        r[1], r[2] = word(r[1]), word(r[2])
    new = {'text': ' '.join(r[1] for r in out.surface()), 'status': 'automatico'}
    out.meta = [(k, new.get(k, v)) for k, v in out.meta]
    return out


def unit(u, spelling, sentences, spans):
    """(texto na ortografia do livro, estado, origem) de uma unidade do catecismo.

    `sentences` são as frases da treebank ligadas à unidade, já convertidas, e `spans`, quantas
    unidades cada uma cobre. O impresso de 1618 não marca a glotal, e por isso não há regra para ele:
    sem frase correspondente, a unidade continua não convertida.
    """
    if u['text_book']:
        return u['text_book'], u['status'], 'unidade'
    source = C.strip_speaker(u['text_source'])
    if len(sentences) == 1 and spans == [1]:
        text = sentences[0].get('text')
        ratio = SequenceMatcher(None, C.skeleton(text), C.skeleton(source), autojunk=False).ratio()
        if ratio >= MIN_WHOLE:
            return text, 'automatico', 'treebank'
    if spelling == 'fonologica':
        return tb_to_book(source), 'automatico', 'regras'
    return '', 'fonte', ''
