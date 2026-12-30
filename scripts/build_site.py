#!/usr/bin/env python3
"""Gera `docs/data/*.json` e `docs/downloads/*` a partir dos arquivos canônicos.

Os arquivos gerados não devem ser editados. `--check` só verifica se estão em dia.
"""
import json
import re
import sys
from collections import Counter, defaultdict

import book_text
import common as C
import corpus_stats
import dictionary

DOCS = C.ROOT / 'docs'
WORD = re.compile(r"[^\W\d_]+(?:[’'‘\-][^\W\d_]+)*")


def words(text):
    return WORD.findall(text)


def display(text):
    """Texto da treebank sem os espaços antes da pontuação."""
    return re.sub(r'\s+([,.;:?!])', r'\1', ' '.join(text.split()))


CONFIDENCE = re.compile(r'Conf=(\w+)')


def preannotated(path):
    """Um texto pré-anotado, em arquivo à parte: só a página das árvores o carrega, e quando pedido."""
    sents = C.read_conllu(path)
    out, conf = [], Counter()
    for s in sents:
        rows = []
        for r in s.rows:
            m = CONFIDENCE.search(r[9])
            rows.append(r[:8] + ([m[1]] if m else []))
            if s.get('annotation') == 'automatico' and r[0].isdigit() and r[3] != 'PUNCT':
                conf[m[1] if m else 'alta'] += 1
        out.append({'id': s.get('sent_id'), 'text': display(s.get('text')), 'orig': s.get('text_orig'),
                    'p': s.get('text_por'), 'pa': int(s.get('text_por_status') == 'automatico'), 'an': s.get('annotation'),
                    'es': C.state(s), 'rows': rows})
    stats = {'sentences': len(sents), 'words': sum(len(s.words) for s in sents),
             'annotation': {k: sum(s.get('annotation') == k for s in sents) for k in C.ANNOTATIONS},
             'read': sum(s.get('syntax') == 'lida' for s in sents),
             'confidence': {k: conf[k] for k in ('alta', 'media', 'baixa')}}
    return out, stats


def grammar_examples():
    """As árvores dos exemplos da gramática, com a tradução do livro, que é em inglês."""
    trees, _ = preannotated(C.GRAMMAR_TREES)
    for t, s in zip(trees, C.read_conllu(C.GRAMMAR_TREES)):
        t.update(e=s.get('text_eng'), ref=s.get('source_ref'), units=[])
    return trees


def poem_texts(trees):
    """Os poemas, um verso por unidade, e o primeiro verso de cada sentença."""
    state, first, sections = {t['id']: t['es'] for t in trees}, {}, defaultdict(list)
    heading = stanza = None
    for v in C.read_tsv(C.VERSES):
        sid, poem = v['sentence'], v['poem']
        item = {'id': v['id'], 'v': int(v['verse']), 'b': v['text_book'], 'st': v['status']}
        if (poem, v['stanza']) != stanza:
            item['z'] = 1
        if v['section'] and (poem, v['section']) != heading:
            item['h'] = v['section']
        stanza, heading = (poem, v['stanza']), (poem, v['section'])
        if sid and sid not in first:
            first[sid] = v['id']
            item['s'], item['tree'] = sid, state[sid]
        elif sid:
            item['sv'] = sid  # continua a sentença de um verso anterior
        if v['lang'] != 'tpn':
            item['lang'] = v['lang']
        if v['note']:
            item['note'] = v['note']
        sections[poem].append(item)
    text = {'id': 'poemas', 'title': 'Anchieta, Poemas', 'sections': [
        {'id': f'poemas.{p["poem"]}', 'title': p['title'], 'pages': p['pages'], 'book': '', 'chapter': '', 'spelling': 'treebank',
         'note': p['note'], 'units': sections[p['poem']]} for p in C.read_tsv(C.POEMS / 'poems.tsv')]}
    return text, first


