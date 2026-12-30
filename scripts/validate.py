#!/usr/bin/env python3
"""Valida o corpus e a treebank.

Escreve `validation/issues.tsv` (um problema por linha) e `validation/summary.json` (contagens).
Com `--check`, falha se alguma categoria tiver mais problemas que em `validation/baseline.json`.
Depois de corrigir problemas, atualize a linha de base com `--update-baseline`.
"""
import json
import re
import sys
from collections import Counter

import common as C

OUT = C.ROOT / 'validation'
UPOS = set('ADJ ADP ADV AUX CCONJ DET INTJ NOUN NUM PART PRON PROPN PUNCT SCONJ SYM VERB X'.split())
DEPREL = set('''acl advcl advmod amod appos aux case cc ccomp clf compound conj cop csubj dep det discourse
dislocated expl fixed flat goeswith iobj list mark nmod nsubj nummod obj obl orphan parataxis punct reparandum
root vocative xcomp'''.split())
# XPOS em uso regular na treebank e a classe universal correspondente.
XPOS = {'n': {'NOUN', 'VERB'}, 'propn': {'PROPN'}, 'v': {'VERB', 'NOUN'}, 'vt': {'VERB', 'NOUN'},
        'vi': {'VERB', 'NOUN'}, 'adv': {'ADV'}, 'posp': {'ADP'}, 'pron': {'PRON'}, 'dem': {'DET', 'PRON'},
        'det': {'DET'}, 'prcl': {'PART'}, 'num': {'NUM'}, 'intj': {'INTJ'}, 'sconj': {'SCONJ'},
        'cconj': {'CCONJ'}, 'punct': {'PUNCT'}}
XPOS_VARIANT = {'pro': 'pron', 'pcl': 'prcl', 'noun': 'n', 'pn': 'propn', 'porn': 'pron', 'pos': 'posp',
                'cc': 'cconj', 'punc_t': 'punct', 'v1': 'v', 'conj': 'cconj', 'verb': 'v'}


def check_corpus(add):
    units, sections = C.read_tsv(C.UNITS), {s['section'] for s in C.read_tsv(C.SECTIONS)}
    ids = Counter(u['id'] for u in units)
    for u in units:
        def bad(kind, detail=''):
            add('corpus', u['id'], '', kind, detail)
        if ids[u['id']] > 1:
            bad('id-repetido')
        if u['section'] not in sections:
            bad('secao-inexistente', u['section'])
        if not u['text_source']:
            bad('texto-vazio')
        if u['status'] not in C.STATUSES:
            bad('estado-invalido', u['status'])
        if (u['status'] == 'fonte') == bool(u['text_book']):
            bad('estado-incoerente', 'text_book e status não combinam')
        if u['status'] == 'revisado' and re.search(r'[{}|⟨⟩]', u['text_book']):
            bad('marca-em-texto-revisado', u['text_book'])
        if u['dup_of']:
            if u['dup_of'] not in ids:
                bad('repeticao-sem-original', u['dup_of'])
        if re.search(r'[$%*+ƀꝑꝛſγί]', u['text_source']):
            bad('caractere-suspeito', u['text_source'])
    return set(ids)


def check_links(add, unit_ids, sent_ids):
    path = C.CATECHISM / 'treebank-links.tsv'
    for r in C.read_tsv(path) if path.exists() else ():
        if r['sent_id'] not in sent_ids or any(x not in unit_ids for x in r['unit_ids'].split()):
            add('corpus', r['sent_id'], '', 'relacao-quebrada', r['unit_ids'])


def check_tree(words, bad):
    heads = {}
    for r in words:
        if not r[6].isdigit() or int(r[6]) > len(words) or r[6] == r[0]:
            bad('head-invalido', r[6], r)
            return
        heads[int(r[0])] = int(r[6])
    if sum(h == 0 for h in heads.values()) != 1:
        bad('raiz-nao-unica')
    for r in words:
        if (r[6] == '0') != (r[7] == 'root'):
            bad('raiz-incoerente', f'{r[6]} {r[7]}', r)
    for start in heads:
        seen, cur = set(), start
        while cur:
            if cur in seen:
                bad('ciclo', str(start))
                return
            seen.add(cur)
            cur = heads[cur]


