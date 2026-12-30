#!/usr/bin/env python3
"""Lê de volta um lote de frases inteiras revisado pelo autor.

    python scripts/review_batch.py treebank/revisao/lote-01.conllu ARQUIVO [--dry-run]

O primeiro arquivo é o lote como foi entregue, que não deve ser editado; o segundo, o que voltou. As frases com
`# revisao = sim` (ou `feita`) são aplicadas inteiras, com as propostas do lote e as mudanças do autor:

- catecismo, poemas e cartas: a árvore passa a `# annotation = revisado` e não é mais regravada. Se a forma de uma palavra
  do catecismo mudou, muda também `text_book` em `units.tsv`. A dos versos se muda à mão em `verses.tsv`;
- treebank principal: só as colunas que mudaram, com registro em `mudancas.tsv`. As marcas `Auto=` da frase saem.

As frases já revisadas são puladas, para que o mesmo arquivo possa voltar com mais frases feitas. As outras ficam em
aberto. Se alguma delas tiver mudanças, o programa as lista e não aplica nada.
"""
import re
import sys
from collections import Counter

import book_text
import common as C
import improve_treebank as I
import potar
import validate as V

COLUMNS = {'form': 1, 'lemma': 2, 'upos': 3, 'xpos': 4, 'feats': 5, 'head': 6, 'deprel': 7}
XPOS = {'NOUN': 'n', 'VERB': 'v', 'PRON': 'pron', 'PROPN': 'propn', 'ADV': 'adv', 'ADP': 'posp', 'PART': 'prcl',
        'DET': 'dem', 'NUM': 'num', 'CCONJ': 'cconj', 'SCONJ': 'sconj', 'PUNCT': 'punct', 'INTJ': 'intj'}


def read(path):
    """Lê o arquivo mesmo que o editor tenha trocado tabulações por espaços ou o fim de linha."""
    text = C.Path(path).read_text(encoding='utf-8-sig').replace('\r\n', '\n')
    out = []
    for block in re.split(r'\n\s*\n', text):
        s = C.Sentence()
        for line in filter(str.strip, block.split('\n')):
            m = re.match(r'\s*#\s*([\w\[\]-]+)\s*=\s*(.*)', line)
            if m:
                s.meta.append((m[1], m[2].strip()))
            elif not line.lstrip().startswith('#'):
                s.rows.append(line.split('\t') if line.count('\t') == 9 else line.split())
        if s.get('sent_id'):
            out.append(s)
    return out


def approved(s):
    return bool(re.match(r'(sim|s|ok|feit[ao])\b', s.get('revisao').strip().lower()))


def misc(cell, *drop):
    return '|'.join(x for x in cell.split('|') if x.split('=')[0] not in drop) or '_'


def written(s):
    """O texto da frase, com os espaços de `SpaceAfter`."""
    return ''.join(r[1] + ('' if 'SpaceAfter=No' in r[9] else ' ') for r in s.surface()).strip()


def differences(old, new):
    if [r[0] for r in old.rows] != [r[0] for r in new.rows]:
        return ['palavras acrescentadas ou tiradas']
    return [f'{o[0]} {o[1]}: {f} {o[i]} → {n[i]}' for o, n in zip(old.rows, new.rows) for f, i in COLUMNS.items()
            if o[i] != n[i]]


def clean(old, new):
    """Tira as marcas de dúvida e acerta o XPOS das palavras cujo UPOS mudou."""
    before = {r[0]: r for r in old.rows}
    for r in new.rows:
        o = before.get(r[0])
        r[9] = misc(r[9], 'Duvida')
        if o and o[1] == r[1] and r[3] != o[3] and r[4] == o[4]:
            r[4] = XPOS.get(r[3], r[4])


def into_draft(new, target, unit):
    """Catecismo, poemas e cartas: a árvore revisada substitui o rascunho."""
    text = written(new)
    changed = text != target.get('text')
    if changed and unit is None:
        return 'o texto mudou; mude verses.tsv ou lines.tsv à mão'
    if changed:
        unit.update(text_book=text, status='revisado')
    values = {'text': text, 'annotation': 'revisado'}
    if changed:
        values['text_status'] = 'revisado'
    target.meta = [(k, values.get(k, v)) for k, v in target.meta if not (changed and k == 'text_marked')]
    target.rows = potar.split(new.rows)[0]
    return ''