def letter_texts(trees):
    """As cartas dos Camarões, uma frase por unidade, com as linhas da edição e a tradução de cada uma."""
    state = {t['id']: t['es'] for t in trees}
    lines, sections = defaultdict(list), defaultdict(list)
    for r in C.read_tsv(C.LETTER_LINES):
        lines[r['sentence']].append(r)
    for s in C.read_tsv(C.LETTER_SENTENCES):
        rows = lines[s['id']]
        item = {'id': s['id'], 't': ' '.join(r['text_source'] for r in rows), 'b': ' '.join(r['text_book'] for r in rows),
                'st': 'revisado' if all(r['status'] == 'revisado' for r in rows) else 'automatico', 'p': s['text_por'],
                'lines': [[r['text_book'], r['text_lit']] for r in rows], 'tree': state[s['id']]}
        ids = s['treebank_ids'].split()
        if ids:
            item['ud'] = ids
        notes = '; '.join(filter(None, [s['note'], *(r['note'] for r in rows)]))
        if notes:
            item['note'] = notes
        sections[s['letter']].append(item)
    return {'id': 'camaroes', 'title': 'Cartas dos Camarões (1645)', 'sections': [
        {'id': f'camaroes.{x["letter"]}', 'title': f'{x["letter"]}. {x["title"]}', 'date': x['date'], 'pages': x['pages'], 'book': '', 'chapter': '',
         'spelling': 'treebank', 'note': x['note'], 'units': sections[x['letter']]} for x in C.read_tsv(C.LETTERS / 'letters.tsv')]}


def word_cards(files, glossary):
    """O que a ficha de uma palavra mostra de cada lema: glosa, referências, formas e número de frases por arquivo."""
    count, forms = defaultdict(lambda: [0] * len(files)), defaultdict(Counter)
    for i, sents in enumerate(files):
        for rows in sents:
            seen = [r for r in rows if r[0].isdigit() and r[3] != 'PUNCT' and r[2] != '_']
            for lemma in {r[2].lower() for r in seen}:
                count[lemma][i] += 1
            for r in seen:
                forms[lemma_key(r)][r[1] if r[3] == 'PROPN' else r[1].lower()] += 1
    out = {}
    for lemma in sorted(forms):
        g = glossary.get(lemma, {})
        card = {'n': count[lemma.lower()], 'f': [f for f, _ in sorted(forms[lemma].items(), key=lambda x: (-x[1], x[0]))[:8]]}
        for key, val in (('g', g.get('glosa')), ('b', g.get('livro') and [g['livro'], g['livro_p']]),
                         ('d', g.get('navarro') and [g['navarro'], g['navarro_p']]), ('r', int(g.get('status') == 'revisado'))):
            if val:
                card[key] = val
        out[lemma] = card
    return out


def lemma_key(r):
    return r[2] if r[3] == 'PROPN' else r[2].lower()


