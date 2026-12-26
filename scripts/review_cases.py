#!/usr/bin/env python3
"""Casos por decidir da treebank em um só CoNLL-U, para revisar e devolver.

    python scripts/review_cases.py export                       grava treebank/revisao/casos.conllu
    python scripts/review_cases.py import ARQUIVO [--dry-run]   aplica as decisões do arquivo revisado
    python scripts/review_cases.py fill                         aplica as sugestões que ficaram sem decisão

O arquivo traz as sentenças inteiras, na ortografia do livro, agrupadas por tipo de dúvida. Cada caso está
no MISC da palavra: `Duvida=` (coluna), `Sugestao=` e `Decisao=?`. Quem revisa escreve `sim` ou `nao` em
`Decisao`, ou muda qualquer coluna. O que continuar com `?` e sem mudança segue em aberto.

A importação compara com `treebank/revisao/casos.conllu`, que não deve ser editado, e registra cada mudança
em `treebank/mudancas.tsv`. Os valores de `fill` não foram conferidos por ninguém: levam `Auto=` com o nome da
coluna no MISC da palavra. Ao conferir um deles, apague a marca.
"""
import sys
from collections import Counter, defaultdict

import book_text
import common as C
import improve_treebank as I

ORIGINAL = C.ROOT / 'treebank/revisao/casos.conllu'
COLUMNS = {'form': 1, 'lemma': 2, 'upos': 3, 'xpos': 4, 'feats': 5, 'head': 6, 'deprel': 7}
HELP = ('Em cada palavra com Decisao=? no MISC, escreva Decisao=sim para aceitar a sugestão ou Decisao=nao para '
        'manter o que está. Para outra solução, mude a própria coluna; se o errado for o UPOS, mude o UPOS. O que ficar com ? continua em aberto.')


# Sugestões das regras que o contexto mostra erradas, com o valor posto no lugar delas.
BETTER = {
    ('araujo-0135', '3'): ('upos', 'PROPN', 'nome próprio (Cireneu)'),
    ('camaroes-0039', '4'): ('upos', 'PROPN', 'parte do nome Diogo da Costa'),
    ('araujo-0168', '6'): ('lemma', 'uβ', 'o- + uβ: ao próprio pai'),
    ('araujo-0220', '14'): ('lemma', 'katupaβẽ', 'a forma já é o lema'),
    ('teatro-0135', '8'): ('lemma', 'monɨ', 'gerúndio em -aβo'),
    ('poemas-0004', '20'): ('lemma', 'juβ', 'causativo-comitativo de juβ'),
    ('poemas-0006', '20'): ('lemma', 'juβ', 'causativo-comitativo de juβ'),
    ('camaroes-0012', '2'): ('lemma', 'maran', 'como em maramojaŋ, guerrear'),
    ('camaroes-0037', '7'): ('lemma', 'orɨβ', '-katu já está em Intens=Yes'),
}


def group(row):
    """(ordem, nome) do tipo de dúvida."""
    if row['field'] == 'deprel':
        return 1, 'demonstrativo: det ou nmod (possuidor)?'
    if row['field'] == 'xpos':
        return 2, f'classe: XPOS {row["before"]} ou {row["after"]}?'
    return 3, 'lema que falta'


def export():
    cases = defaultdict(list)
    for r in C.read_tsv(I.HINTS):
        cases[r['sent_id']].append(r)
    sizes = Counter(group(r) for rows in cases.values() for r in rows)
    out = []
    for s in C.read_conllu(C.TREEBANK):
        rows = cases.get(s.get('sent_id'))
        if not rows:
            continue
        s = book_text.sentence(s)
        kind = min((group(r) for r in rows), key=lambda g: (g[0], -sizes[g], g[1]))
        notes = []
        for r in rows:
            word = next(w for w in s.rows if w[0] == r['token'])
            marks = ['Decisao=?', f'Duvida={r["field"]}', f'Sugestao={r["after"]}']
            assert 'Duvida=' not in word[9], r
            word[9] = '|'.join(sorted(([] if word[9] == '_' else word[9].split('|')) + marks))
            notes.append(('duvida', f'palavra {r["token"]} ({word[1]}): '
                                    f'{r["field"]} {r["before"]} → {r["after"]}'))
        keep = [(k, v) for k, v in s.meta if k in ('sent_id', 'text', 'text_por', 'text_eng', 'source', 'source_ref')]
        s.meta = [('grupo', kind[1]), *keep, *notes]
        out.append(((kind[0], -sizes[kind], kind[1]), s))
    out = [s for _, s in sorted(out, key=lambda x: x[0])]
    out[0].meta.insert(0, ('como_revisar', HELP))
    C.write_conllu(ORIGINAL, out)
    print(f'{sum(map(len, cases.values()))} casos em {len(out)} sentenças')
    print(Counter(s.get('grupo') for s in out).most_common())