def into_treebank(new, target, log):
    """Treebank principal, na grafia da TuDeT: muda só o que difere, e registra."""
    if [r[0] for r in new.rows] != [r[0] for r in target.rows]:
        return 'palavras acrescentadas ou tiradas; aplicar à mão'
    shown = book_text.sentence(target)
    for n, t, now in zip(new.rows, target.rows, shown.rows):
        for field, i in COLUMNS.items():
            if n[i] == now[i]:
                continue
            log.append(dict(sent_id=target.get('sent_id'), token=t[0], form=t[1], field=field, before=t[i], after=n[i],
                            rule='revisão do autor'))
            t[i] = n[i]
        t[9] = misc(t[9], 'Auto')
    target.meta = [(k, ' '.join(r[1] for r in target.surface()) if k == 'text' else v) for k, v in target.meta]
    por = new.get('text_por')
    if por and por != target.get('text_por'):                      # tradução do autor: deixa de ser automática
        log.append(dict(sent_id=target.get('sent_id'), token='', form='', field='text_por', before=target.get('text_por'),
                        after=por, rule='revisão do autor'))
        target.meta = [(k, por if k == 'text_por' else v) for k, v in target.meta if k not in ('text_por_status', 'text_por_note')]
        if 'text_por' not in dict(target.meta):
            at = [k for k, _ in target.meta].index('text') + 1
            target.meta.insert(at, ('text_por', por))
    return ''


def main(original, path, dry):
    before = {s.get('sent_id'): s for s in read(original)}
    files = {p: C.read_conllu(p) for p in (C.CATECHISM_TREES, C.POEM_TREES, C.LETTER_TREES, C.TREEBANK)}
    # a treebank vem por último: suas frases dos poemas e das cartas têm identificadores próprios
    where = {s.get('sent_id'): (p, s) for p, sents in files.items() for s in sents}
    units, log = C.read_tsv(C.UNITS), C.read_tsv(I.LOG)
    by_id, count, notes = {u['id']: u for u in units}, Counter(), []
    for new in read(path):
        sid = new.get('sent_id')
        old = before.get(sid)
        if not old:
            notes.append(f'{sid}: não é deste lote')
            continue
        if any(len(r) != 10 for r in new.rows):
            notes.append(f'{sid}: linha sem as 10 colunas')
            continue
        if where[sid][1].get('annotation') == 'revisado':
            count['já aplicadas antes'] += 1
            continue
        diff = differences(old, new)
        if not approved(new):
            count['em aberto, com mudanças' if diff else 'em aberto'] += 1
            notes += [f'{sid}: sem "sim", mas mudou: {d}' for d in diff]
            continue
        clean(old, new)
        errors = []
        check = C.Sentence([('text', written(new)), ('annotation', 'revisado')], new.rows)
        V.check_structure(check, lambda kind, detail='', row=None: errors.append(f'{kind} {detail}'.strip()))
        file, target = where[sid]
        problem = '; '.join(errors) or (into_treebank(new, target, log) if file == C.TREEBANK
                                        else into_draft(new, target, by_id.get(sid)))
        if problem:
            notes.append(f'{sid}: {problem}')
            count['com problema'] += 1
            continue
        count['aprovadas com mudanças' if diff else 'aprovadas sem mudanças'] += 1
        notes += [f'{sid}: {d}' for d in diff]
    print(dict(count))
    print('\n'.join(notes))
    if not dry:
        for p, sents in files.items():
            C.write_conllu(p, sents)
        C.write_tsv(C.UNITS, C.UNIT_FIELDS, units)
        C.write_tsv(I.LOG, I.FIELDS, log)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a != '--dry-run']
    if len(args) != 2:
        sys.exit(__doc__)
    main(*args, '--dry-run' in sys.argv)
