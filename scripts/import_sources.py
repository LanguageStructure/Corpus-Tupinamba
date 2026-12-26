#!/usr/bin/env python3
"""Importação inicial das fontes. Executada uma única vez.

Lê `sources/` e cria os arquivos canônicos `corpus/catecismo-araujo/*.tsv` e
`treebank/tupinamba.conllu`, que a partir daí são editados diretamente. Por isso o script se
recusa a sobrescrevê-los sem `--force`, que apaga toda a revisão feita depois da importação.
"""
import re
import sys

import common as C

SRC_CAT = C.ROOT / 'sources/catecismo-araujo/araujoTest.conllu'
SRC_MAP = C.ROOT / 'sources/catecismo-araujo/sections-map.tsv'
SRC_UD = C.ROOT / 'sources/tudet/tpn_tudet-ud-test.conllu'
LOG = C.ROOT / 'validation/import_log.tsv'

SECTION_NOTES = {
    'l1c02.d1.0': 'O texto parece continuar a confissão geral; conferir na edição.',
    'l6c02.2': 'Repete a seção l6c03.',
    'l6c05': 'A transcrição repete aqui o terceiro mandamento (l6c04); falta transcrever o quarto.',
    'l7c02.2': 'A transcrição traz duas vezes as mesmas vinte unidades.',
    'l7c04.2': 'Repete a primeira unidade dos impedimentos (l7c04.3).',
}
PHON = re.compile('[ɨβŋɲʃʔ]')
OLD = re.compile('[çàâèêîïôùûy]|[cq](?=[aou])|nh')


def spelling(texts):
    """Grafia predominante de uma seção: 'fonologica', 'impressa' (1618) ou 'mista'."""
    t = ' '.join(texts)
    a, b = len(PHON.findall(t)), len(OLD.findall(t))
    if not a:
        return 'impressa'
    return 'fonologica' if b / (a + b) < .2 else 'mista'


def import_catechism(log):
    prefixes = sorted(C.read_tsv(SRC_MAP), key=lambda r: -len(r['source_prefix']))
    raw, cur = [], None
    for i, line in enumerate(SRC_CAT.read_text(encoding='utf-8').split('\n'), 1):
        m = re.match(r'#\s*(sent_id|text_port|text)\s*(?:=\s*(.*))?$', line)
        if m and m[1] == 'sent_id':
            cur = {'id': m[2].strip(), 'line': i, 'texts': [], 'port': '', 'note': ''}
            raw.append(cur)
        elif m and m[1] == 'text':
            cur['texts'].append(m[2].strip())
        elif m:
            cur['port'] = (m[2] or '').strip()
        elif line.startswith('#'):
            cur['note'] = 'A transcrição assinala em seguida um trecho em latim, não transcrito.'
        elif line.strip():
            cur['texts'][-1] += ' ' + line.strip()
            log.append((cur['id'], i, 'linha solta juntada à unidade', line.strip()))

    units, order, count = [], [], {}
    for r in raw:
        sec = next(p for p in prefixes if re.match(re.escape(p['source_prefix']) + r'(?:[_.\d]*)$', r['id']))
        s = sec['section']
        if s not in count:
            count[s] = 0
            order.append(sec)
        texts = [t for t in r['texts'] if t]
        if r['port']:  # texto tupi digitado por engano no campo da tradução
            texts.append(r['port'])
            log.append((r['id'], r['line'], 'texto tupi estava em text_port', r['port']))
        if not texts:
            log.append((r['id'], r['line'], 'unidade vazia omitida', ''))
        if len(r['texts']) > 1:
            log.append((r['id'], r['line'], 'duas linhas de texto sob um sent_id: separadas', ' | '.join(r['texts'])))
        for t in texts:
            count[s] += 1
            sp = C.SPEAKER.match(t)
            day = re.match(r'CTS_[^\W\d]+_(\d+)', r['id'])
            units.append({
                'id': f'araujo.{s}.{count[s]:03d}', 'section': s, 'n': count[s],
                'speaker': re.sub(r'\W', '', sp[1]).upper() if sp else '',
                'text_source': re.sub(r'\s+', ' ', t), 'status': 'fonte',
                'ref': f'dia {int(day[1])}' if s.startswith('cal.') and day else '',
                'note': r['note'], 'source_id': r['id'], 'source_line': r['line']})

    by = {}
    for u in units:
        by.setdefault(u['section'], []).append(u)
    pairs = [(by['l6c02.2'], by['l6c03']), (by['l6c05'], by['l6c04']),
             (by['l7c02.2'][20:], by['l7c02.2'][:20]), (by['l7c04.2'], by['l7c04.3'][:1])]
    for dup, orig in pairs:
        for a, b in zip(dup, orig, strict=True):
            assert C.skeleton(a['text_source']) == C.skeleton(b['text_source']), (a['id'], b['id'])
            a['dup_of'] = b['id']
    sections = []
    for sec in order:
        s = sec['section']
        m = re.match(r'l(\d)c(\d\d)', s)
        sections.append({'section': s, 'title': sec['title'], 'book': m[1] if m else '',
                         'chapter': int(m[2]) or '' if m else '', 'note': SECTION_NOTES.get(s, ''),
                         'spelling': spelling([u['text_source'] for u in by[s]]),
                         'source_prefix': sec['source_prefix']})
    C.write_tsv(C.SECTIONS, C.SECTION_FIELDS, sections)
    C.write_tsv(C.UNITS, C.UNIT_FIELDS, units)
    return len(units), len(sections)