def build():
    units, sections = C.read_tsv(C.UNITS), C.read_tsv(C.SECTIONS)
    links = [r for r in C.read_tsv(C.CATECHISM / 'treebank-links.tsv') if r['status'] != 'rejeitado']
    original = {s.get('sent_id'): s for s in C.read_conllu(C.TREEBANK)}
    sents = [book_text.sentence(s) for s in original.values()]
    book_sent = {s.get('sent_id'): s for s in sents}
    linked = {r['sent_id']: r for r in links}
    covering = defaultdict(list)
    last_of = defaultdict(list)  # a sentença aparece depois da última unidade que ela cobre
    for r in links:
        ids = r['unit_ids'].split()
        last_of[ids[-1]].append([r['sent_id'], len(ids)])
        for x in ids:
            covering[x].append((book_sent[r['sent_id']], len(ids)))
    spelling = {s['section']: s['spelling'] for s in sections}
    book = {}
    for u in units:
        cover = covering[u['id']]
        book[u['id']] = book_text.unit(u, spelling[u['section']], [s for s, _ in cover], [n for _, n in cover])

    auto_trees, auto_stats = preannotated(C.CATECHISM_TREES)
    poem_trees, poem_stats = preannotated(C.POEM_TREES)
    grammar_trees = grammar_examples()
    poem_text, first_verse = poem_texts(poem_trees)
    for t in poem_trees:
        t['units'] = [first_verse[t['id']]]
    in_poem = {x: first_verse[r['sentence']] for r in C.read_tsv(C.POEM_LINKS) for x in r['treebank_ids'].split()}
    letter_trees, letter_stats = preannotated(C.LETTER_TREES)
    letter_text = letter_texts(letter_trees)
    in_letter = {}
    for section in letter_text['sections']:
        for u in section['units']:
            for x in u.get('ud', ()):
                in_letter.setdefault(x, u['id'])
    in_whole = in_poem | in_letter                 # frases da treebank que estão num texto inteiro
    state = {t['id']: t['es'] for t in auto_trees}

    by_section = defaultdict(list)
    for u in units:
        item = {'id': u['id'], 't': C.strip_speaker(u['text_source']), 'st': book[u['id']][1]}
        for key, val in (('sp', u['speaker']), ('b', display(C.strip_speaker(book[u['id']][0]))),
                         ('by', book[u['id']][2]), ('p', u['text_por']),
                         ('r', u['ref']), ('dup', u['dup_of']), ('note', u['note']),
                         ('ud', last_of.get(u['id'])),
                         ('tree', state[u['dup_of'] or u['id']])):
            if val:
                item[key] = val
        by_section[u['section']].append(item)
    texts = [{'id': 'araujo', 'title': 'Araújo, Catecismo na língua brasílica (1618)', 'sections': [
        {'id': f'araujo.{s["section"]}', 'title': s['title'], 'book': s['book'], 'chapter': s['chapter'],
         'spelling': s['spelling'], 'note': s['note'], 'units': by_section[s['section']]} for s in sections]}, poem_text, letter_text]

    trees, extra = [], defaultdict(list)
    for s in sents:
        sid = s.get('sent_id')
        source_text = display(original[sid].get('text'))
        trees.append({'id': sid, 'orig': source_text if source_text != display(s.get('text')) else '', 'text': display(s.get('text')), 'p': s.get('text_por'),
                      'pa': int(s.get('text_por_status') == 'automatico'), 'es': C.state(s),
                      'src': s.get('source'), 'ref': s.get('source_ref'), 'units': linked[sid]['unit_ids'].split()
                      if sid in linked else [in_whole[sid]] if sid in in_whole else [], 'rows': [[r[i] for i in (0, 1, 2, 3, 4, 5, 6, 7)] for r in s.rows]})
        if sid not in linked and sid not in in_whole:
            extra[s.get('source')].append({'id': f'tb.{sid}', 't': '', 'st': s.get('status'), 'r': s.get('source_ref'),
                                           'ud': [[sid, 1]]})
    for src, (title, _) in C.TREEBANK_SOURCES.items():
        if not extra[src]:
            continue
        name = title if src != 'araujo' else 'Araújo · sentenças da treebank sem par na transcrição'
        texts.append({'id': f'tb-{src}', 'title': name, 'sections': [
            {'id': f'tb-{src}', 'title': name, 'book': '', 'chapter': '', 'spelling': 'treebank', 'note': '',
             'units': extra[src]}]})

    glossary = {g['lemma']: g for g in C.read_tsv(C.GLOSSARY)}
    lemmas = defaultdict(lambda: {'n': 0, 'forms': Counter(), 'sents': []})
    for s in sents:
        for r in s.words:
            if r[3] in ('PUNCT', 'X') or r[2] == '_':
                continue
            entry = lemmas[(lemma_key(r), r[3])]
            entry['n'] += 1
            entry['forms'][r[1].lower() if r[3] != 'PROPN' else r[1]] += 1
            if s.get('sent_id') not in entry['sents']:
                entry['sents'].append(s.get('sent_id'))
    lexicon = [{'l': k[0], 'u': k[1], 'n': v['n'], 'f': sorted(v['forms'].items(), key=lambda x: (-x[1], x[0])),
                's': v['sents'], **({'g': glossary[k[0]]['glosa']} if k[0] in glossary else {})} for k, v in sorted(lemmas.items())]
    cards = word_cards([[t['rows'] for t in f] for f in (trees, auto_trees, poem_trees, letter_trees, grammar_trees)], glossary)
    entries, cited, by_lemma = dictionary.build({k: c['n'] for k, c in cards.items()})
    for lemma, card in cards.items():
        if lemma in by_lemma:
            card['v'] = by_lemma[lemma]
            card['o'] = dictionary.other_senses(card.pop('g', ''), [entries[i] for i in card['v']])
            if not card['o']:
                del card['o']
    for x in lexicon:                                              # o dicionário vale mais que o glossário
        found = [entries[i] for i in by_lemma.get(x['l'], ()) if x['u'] in entries[i]['u']]
        if found:
            x['g'] = '|'.join(g for e in found for g in e['g'])

    main_units = [u for u in units if not u['dup_of']]
    tokens = [w for u in main_units for w in words(C.strip_speaker(u['text_source']))]
    covered = {x for r in links for x in r['unit_ids'].split()}
    tb_words = [r for s in sents for r in s.words]
    statistics = corpus_stats.build(sents, C.read_conllu(C.CATECHISM_TREES), C.read_conllu(C.POEM_TREES),
                                    C.read_conllu(C.LETTER_TREES), linked.keys() | in_whole.keys(), sections,
                                    C.read_tsv(C.POEMS / 'poems.tsv'), C.read_tsv(C.LETTERS / 'letters.tsv'), len(grammar_trees))
    stats = {
        'catechism': {
            'units': len(main_units), 'repeated': len(units) - len(main_units), 'sections': len(sections),
            'words': len(tokens), 'types': len({w.lower() for w in tokens}), 'in_treebank': len(covered),
            'origin': dict(Counter(book[u['id']][2] for u in main_units if book[u['id']][2]).most_common()),
            'status': {k: sum(book[u['id']][1] == k for u in main_units) for k in C.STATUSES},
            'spelling': dict(Counter(s['spelling'] for s in sections)),
            'by_book': [{'book': b, 'units': len(x := [u for u in main_units if book_of(u, sections) == b]),
                         'converted': sum(book[u['id']][1] != 'fonte' for u in x),
                         'in_treebank': sum(u['id'] in covered for u in x)}
                        for b in ['', *'12345678']]},
        'treebank': {
            'sentences': len(sents), 'words': len(tb_words), 'no_punct': sum(r[3] != 'PUNCT' for r in tb_words),
            'lemmas': len(lexicon), 'linked': len(links), 'por': sum(bool(s.get('text_por')) for s in sents),
            'por_unreviewed': sum(s.get('text_por_status') == 'automatico' for s in sents),
            'eng': sum(bool(s.get('text_eng')) for s in sents),
            'any_translation': sum(bool(s.get('text_por') or s.get('text_eng')) for s in sents),
            'by_source': [{'id': k, 'title': v[0], 'sentences': sum(s.get('source') == k for s in sents)}
                          for k, v in C.TREEBANK_SOURCES.items()],
            'upos': dict(Counter(r[3] for r in tb_words).most_common())},
        'poems': {'poems': len(poem_text['sections']), 'verses': len(verses := [u for s in poem_text['sections'] for u in s['units']]),
                  'words': sum(len(words(u['b'])) for u in verses)},
        'letters': {'letters': len(letter_text['sections']), 'sentences': len(phrases := [u for s in letter_text['sections'] for u in s['units']]),
                    'words': sum(len(words(u['b'])) for u in phrases), 'in_treebank': sum('ud' in u for u in phrases),
                    'reviewed': sum(u['st'] == 'revisado' for u in phrases)},
        'progress': statistics['progress'],
        'catechism_trees': auto_stats, 'poem_trees': poem_stats, 'letter_trees': letter_stats,
        'issues': json.loads((C.ROOT / 'validation/summary.json').read_text(encoding='utf-8')),
    }
    unit_rows = [{**u, 'text_book': book[u['id']][0], 'status': book[u['id']][1]} for u in units]
    return {
        DOCS / 'data/texts.json': dump(texts), DOCS / 'data/trees.json': dump(trees),
        DOCS / 'data/trees-catecismo.json': dump(auto_trees), DOCS / 'data/trees-poemas.json': dump(poem_trees),
        DOCS / 'data/trees-gramatica.json': dump(grammar_trees),
        DOCS / 'data/trees-cartas.json': dump(letter_trees),
        DOCS / 'data/lexicon.json': dump(lexicon), DOCS / 'data/stats.json': dump(stats, 1),
        DOCS / 'data/statistics.json': dump(statistics),
        DOCS / 'downloads/tupinamba.conllu': '\n'.join(map(str, sents)) + '\n',
        DOCS / 'downloads/tupinamba-grafia-tudet.conllu': C.TREEBANK.read_text(encoding='utf-8'),
        DOCS / 'downloads/catecismo-araujo.conllu': C.CATECHISM_TREES.read_text(encoding='utf-8'),
        DOCS / 'downloads/poemas-anchieta.conllu': C.POEM_TREES.read_text(encoding='utf-8'),
        DOCS / 'downloads/gramatica-gerardi.conllu': C.GRAMMAR_TREES.read_text(encoding='utf-8'),
        DOCS / 'downloads/cartas-camaroes.conllu': C.LETTER_TREES.read_text(encoding='utf-8'),
        DOCS / 'data/palavras.json': dump(cards),
        DOCS / 'data/dicionario.json': dump(entries), DOCS / 'data/dicionario-exemplos.json': dump(cited),
        DOCS / 'downloads/dicionario-gramatica.tsv': C.DICTIONARY.read_text(encoding='utf-8'),
        DOCS / 'downloads/glossario.tsv': C.GLOSSARY.read_text(encoding='utf-8'),
        DOCS / 'downloads/poemas-anchieta-versos.tsv': C.VERSES.read_text(encoding='utf-8'),
        DOCS / 'downloads/cartas-camaroes-linhas.tsv': C.LETTER_LINES.read_text(encoding='utf-8'),
        DOCS / 'downloads/cartas-camaroes-frases.tsv': C.LETTER_SENTENCES.read_text(encoding='utf-8'),
        DOCS / 'downloads/catecismo-araujo-unidades.tsv': C.tsv_text(C.UNIT_FIELDS, unit_rows),
        DOCS / 'downloads/catecismo-araujo-secoes.tsv': C.SECTIONS.read_text(encoding='utf-8'),
        DOCS / 'downloads/catecismo-araujo-treebank.tsv':
            (C.CATECHISM / 'treebank-links.tsv').read_text(encoding='utf-8'),
    }


def book_of(unit, sections, cache={}):
    if not cache:
        cache.update({s['section']: s['book'] for s in sections})
    return cache[unit['section']]


def dump(data, indent=None):
    return json.dumps(data, ensure_ascii=False, indent=indent, separators=None if indent else (',', ':')) + '\n'


def main():
    files = build()
    stale = [p for p, t in files.items() if not p.exists() or p.read_text(encoding='utf-8') != t]
    if '--check' in sys.argv:
        if stale:
            sys.exit('Desatualizados (rode scripts/build_site.py): ' + ', '.join(p.name for p in stale))
        print('docs/ em dia.')
        return
    for p in stale:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(files[p], encoding='utf-8')
    print(f'{len(stale)} de {len(files)} arquivos regravados')


if __name__ == '__main__':
    main()
