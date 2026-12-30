"""Estatísticas do corpus para `docs/estatisticas.html`, calculadas a partir dos arquivos CoNLL-U.

Cada frase conta uma só vez: as frases da treebank que têm par no catecismo, nos poemas ou nas cartas inteiras não
entram de novo na conta dos textos. As cartas contam pelo texto, porque só parte delas tem árvore. A anotação feita à mão (treebank) e a proposta por programa são contadas à parte.
"""
import re
from collections import Counter, defaultdict
from math import log2

import common as C

TOP_FORMS, TOP_NGRAMS = 150, 100
# Coleções na ordem do site. As artes de gramática ficam juntas: a de Figueira tem uma só frase.
COLLECTIONS = {
    'araujo': 'Araújo, Catecismo', 'poemas': 'Anchieta, Poemas', 'teatro': 'Anchieta, Teatro',
    'camaroes': 'Cartas dos Camarões', 'gramaticas': 'Exemplos das gramáticas',
}
COLLECTION_OF = {'anchieta-arte': 'gramaticas', 'figueira': 'gramaticas'}
WORD = re.compile(r'[^\W\d_]+(?:[\u0303\-][^\W\d_]*)*')
JOIN = re.compile(r'(?:^|\|)Join=([^|]+)')


def tokens(sentence):
    """Palavras gráficas, em minúsculas, sem pontuação nem algarismos.

    Um pedaço separado por erro na transcrição (`goeswith`) volta a se juntar à palavra de que faz parte.
    """
    out = []
    for r in sentence.surface():
        if r[3] == 'PUNCT' or not any(c.isalpha() for c in r[1]):
            continue
        if r[7] == 'goeswith' and out:
            out[-1][1] += r[1].lower()
        else:
            joined = JOIN.search(r[9])
            out.append([joined and joined[1].lower(), r[1].lower()])
    return [joined or pieces for joined, pieces in out]


def diversity(forms):
    """Palavras, formas distintas, formas de uma só ocorrência, razão formas/palavras e entropia de Shannon."""
    n, v = sum(forms.values()), len(forms)
    h = -sum(f / n * log2(f / n) for f in forms.values()) if n else 0
    return {'n': n, 'v': v, 'hapax': sum(f == 1 for f in forms.values()), 'ttr': round(v / n, 4) if n else 0,
            'h': round(abs(h), 3), 'hn': round(abs(h) / log2(v), 3) if v > 1 else 0}


def ranking(counter, limit=None):
    return [list(x) for x in sorted(counter.items(), key=lambda x: (-x[1], x[0]))[:limit]]


def lexical(sentences):
    """Números de um recorte: as listas mais frequentes e a diversidade lexical."""
    forms, grams = Counter(), {2: Counter(), 3: Counter()}
    for ts in sentences:
        forms.update(ts)
        for n, counter in grams.items():
            counter.update(' '.join(ts[i:i + n]) for i in range(len(ts) - n + 1))
    return {'sentences': len(sentences), **diversity(forms), 'forms': ranking(forms, TOP_FORMS),
            'bigrams': ranking(grams[2], TOP_NGRAMS), 'trigrams': ranking(grams[3], TOP_NGRAMS)}


def annotation(sentences):
    """Quanto está preenchido em cada coluna e a distribuição de classes, relações e traços."""
    rows = [r for s in sentences for r in s.words if r[3] != 'PUNCT']
    filled = {name: sum(r[i] != '_' for r in rows) for name, i in
              (('lemma', 2), ('upos', 3), ('feats', 5), ('head', 6), ('deprel', 7))}
    return {'sentences': len(sentences), 'words': len(rows), 'filled': filled,
            'upos': ranking(Counter(r[3] for r in rows)), 'deprel': ranking(Counter(r[7] for r in rows)),
            'feats': ranking(Counter(f for r in rows for f in r[5].split('|') if f != '_'))}


def build(treebank, catechism, poems, in_whole, sections, poem_rows, letters, grammar):
    """`treebank` já vem na ortografia do livro; `in_whole` são as suas frases que estão nos textos inteiros."""
    section_of = {s['section']: s['title'] for s in sections}
    poem_title = {p['poem']: p['title'] for p in poem_rows}
    pieces = []  # (coleção, id do texto, título, estado do texto, origem da análise, frase)
    for s in catechism:
        section = s.get('sent_id').removeprefix('araujo.').rsplit('.', 1)[0]
        pieces.append(('araujo', f'araujo.{section}', section_of[section], s.get('text_status'), s.get('annotation'), s))
    for s in poems:
        poem = s.get('sent_id').split('.')[1]
        pieces.append(('poemas', f'poemas.{poem}', poem_title[poem], s.get('text_status'), s.get('annotation'), s))
    for s in treebank:
        if s.get('sent_id') not in in_whole:
            src = s.get('source')
            title = 'Frases da treebank sem par na transcrição' if src == 'araujo' else C.TREEBANK_SOURCES[src][0]
            pieces.append((COLLECTION_OF.get(src, src), f'tb-{src}', title, s.get('status'), 'treebank', s))

    by_collection, by_text = defaultdict(list), {}
    states, origins, analysis = defaultdict(Counter), defaultdict(Counter), defaultdict(Counter)
    for collection, text, title, status, origin, s in pieces:
        ts = tokens(s)
        by_collection[collection].append(ts)
        by_text.setdefault(text, (title, collection, []))[2].append(ts)
        states[collection][status] += 1
        origins[collection][origin] += 1
        analysis[collection][C.state(s)] += 1
    for section in letters['sections']:
        for u in section['units']:
            ts = [w.lower() for w in WORD.findall(u['b'])]
            by_collection['camaroes'].append(ts)
            by_text.setdefault(section['id'], (section['title'], 'camaroes', []))[2].append(ts)
            states['camaroes'][u['st']] += 1
            origins['camaroes']['treebank'] += 'ud' in u
            analysis['camaroes'][u.get('tree', 'sem')] += 1

    scopes = {'todos': lexical([ts for x in by_collection.values() for ts in x])}
    scopes.update((k, lexical(by_collection[k])) for k in COLLECTIONS if by_collection[k])
    scopes['treebank'] = lexical([tokens(s) for s in treebank])
    automatic = [s for s in [*catechism, *poems] if s.get('annotation') == 'automatico']
    reviewed = [s for s in [*catechism, *poems] if s.get('annotation') == 'revisado']
    counts = [{'id': k, 'title': COLLECTIONS[k], 'sentences': (n := sum(analysis[k].values())), 'annotated': n - analysis[k]['sem'],
               **{x: analysis[k][x] for x in C.STATES}} for k in COLLECTIONS if k in by_collection]
    progress = {'words': scopes['todos']['n'], 'types': scopes['todos']['v'], 'by_text': counts, 'grammar': grammar,
                **{x: sum(c[x] for c in counts) for x in ('sentences', 'annotated', *C.STATES)}}
    return {
        'progress': progress,
        'collections': [{'id': k, 'title': COLLECTIONS[k], 'status': {x: states[k][x] for x in C.STATUSES},
                         'annotation': {x: origins[k][x] for x in C.ANNOTATIONS}} for k in COLLECTIONS if k in by_collection],
        'scopes': scopes,
        'texts': [{'id': k, 'title': title, 'collection': c, 'sentences': len(x),
                   **diversity(Counter(t for ts in x for t in ts))} for k, (title, c, x) in by_text.items()],
        'annotation': {'manual': annotation([*treebank, *reviewed]), 'automatic': annotation(automatic)},
        'reviewed': len(reviewed), 'read': sum(s.get('syntax') == 'lida' for s in automatic),
    }