# Referências bibliográficas que a TuDeT guarda dentro das traduções.
REFS = [
    ('teatro', r'\(?\s*(?:Anchieta\s+)?T<?eatro\b.*$'),
    ('poemas', r'\(?\s*(?:Poemas|Peomas)\b.*$'),
    ('camaroes', r'\(?\s*Camar(?:ão|ões)\s+let+ers?\s*\d.*$'),
    ('anchieta-arte', r'\(\s*(?:AA|Anchieta Arte)\b.*$'),
    ('figueira', r'\(\s*Figueira\b.*$'),
    ('araujo', r'\(?\s*(?:Araujo\s*,?\s*)?\b(?:Bo+k\s*\d|Catalogo\b).*$'),
    ('araujo', r'\(?\s*\b\d\s*-?\s*chap\b.*$'),
    ('araujo', r'\b\d-\d+\s*$'),
    ('araujo', r'\b(?:January|February)\s+\d+\s*$'),
]
EDITORIAL = re.compile(r'\*\*|RRR|\((?:fix|why)|add PronType', re.I)


def split_ref(text):
    for source, pat in REFS:
        m = re.search(pat, text, re.I)
        if m:
            return text[:m.start()].strip(' ('), source, m[0].strip()
    return text.strip(), None, ''


def clean_ref(source, ref):
    """Devolve (referência normalizada, nota editorial que vinha junto)."""
    note = ''
    m = EDITORIAL.search(ref)
    if m:
        ref, note = ref[:m.start()], ref[m.start():].strip()
    if source == 'araujo':
        m = re.search(r'(?:Bo+k\s*)?(\d)\s*[-,]?\s*cha\w*\.?\s*(\d+)(?:\s*,\s*(\d+v?))?', ref, re.I)
        if m:
            return f'livro {m[1]}, cap. {m[2]}' + (f', f. {m[3]}' if m[3] else ''), note
        m = re.search(r'(\d)-(\d+)', ref)
        if m:
            return f'livro {m[1]}, cap. 1 ({m[2]})', note
        m = re.search(r'(\d)\s+p\s+(\d+)', ref)
        if m:
            return f'livro {m[1]}, p. {m[2]}', note
        m = re.search(r'(\d*)\s*(January|February)\s*(\d*)', ref, re.I)
        month = {'january': 'janeiro', 'february': 'fevereiro'}[m[2].lower()]
        return f'calendário, {m[1] or m[3]} de {month}', note
    if source == 'camaroes':
        m = re.search(r'(\d+)\s*,\s*(\d+)', ref)
        return f'carta {m[1]}, {m[2]}', note
    nums = re.findall(r'(p\.?\s*)?(\d+(?:-\d+)?v?)', ref)
    if source == 'teatro':
        page = next((n for p, n in nums if p), '')
        verse = next((n for p, n in nums if not p), '')
        if verse and page:
            return f'v. {verse}, p. {page}', note
        return (f'p. {verse}' if verse else ''), note
    return (f'{"f" if source == "anchieta-arte" else "p"}. {nums[0][1]}' if nums else ''), note


