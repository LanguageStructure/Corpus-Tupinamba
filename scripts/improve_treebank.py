#!/usr/bin/env python3
"""Corrige na treebank o que as regras permitem decidir sozinhas e registra cada mudança.

    python scripts/improve_treebank.py             aplica as correções e atualiza os dois registros
    python scripts/improve_treebank.py --dry-run   só mostra as contagens

`treebank/mudancas.tsv` tem uma linha por valor trocado (antes e depois). `treebank/sugestoes.tsv` tem os
casos que dependem de análise: nada neles foi mudado. Rodar de novo não refaz o que já foi corrigido.
Para recusar uma mudança, volte o valor na treebank e escreva `recusada` na coluna `decisao`.
"""
import sys
from collections import Counter

import book_text
import common as C
import morph as M
import preannotate as P
from validate import XPOS, XPOS_VARIANT

LOG, HINTS = C.ROOT / 'treebank/mudancas.tsv', C.ROOT / 'treebank/sugestoes.tsv'
FIELDS = ['sent_id', 'token', 'form', 'field', 'before', 'after', 'rule', 'decisao']
COL = {'lemma': 2, 'xpos': 4, 'feats': 5, 'deprel': 7}
FROM_UPOS = {'NOUN': 'n', 'PROPN': 'propn', 'VERB': 'v', 'ADV': 'adv', 'ADP': 'posp', 'PRON': 'pron', 'PART': 'prcl',
             'NUM': 'num', 'INTJ': 'intj', 'CCONJ': 'cconj', 'SCONJ': 'sconj', 'PUNCT': 'punct', 'DET': 'dem'}
# Antes do nome são `det`. O autor confirmou aʔe e akʷe nos casos que estavam em dúvida.
DEMONSTRATIVES = {'ko', 'iko', 'ajpo', 'ako', 'kʷe', 'akʷe', 'eβokʷe', 'aʔe'}

# Predicados com dois objetos, o que o UD não aceita, resolvidos um a um.
BY_HAND = {
    ('araujo-0158', '6', 'deprel'): ('obl', 'sintagma com a posposição rese'),
    ('araujo-0166', '3', 'deprel'): ('obl', 'posposição com possuidor (com ele); o objeto é aβaaβa'),
    ('teatro-0151', '15', 'deprel'): ('advmod', 'quantificador solto (todos); o objeto é tapijara e a enumeração'),
    ('teatro-0202', '11', 'deprel'): ('vocative', 'a tradução é um chamado: porco, queimo-te'),
    ('camaroes-0055', '1', 'deprel'): ('nsubj', 'o verbo tem o índice de 1ª exclusiva; o objeto é maʔe'),
}


def fixes(s, book):
    """(linha, campo, valor novo, regra, certo?) para cada caso encontrado em uma sentença."""
    words = s.words
    ends = [r[1] in P.END for r in words]
    for i, (r, b) in enumerate(zip(words, book.words)):
        form, upos, xpos = b[1], r[3], r[4]
        low = form.lower()
        head = words[int(r[6]) - 1] if r[6] != '0' else None
        if (s.get('sent_id'), r[0], 'deprel') in BY_HAND:
            value, why = BY_HAND[s.get('sent_id'), r[0], 'deprel']
            yield r, 'deprel', value, why, True
        # XPOS
        std = xpos if xpos in XPOS else XPOS_VARIANT.get(xpos.lower(), xpos.lower() if xpos.lower() in XPOS else '')
        if xpos == '_' or '=' in xpos:
            if upos in FROM_UPOS:
                yield r, 'xpos', FROM_UPOS[upos], 'xpos-ausente' if xpos == '_' else 'traço no lugar do XPOS', True
        elif std and std != xpos:
            yield r, 'xpos', std, 'xpos-variante', True
        if std and upos in FROM_UPOS and upos not in XPOS[std]:
            yield r, 'xpos', FROM_UPOS[upos], f'XPOS {std} não combina com UPOS {upos}: qual dos dois?', False
        # lema e PronType
        question = next((words[k][1] for k in range(i, len(words)) if ends[k]), '') == '?'
        initial = not i or ends[i - 1]
        if r[2] == '_' or r[2] in FROM_UPOS:
            if upos == 'PUNCT':
                yield r, 'lemma', r[1], 'lema da pontuação', True
            else:
                same = [a for a in P.readings(form, question, initial) if a.upos == upos and a.lemma != '_']
                if same:
                    a = same[0]
                    rival = min((x.cost for x in same if x.lemma != a.lemma), default=9)
                    sure = a.cost <= .5 and rival - a.cost >= .15 and book_text.word(a.lemma) == a.lemma
                    # lema igual à forma com desinência (oguβa, atɨraβeβo) é uma palavra não analisada
                    sure = sure and not (a.lemma.lower() == low and upos in ('NOUN', 'VERB') and low[-1] in 'ao'
                                         and not M.is_v(low[-2]))
                    yield r, 'lemma', a.lemma, 'lema pelas regras', sure
        if upos == 'PRON' and 'PronType=' not in r[5]:
            c = next((a for a in M.analyse(low, question) if a.kind == 'pron' and 'PronType' in a.feats), None)
            if c:
                feats = {**M.feats_dict(r[5]), 'PronType': c.feats['PronType']}
                yield r, 'feats', M.feats_text(feats), 'PronType da classe fechada', c.cost < .5
        if 'Aspect=Iter' in r[5] and 'Red=' not in r[5] and upos in ('NOUN', 'VERB') and M.reduplication(form):
            # iakakapa: o radical akakaβ não é reduplicado
            feats = {**M.feats_dict(r[5]), 'Red': M.reduplication(form)}
            yield r, 'feats', M.feats_text(feats), 'reduplicação (6.5.3.1)', r[2] != 'akakap'
        # relações
        if head is not None and r[7] == 'nmod' and head[3] in ('NOUN', 'PROPN'):
            if upos == 'NUM':
                yield r, 'deprel', 'nummod', 'numeral com nome', True
            elif upos == 'DET':
                sure = low in DEMONSTRATIVES and 'Rel=Cont' not in head[5]
                yield r, 'deprel', 'det', 'demonstrativo com nome' if sure else 'demonstrativo ou possuidor?', sure
        if upos == 'ADV' and r[7] == 'advcl' and not any(x[6] == r[0] and x[3] != 'PUNCT' for x in words):
            yield r, 'deprel', 'advmod', 'advérbio sem dependentes não é oração', True


def main():
    M.load()
    old = C.read_tsv(LOG) if LOG.exists() else []
    refused = {(r['sent_id'], r['token'], r['field'], r['after']) for r in old if r.get('decisao') == 'recusada'}
    sents, log, hints = C.read_conllu(C.TREEBANK), [], []
    for s in sents:
        for r, field, value, why, sure in list(fixes(s, book_text.sentence(s))):
            before = r[COL[field]]
            row = dict(sent_id=s.get('sent_id'), token=r[0], form=r[1], field=field, before=before, after=value, rule=why)
            if value == before or (row['sent_id'], r[0], field, value) in refused:
                continue
            if sure:
                r[COL[field]] = value
                log.append(row)
            else:
                hints.append(row)
    print('mudanças', len(log), Counter(x['rule'] for x in log).most_common())
    print('sugestões', len(hints), Counter(x['rule'].split(':')[0].split(' não')[0] for x in hints).most_common())
    if '--dry-run' in sys.argv:
        return log, hints
    C.write_conllu(C.TREEBANK, sents)
    C.write_tsv(LOG, FIELDS, old + log)
    C.write_tsv(HINTS, FIELDS[:-1], hints)


if __name__ == '__main__':
    main()
