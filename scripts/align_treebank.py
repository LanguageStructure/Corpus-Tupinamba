#!/usr/bin/env python3
"""Relaciona as sentenças da treebank tiradas de Araújo às unidades do catecismo.

A comparação usa um esqueleto comum às duas grafias (`common.skeleton`) e respeita o capítulo e a
ordem do texto. O resultado, `corpus/catecismo-araujo/treebank-links.tsv`, é uma proposta
automática: a coluna `status` distingue `automatico`, `revisado` e `rejeitado`, e as linhas revisadas
ou rejeitadas são mantidas quando o script roda de novo.
"""
import re
from difflib import SequenceMatcher

import common as C

LINKS = C.CATECHISM / 'treebank-links.tsv'
FIELDS = ['sent_id', 'unit_ids', 'score', 'status', 'note']
MIN_SCORE = .62
MAX_SPAN = 6
# A treebank conta como capítulo 11 do livro 3 o que a transcrição dá como fim do capítulo 10.
SECTION_OF = {'l3c11': 'l3c10.d10.2', 'l3c10': 'l3c10.d10.1'}


def similarity(a, b):
    """Semelhança entre 0 e 1; a sentença `a` pode ser só uma parte da unidade `b`."""
    if not a or not b:
        return 0.
    m = SequenceMatcher(None, a, b, autojunk=False)
    full = m.ratio()
    if len(a) < 12 or len(b) < 1.3 * len(a):
        return full
    blocks = [x for x in m.get_matching_blocks() if x.size > 1]
    if not blocks:
        return full
    span = blocks[-1].b + blocks[-1].size - blocks[0].b
    part = 2 * sum(x.size for x in blocks) / (len(a) + max(span, len(a)))
    return max(full, .97 * part)


def chapter(ref):
    m = re.match(r'livro (\d)(?:, cap\. (\d+))?', ref)
    if m:
        return f'l{m[1]}c{int(m[2] or 1):02d}'
    m = re.match(r'calendário, (\d+) de (\w+)', ref)
    return f'cal.{ {"janeiro": "01", "fevereiro": "02"}[m[2]]}' if m else None


def align(sents, units):
    """Alinhamento monótono. Uma sentença pode cobrir até MAX_SPAN unidades seguidas, várias
    sentenças podem cair na mesma unidade, e umas e outras podem ficar sem par."""
    a = [C.skeleton(s.get('text')) for s in sents]
    b = [C.skeleton(C.strip_speaker(u['text_source'])) for u in units]
    n, m = len(a), len(b)
    best = [[0.] * (m + 1) for _ in range(n + 1)]
    move = [[None] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        for j in range(m + 1):
            options = []
            if i:
                options.append((best[i - 1][j], ('sentence', 0, 0)))
            if j:
                options.append((best[i][j - 1], ('unit', 0, 0)))
            for k in range(1, min(MAX_SPAN, j) + 1) if i else ():
                joined = ''.join(b[j - k:j])
                if k > 1 and (len(joined) > 1.5 * len(a[i - 1]) or units[j - k + 1]['speaker']):
                    break  # uma sentença não atravessa a mudança de falante
                score = similarity(a[i - 1], joined) if k == 1 else \
                    SequenceMatcher(None, a[i - 1], joined, autojunk=False).ratio()
                if score >= MIN_SCORE:
                    # Depois de uma só unidade, a próxima sentença ainda pode voltar a ela.
                    before = best[i - 1][j] if k == 1 else best[i - 1][j - k]
                    options.append((before + score - .5, ('match', k, score)))
            if options:
                best[i][j], move[i][j] = max(options, key=lambda o: o[0])
    i, j, pairs = n, m, []
    while i or j:
        kind, k, score = move[i][j]
        if kind == 'unit':
            j -= 1
            continue
        if kind == 'match':
            pairs.append((sents[i - 1], units[j - k:j], score))
            j -= k if k > 1 else 0
        i -= 1
    return pairs[::-1]


def main():
    units = [u for u in C.read_tsv(C.UNITS) if not u['dup_of']]
    kept = {r['sent_id']: r for r in C.read_tsv(LINKS) if r['status'] != 'automatico'} if LINKS.exists() else {}
    groups, last = {}, None
    sents = [s for s in C.read_conllu(C.TREEBANK) if s.get('source') == 'araujo']
    for s in sents:
        last = chapter(s.get('source_ref')) or last
        if s.get('sent_id') not in kept:
            groups.setdefault(last, []).append(s)
    rows = dict(kept)
    for ch, group in groups.items():
        ch = SECTION_OF.get(ch, ch)
        pool = [u for u in units if u['section'] == ch or u['section'].startswith(ch + '.')]
        for s, us, score in align(group, pool):
            rows[s.get('sent_id')] = {'sent_id': s.get('sent_id'), 'unit_ids': ' '.join(u['id'] for u in us),
                                      'score': f'{score:.2f}', 'status': 'automatico'}
    order = [s.get('sent_id') for s in sents]
    C.write_tsv(LINKS, FIELDS, [rows[k] for k in order if k in rows])
    print(f'{len(rows)} de {len(sents)} sentenças relacionadas ao catecismo')


if __name__ == '__main__':
    main()