def check_treebank(add):
    sents = C.read_conllu(C.TREEBANK)
    ids = Counter(s.get('sent_id') for s in sents)
    for s in sents:
        def bad(kind, detail='', row=None):
            add('treebank', s.get('sent_id'), row[0] if row else '', kind, detail)
        if ids[s.get('sent_id')] > 1:
            bad('id-repetido')
        if any(len(r) != 10 for r in s.rows):
            bad('colunas')
            continue
        words = s.words
        if [r[0] for r in words] != [str(i) for i in range(1, len(words) + 1)]:
            bad('numeracao')
            continue
        check_tree(words, bad)
        if ' '.join(r[1] for r in s.surface()) != ' '.join(s.get('text').split()):
            bad('texto-diverge-das-formas')
        if not s.get('text_por'):
            bad('sem-traducao-por')
        if s.get('text_por_status') == 'automatico':
            bad('traducao-por-nao-revisada')
        if not s.get('text_eng'):
            bad('sem-traducao-eng')
        if s.get('source_inferred'):
            bad('fonte-suposta', s.get('source'))
        if s.get('note'):
            bad('nota-do-anotador', ' | '.join(v for k, v in s.meta if k == 'note'))
        for r in words:
            if 'Auto=' in r[9]:
                bad('valor-automatico', f'{r[1]} {r[9]}', r)
            upos, xpos, rel = r[3], r[4], r[7].split(':')[0]
            if upos not in UPOS:
                bad('upos-invalido', upos, r)
            if rel not in DEPREL:
                bad('deprel-invalido', r[7], r)
            if xpos == '_':
                bad('xpos-ausente', f'{r[1]} {upos}', r)
            elif xpos not in XPOS:
                std = XPOS_VARIANT.get(xpos.lower(), xpos.lower() if xpos.lower() in XPOS else '')
                bad('xpos-variante' if std else 'xpos-invalido', f'{xpos} → {std}' if std else f'{r[1]} {xpos}', r)
            elif upos not in XPOS[xpos]:
                bad('xpos-upos-incoerentes', f'{r[1]} {upos}/{xpos}', r)
            if r[2] == '_':
                bad('lema-ausente', r[1], r)
            if rel == 'case' and upos != 'ADP':
                bad('case-sem-adp', f'{r[1]} {upos}', r)
            if rel == 'punct' and upos != 'PUNCT':
                bad('punct-incoerente', f'{r[1]} {upos}', r)
            if upos in ('PRON', 'DET') and 'PronType=' not in r[5]:
                bad('prontype-ausente', f'{r[1]} {upos}', r)
            feats = [] if r[5] == '_' else r[5].split('|')
            if any('=' not in f for f in feats):
                bad('feats-malformados', r[5], r)
            elif [f.lower() for f in feats] != sorted(f.lower() for f in feats):
                bad('feats-fora-de-ordem', r[5], r)
            if re.search('[\u0300-\u036f]', r[1]) and re.search('[ɨíáó]\u0301|[áíóú]', r[1]):
                bad('acento-na-forma', r[1], r)
    return set(ids)


def spoken(text):
    """Expressão que aceita o texto da unidade com qualquer uma das leituras marcadas."""
    text = re.sub(r'\s+', '', C.strip_speaker(text))
    out = ''
    for part in re.split(r'(\{[^}]*\}|⟨[^⟩]*⟩)', text):
        if part[:1] == '{':
            out += '(?:' + '|'.join(re.escape(x) for x in part[1:-1].split('|')) + ')'
        else:
            out += re.escape(part.strip('⟨⟩'))
    return re.compile(out, re.I)


def check_structure(s, bad):
    """O que vale para toda árvore pré-anotada. Devolve False se as linhas não puderem ser lidas."""
    if s.get('annotation') not in C.ANNOTATIONS:
        bad('anotacao-invalida', s.get('annotation'))
    if any(len(r) != 10 for r in s.rows):
        bad('colunas')
        return False
    words = s.words
    if [r[0] for r in words] != [str(i) for i in range(1, len(words) + 1)]:
        bad('numeracao')
        return False
    check_tree(words, bad)
    if ''.join(r[1] for r in s.surface()) != ''.join(s.get('text').split()):
        bad('texto-diverge-das-formas')
    for r in words:
        if r[3] not in UPOS:
            bad('upos-invalido', r[3], r)
        if r[7].split(':')[0] not in DEPREL:
            bad('deprel-invalido', r[7], r)
    return True