def misc(row):
    return dict(x.split('=', 1) for x in row[9].split('|') if '=' in x)


def decide(path, dry):
    before = {s.get('sent_id'): s for s in C.read_conllu(ORIGINAL)}
    bank = C.read_conllu(C.TREEBANK)
    index = {s.get('sent_id'): s for s in bank}
    log, problems, count = C.read_tsv(I.LOG), [], Counter()
    for new in C.read_conllu(path):
        sid = new.get('sent_id')
        old, target = before.get(sid), index.get(sid)
        if not old or [r[0] for r in new.rows] != [r[0] for r in old.rows]:
            problems.append(f'{sid}: palavras acrescentadas, tiradas ou sentença desconhecida; aplicar à mão')
            continue
        shown = book_text.sentence(target)
        for o, n, t, now in zip(old.rows, new.rows, target.rows, shown.rows):
            if len(n) != 10:
                problems.append(f'{sid}:{o[0]}: {len(n)} colunas em vez de 10')
                continue
            case, answer = misc(o), misc(n).get('Decisao', '?').strip().lower().replace('ã', 'a')
            changes = {f: n[i] for f, i in COLUMNS.items() if n[i] != o[i]}
            if 'Duvida' in case:
                field, value = case['Duvida'], case['Sugestao']
                if field in changes or changes and answer == '?':
                    count['outra solução'] += 1
                elif answer in ('sim', 's'):
                    changes[field] = value
                    count['aceitas'] += 1
                elif answer in ('nao', 'n'):
                    count['recusadas'] += 1
                else:
                    count['em aberto'] += 1
                    if answer != '?':
                        problems.append(f'{sid}:{o[0]}: Decisao={answer} não entendida')
                refused = answer in ('nao', 'n') or changes and changes.get(field) != value
                if refused:                                        # para a sugestão não voltar
                    log.append(dict(sent_id=sid, token=o[0], form=t[1], field=field, before=o[COLUMNS[field]],
                                    after=value, rule='sugestão', decisao='recusada'))
            for field, value in changes.items():
                i = COLUMNS[field]
                if now[i] != o[i]:
                    problems.append(f'{sid}:{o[0]}: {field} mudou na treebank depois da exportação')
                    continue
                if field in ('form', 'lemma') and target.get('status') == 'fonte' and book_text.word(value) != value:
                    problems.append(f'{sid}:{o[0]}: {field} {value} viraria {book_text.word(value)} no site')
                log.append(dict(sent_id=sid, token=o[0], form=t[1], field=field, before=t[i], after=value,
                                rule='revisão do autor'))
                t[i] = value
                if field == 'form':
                    target.meta = [(k, ' '.join(r[1] for r in target.surface()) if k == 'text' else v)
                                   for k, v in target.meta]
                count['valores mudados'] += 1
    print(dict(count))
    print('\n'.join(problems) or 'Nenhum problema.')
    if not dry:
        C.write_conllu(C.TREEBANK, bank)
        C.write_tsv(I.LOG, I.FIELDS, log)


def fill():
    bank, log = C.read_conllu(C.TREEBANK), C.read_tsv(I.LOG)
    words = {(s.get('sent_id'), r[0]): r for s in bank for r in s.rows}
    done = Counter()
    for h in C.read_tsv(I.HINTS):
        key = h['sent_id'], h['token']
        field, value, why = BETTER.get(key, (h['field'], h['after'], 'sugestão das regras'))
        r = words[key]
        log.append(dict(sent_id=key[0], token=key[1], form=r[1], field=field, before=r[COLUMNS[field]], after=value,
                        rule=f'automático, por conferir: {why}'))
        r[COLUMNS[field]] = value
        marks = misc(r)
        marks['Auto'] = ','.join(sorted({*marks.get('Auto', '').split(','), field} - {''}))
        r[9] = '|'.join(f'{k}={v}' for k, v in sorted(marks.items()))
        done[field] += 1
    C.write_conllu(C.TREEBANK, bank)
    C.write_tsv(I.LOG, I.FIELDS, log)
    print('valores automáticos', dict(done))


if __name__ == '__main__':
    if sys.argv[1:2] == ['export']:
        export()
    elif sys.argv[1:2] == ['import'] and len(sys.argv) > 2:
        decide(C.Path(sys.argv[2]), '--dry-run' in sys.argv)
    elif sys.argv[1:2] == ['fill']:
        fill()
    else:
        sys.exit(__doc__)