def import_treebank(log):
    out, count, prev = [], {}, None
    for s in C.read_conllu(SRC_UD):
        old, notes = s.get('sent_id'), []
        por = [v for k, v in s.meta if k == 'text_por']
        eng = [v for k, v in s.meta if k == 'text_eng']
        if len(por) > 1:
            if not eng:  # a primeira linha é, na verdade, a tradução inglesa
                eng, por = por[:1], por[1:]
                log.append((old, s.line, 'text_por repetido: a primeira linha era text_eng', eng[0]))
            else:
                por = [' '.join(filter(None, por))]
        stray = [k for k, v in s.meta if v is None]
        texts, source, ref = {}, None, ''
        for lang, val in (('por', ' '.join(por)), ('eng', ' '.join(eng)), ('_', ' '.join(stray))):
            body, src, r = split_ref(val)
            if src and not source:
                source, ref = src, r
            texts[lang] = re.sub(r'\s+', ' ', body)
        if old == '43456':  # tradução inglesa no campo da portuguesa
            texts['eng'], texts['por'] = texts['por'], ''
            log.append((old, s.line, 'text_por continha a tradução inglesa: movida', texts['eng']))
        inferred = source is None
        if inferred:
            source, ref = prev, ''
            log.append((old, s.line, 'fonte não indicada: suposta a da sentença anterior', source))
        else:
            prev = source
            ref, n = clean_ref(source, ref)
            if n:
                notes.append(n)
        for lang in ('eng', 'por'):
            t = texts[lang]
            m = EDITORIAL.search(t)
            if m:
                notes.append(m[0] + t[m.end():])
                t = texts[lang] = t[:m.start()].strip()
            fixed = re.sub(r'(?<=[a-z])S(?=[a-z])', 's', t.replace('ŋ', 'ng'))
            fixed = fixed.replace('crossong', 'crossing').replace('brong ', 'bring ')
            if fixed != t:
                log.append((old, s.line, f'text_{lang}: ŋ/S de substituição automática corrigidos', t))
                texts[lang] = fixed
        count[source] = count.get(source, 0) + 1
        meta = [('sent_id', f'{source}-{count[source]:04d}'), ('text', s.get('text')),
                ('text_por', texts['por']), ('text_eng', texts['eng']), ('source', source)]
        if ref:
            meta.append(('source_ref', ref))
        if inferred:
            meta.append(('source_inferred', 'yes'))
        notes = [re.sub(r'^RRR+\s*', '', n.strip(' *')) for n in notes]
        meta += [('tudet_id', old), ('status', 'fonte')] + [('note', n) for n in notes]
        out.append(C.Sentence(meta, s.rows))
    C.write_conllu(C.TREEBANK, out)
    return count


def main():
    if not (C.ROOT / 'sources').is_dir():
        sys.exit('sources/ não encontrado')
    if '--force' not in sys.argv and (C.UNITS.exists() or C.TREEBANK.exists()):
        sys.exit('Os arquivos canônicos já existem. Use --force somente para refazer a importação do zero.')
    log = []
    print('catecismo: %d unidades, %d seções' % import_catechism(log))
    print('treebank:', import_treebank(log))
    C.write_tsv(LOG, ['source_id', 'line', 'action', 'content'],
                [dict(zip(('source_id', 'line', 'action', 'content'), r)) for r in log])
    print(f'{len(log)} intervenções registradas em {LOG.relative_to(C.ROOT)}')


if __name__ == '__main__':
    main()
