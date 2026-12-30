#!/usr/bin/env python3
"""Prepara o arquivo do próximo release da UD_Tupinamba-TuDeT em `treebank/ud/`.

Entram a treebank anotada à mão, na ortografia do livro, e as frases do catecismo, dos poemas e das cartas com
`annotation = revisado`. As árvores automáticas que já passaram pela segunda leitura ficam em `not-to-release/`, porque o
UD não aceita classe e relação só automáticas; cada uma passa ao arquivo do release quando for revisada. Nada é enviado ao UD: o arquivo é copiado para lá
quando o autor pedir. Um traço que ainda não está em `regras/tracos_ud.tsv`, isto é, registrado no UD, fica fora do
arquivo e volta sozinho quando entrar na tabela.

    python scripts/ud_release.py            grava o arquivo
    python scripts/ud_release.py --check    falha se ele estiver desatualizado
"""
import re
import sys

import common as C

OUT = C.ROOT / 'treebank' / 'ud' / 'tpn_tudet-ud-test.conllu'
PENDING = OUT.parent / 'not-to-release' / 'catecismo-automatico.conllu'
KEEP = ('text_por', 'text_por_status', 'text_eng', 'source', 'source_ref')
MARKS = ('Auto=', 'Gloss=', 'Orth=', 'Conf=')
REGISTERED = {(r['feature'], r['upos'], v) for r in C.read_tsv(C.ROOT / 'treebank/regras/tracos_ud.tsv')
              for v in r['values'].split()}
GLOSS = re.compile(r'gloss_\w+=(.+)')


def misc(value):
    """Só pares `Nome=valor`. As glosas soltas da TuDeT passam a `Gloss=`, e as marcas internas do corpus saem."""
    out = []
    for item in value.split('|'):
        if m := GLOSS.fullmatch(item):
            out.append(f'Gloss={m[1]}')
        elif item.startswith(MARKS):
            out.append(item)
    return out


def unregistered(feat, upos):
    if feat == 'Typo=Yes':  # o validador o exige nas palavras partidas
        return False
    name, value = feat.split('=')
    return any((name, upos, v) not in REGISTERED for v in value.split(','))


def release(sentence):
    """A sentença com o `sent_id` do UD, a pontuação junto da palavra e só os comentários que servem fora do corpus."""
    s = C.Sentence(rows=[list(r) for r in sentence.rows])
    for r in s.rows:
        feats = [f for f in r[5].split('|') if f == '_' or not unregistered(f, r[3])]
        r[5] = '|'.join(feats) or '_'
        r[9] = '|'.join(misc(r[9])) or '_'
    surface = s.surface()
    for r, following in zip(surface, surface[1:]):
        opening = r[1] in '([“‘'
        if opening or (following[3] == 'PUNCT' and following[1] not in '([“‘'):
            r[9] = 'SpaceAfter=No' if r[9] == '_' else f'{r[9]}|SpaceAfter=No'
    text = ''.join(r[1] + ('' if 'SpaceAfter=No' in r[9] else ' ') for r in surface).strip()
    sid = sentence.get('sent_id')
    s.meta = [('sent_id', sentence.get('tudet_id') or sid), ('text', text)]
    if sentence.get('tudet_id'):
        s.meta.append(('corpus_id', sid))
    s.meta += [(k, sentence.get(k)) for k in KEEP if sentence.get(k)]
    if not sentence.get('source'):
        s.meta.append(('source', sid.split('.')[0]))
    if sentence.get('annotation') == 'automatico':
        s.meta.append(('annotation', 'automatico'))
    return s


def build():
    treebank = C.read_conllu(C.ROOT / 'docs/downloads/tupinamba.conllu')
    reviewed = [s for p in (C.CATECHISM_TREES, C.POEM_TREES, C.LETTER_TREES) for s in C.read_conllu(p) if s.get('annotation') == 'revisado']
    # Uma unidade ligada à treebank repete um pedaço de uma frase que já está no release.
    pending = [s for s in C.read_conllu(C.CATECHISM_TREES)
               if s.get('annotation') == 'automatico' and s.get('syntax') == 'lida' and not s.get('treebank_id')]
    files = {OUT: [release(s) for s in [*treebank, *reviewed]], PENDING: [release(s) for s in pending]}
    ids = [s.get('sent_id') for out in files.values() for s in out]
    assert len(ids) == len(set(ids)), 'sent_id repetido'
    return files


def main():
    for path, out in build().items():
        name = path.relative_to(C.ROOT)
        if '--check' not in sys.argv:
            C.write_conllu(path, out)
            print(f'{len(out)} sentenças, {sum(len(s.words) for s in out)} palavras em {name}')
        elif not path.exists() or path.read_text(encoding='utf-8') != '\n'.join(map(str, out)) + '\n':
            sys.exit(f'{name} está desatualizado: rode python scripts/ud_release.py')


if __name__ == '__main__':
    main()