def check_catechism_trees(add):
    """Estrutura do catecismo pré-anotado. Lemas e classes incertos já estão marcados com `Conf`."""
    units = {u['id']: u for u in C.read_tsv(C.UNITS)}
    seen = Counter()
    for s in C.read_conllu(C.CATECHISM_TREES):
        sid = s.get('sent_id')
        seen[sid] += 1

        def bad(kind, detail='', row=None):
            add('catecismo', sid, row[0] if row else '', kind, detail)
        if sid not in units or units[sid]['dup_of']:
            bad('unidade-inexistente')
            continue
        if not check_structure(s, bad):
            continue
        # árvore conferida cujo texto mudou depois em units.tsv
        text = units[sid]['text_book']
        if s.get('annotation') == 'revisado' and text and not spoken(text).fullmatch(''.join(s.get('text').split())):
            bad('texto-mudou-depois-da-revisao', text)
    for x in units.values():
        if not x['dup_of'] and seen[x['id']] != 1:
            add('catecismo', x['id'], '', 'unidade-sem-arvore' if not seen[x['id']] else 'id-repetido', '')


def check_poems(add, sent_ids):
    """Os poemas de Anchieta: versos, relação com a treebank e árvores."""
    verses, poems = C.read_tsv(C.VERSES), {p['poem']: int(p['verses']) for p in C.read_tsv(C.POEMS / 'poems.tsv')}
    ids, count = Counter(v['id'] for v in verses), Counter(v['poem'] for v in verses)
    periods, last = {}, ''
    for v in verses:
        def bad(kind, detail=''):
            add('poemas', v['id'], '', kind, detail)
        if ids[v['id']] > 1:
            bad('id-repetido')
        if v['poem'] not in poems:
            bad('poema-inexistente', v['poem'])
        if not v['text_book']:
            bad('texto-vazio')
        if v['status'] not in ('automatico', 'revisado'):
            bad('estado-invalido', v['status'])
        if (v['lang'] == 'tpn') != bool(v['sentence']):
            bad('verso-sem-sentenca', v['lang'])
        if v['sentence'] and v['sentence'] in periods and v['sentence'] != last:
            bad('sentenca-interrompida', v['sentence'])
        if v['sentence']:
            periods.setdefault(v['sentence'], []).append(v['text_book'])
        last = v['sentence']
    for p, n in poems.items():
        if count[p] != n:
            add('poemas', p, '', 'numero-de-versos', f'{n} em poems.tsv, {count[p]} em verses.tsv')
    for r in C.read_tsv(C.POEM_LINKS):
        if r['sentence'] not in periods or any(x not in sent_ids for x in r['treebank_ids'].split()):
            add('poemas', r['sentence'], '', 'relacao-quebrada', r['treebank_ids'])
    seen = Counter()
    for s in C.read_conllu(C.POEM_TREES):
        sid = s.get('sent_id')
        seen[sid] += 1

        def bad(kind, detail='', row=None):
            add('poemas', sid, row[0] if row else '', kind, detail)
        if sid not in periods:
            bad('sentenca-inexistente')
            continue
        check_structure(s, bad)
        if s.get('annotation') != 'treebank' and ''.join(s.get('text').split()) != ''.join(''.join(periods[sid]).split()):
            bad('texto-mudou-depois-da-revisao', ' '.join(periods[sid]))
    for sid in periods:
        if seen[sid] != 1:
            add('poemas', sid, '', 'sentenca-sem-arvore' if not seen[sid] else 'id-repetido', '')


def check_letters(add, sent_ids):
    """As cartas dos Camarões: cada linha numa frase, cada frase com tradução e árvore, e a relação com a treebank."""
    lines, sentences = C.read_tsv(C.LETTER_LINES), C.read_tsv(C.LETTER_SENTENCES)
    letters = {x['letter'] for x in C.read_tsv(C.LETTERS / 'letters.tsv')}
    ids, order = Counter(r['id'] for r in [*lines, *sentences]), []
    for r in lines:
        def bad(kind, detail=''):
            add('cartas', r['id'], '', kind, detail)
        if ids[r['id']] > 1:
            bad('id-repetido')
        if not r['text_source'] or not r['text_book']:
            bad('texto-vazio')
        if r['status'] not in ('automatico', 'revisado'):
            bad('estado-invalido', r['status'])
        if not order or order[-1] != r['sentence']:
            order.append(r['sentence'])
    if order != [s['id'] for s in sentences]:
        add('cartas', '', '', 'frases-fora-de-ordem', 'sentences.tsv e lines.tsv não combinam')
    for s in sentences:
        if ids[s['id']] > 1:
            add('cartas', s['id'], '', 'id-repetido', '')
        if s['letter'] not in letters:
            add('cartas', s['id'], '', 'carta-inexistente', s['letter'])
        if not s['text_por']:
            add('cartas', s['id'], '', 'sem-traducao-por', '')
        if any(x not in sent_ids for x in s['treebank_ids'].split()):
            add('cartas', s['id'], '', 'relacao-quebrada', s['treebank_ids'])
    periods, seen = {s['id']: [] for s in sentences}, Counter()
    for r in lines:
        periods.setdefault(r['sentence'], []).append(r['text_book'])
    for s in C.read_conllu(C.LETTER_TREES):
        sid = s.get('sent_id')
        seen[sid] += 1

        def bad(kind, detail='', row=None):
            add('cartas', sid, row[0] if row else '', kind, detail)
        if sid not in periods:
            bad('sentenca-inexistente')
            continue
        check_structure(s, bad)
        if s.get('annotation') != 'treebank' and ''.join(s.get('text').split()) != ''.join(''.join(periods[sid]).split()):
            bad('texto-mudou-depois-da-revisao', ' '.join(periods[sid]))
    for sid in periods:
        if seen[sid] != 1:
            add('cartas', sid, '', 'sentenca-sem-arvore' if not seen[sid] else 'id-repetido', '')


def check_grammar(add, sent_ids):
    """Os exemplos da gramática: uma árvore por exemplo, na ordem do arquivo."""
    examples = Counter(e['id'] for e in C.read_tsv(C.GRAMMAR / 'examples.tsv'))
    seen = Counter()
    for s in C.read_conllu(C.GRAMMAR_TREES):
        sid = s.get('sent_id')
        seen[sid.removeprefix('gramatica-')] += 1

        def bad(kind, detail='', row=None):
            add('gramatica', sid, row[0] if row else '', kind, detail)
        check_structure(s, bad)
        if any(x not in sent_ids for x in s.get('overlap').split()):
            bad('relacao-quebrada', s.get('overlap'))
    for x in examples | seen:
        if examples[x] != 1 or seen[x] != 1:
            add('gramatica', x, '', 'exemplo-sem-arvore' if not seen[x] else 'id-repetido', '')


def main():
    issues = []

    def add(layer, item, token, kind, detail):
        issues.append({'layer': layer, 'item': item, 'token': token, 'kind': kind, 'detail': detail})

    unit_ids = check_corpus(add)
    sent_ids = check_treebank(add)
    check_links(add, unit_ids, sent_ids)
    check_catechism_trees(add)
    check_poems(add, sent_ids)
    check_letters(add, sent_ids)
    check_grammar(add, sent_ids)
    summary = dict(sorted(Counter(f'{i["layer"]}/{i["kind"]}' for i in issues).items()))
    C.write_tsv(OUT / 'issues.tsv', ['layer', 'item', 'token', 'kind', 'detail'], issues)
    text = json.dumps(summary, ensure_ascii=False, indent=1) + '\n'
    (OUT / 'summary.json').write_text(text, encoding='utf-8')
    print(text)
    base = OUT / 'baseline.json'
    if '--update-baseline' in sys.argv:
        base.write_text(text, encoding='utf-8')
    if '--check' in sys.argv:
        old = json.loads(base.read_text(encoding='utf-8'))
        worse = [f'{k}: {old.get(k, 0)} → {v}' for k, v in summary.items() if v > old.get(k, 0)]
        if worse:
            sys.exit('Categorias que pioraram:\n  ' + '\n  '.join(worse))
        print('Nenhuma categoria piorou.')


if __name__ == '__main__':
    main()
