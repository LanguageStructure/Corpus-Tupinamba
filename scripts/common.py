"""Leitura e escrita dos arquivos canônicos (somente biblioteca padrão)."""
import csv
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CATECHISM = ROOT / 'corpus' / 'catecismo-araujo'
UNITS = CATECHISM / 'units.tsv'
SECTIONS = CATECHISM / 'sections.tsv'
TREEBANK = ROOT / 'treebank' / 'tupinamba.conllu'
CATECHISM_TREES = ROOT / 'treebank' / 'catecismo.conllu'      # o catecismo inteiro, pré-anotado
POEMS = ROOT / 'corpus' / 'poemas-anchieta'
VERSES = POEMS / 'verses.tsv'
POEM_LINKS = POEMS / 'treebank-links.tsv'
POEM_TREES = ROOT / 'treebank' / 'poemas.conllu'               # os poemas inteiros, pré-anotados
LETTERS = ROOT / 'corpus' / 'cartas-camaroes'
LETTER_LINES = LETTERS / 'lines.tsv'
LETTER_SENTENCES = LETTERS / 'sentences.tsv'
LETTER_TREES = ROOT / 'treebank' / 'cartas.conllu'              # as cartas inteiras, pré-anotadas
GRAMMAR = ROOT / 'corpus' / 'gramatica-gerardi'
GRAMMAR_TREES = ROOT / 'treebank' / 'gramatica.conllu'          # os exemplos glosados da gramática

GLOSSARY = ROOT / 'treebank' / 'glossario.tsv'                 # glosa de cada lema, em português
DICTIONARY = ROOT / 'dicionario' / 'verbetes.tsv'               # o dicionário tirado da gramática

UNIT_FIELDS = ['id', 'section', 'n', 'speaker', 'text_source', 'text_book', 'status',
               'text_por', 'text_eng', 'ref', 'dup_of', 'note', 'source_id', 'source_line']
SECTION_FIELDS = ['section', 'title', 'book', 'chapter', 'spelling', 'note', 'source_prefix']

# Estados da conversão para a ortografia do livro (coluna `status` e comentário `# status`).
STATUSES = ('fonte', 'automatico', 'revisado')
# Origem da árvore em catecismo.conllu: regras, cópia da treebank ou conferida por uma pessoa.
ANNOTATIONS = ('automatico', 'treebank', 'revisado')

TREEBANK_SOURCES = {
    'araujo': ('Araújo, Catecismo na língua brasílica (1618)', 'catecismo'),
    'teatro': ('Anchieta, Teatro', 'teatro'),
    'poemas': ('Anchieta, Poemas', 'poemas'),
    'camaroes': ('Cartas dos Camarões (1645)', 'cartas'),
    'anchieta-arte': ('Anchieta, Arte de gramática', 'gramatica'),
    'figueira': ('Figueira, Arte da língua brasílica', 'gramatica'),
}


def read_tsv(path):
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE))


def tsv_text(fields, rows):
    clean = [[re.sub(r'[\t\r\n]+', ' ', str(r.get(k) or '')) for k in fields] for r in rows]
    return ''.join('\t'.join(r) + '\n' for r in [fields, *clean])


def write_tsv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(tsv_text(fields, rows), encoding='utf-8')


class Sentence:
    """Uma sentença CoNLL-U: `meta` é uma lista de pares (chave, valor); `rows`, de 10 campos."""

    def __init__(self, meta=None, rows=None, line=0):
        self.meta, self.rows, self.line = meta or [], rows or [], line

    def get(self, key, default=''):
        return next((v for k, v in self.meta if k == key), default)

    @property
    def words(self):
        return [r for r in self.rows if r[0].isdigit()]

    def surface(self):
        """Formas de superfície: as palavras de um token múltiplo contam uma só vez."""
        out, skip = [], 0
        for r in self.rows:
            if '-' in r[0]:
                out.append(r)
                skip = int(r[0].split('-')[1])
            elif r[0].isdigit() and int(r[0]) > skip:
                out.append(r)
        return out

    def __str__(self):
        head = [f'# {k} = {v}'.rstrip() if v is not None else f'# {k}' for k, v in self.meta]
        return '\n'.join(head + ['\t'.join(r) for r in self.rows]) + '\n'


def read_conllu(path):
    out, meta, rows, start = [], [], [], 1
    with open(path, encoding='utf-8') as f:
        for i, line in enumerate(f, 1):
            line = line.rstrip('\n')
            if not line.strip():
                if meta or rows:
                    out.append(Sentence(meta, rows, start))
                meta, rows, start = [], [], i + 1
            elif line.startswith('#'):
                m = re.match(r'#\s*([\w\[\]-]+)\s*=\s*(.*)', line)
                meta.append((m[1], m[2].strip()) if m else (line[1:].strip(), None))
            else:
                rows.append(line.split('\t'))
    if meta or rows:
        out.append(Sentence(meta, rows, start))
    return out


def write_conllu(path, sentences):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(map(str, sentences)) + '\n', encoding='utf-8')


SPEAKER = re.compile(r'^\s*(?:\d+\s*\.\s*)?(P\s*\.\s*N|Sac|[MDPRp])\s*\.\s*')


def strip_speaker(text):
    return SPEAKER.sub('', text, count=1)


def skeleton(text):
    """Reduz um texto a um esqueleto comum às grafias de 1618 e à fonológica.

    Serve apenas para comparar e buscar; nunca é gravado como texto do corpus.
    """
    s = unicodedata.normalize('NFD', text.lower())
    s = ''.join(c for c in s if not unicodedata.combining(c) or c == '\u0327')
    s = unicodedata.normalize('NFC', s)
    for a, b in (('ſ', 's'), ('ç', 's'), ('ʃ', 's'), ('x', 's'), ('z', 's'), ('ɲ', 'n'), ('nh', 'n'),
                 ('ŋ', 'n'), ('ng', 'n'), ('β', 'b'), ('v', 'b'), ('mb', 'm'), ('nd', 'n'), ('ig', 'i'),
                 ('ɨ', 'i'), ('y', 'i'), ('j', 'i'), ('qu', 'k'), ('gu', 'u'), ('go', 'u'), ('w', 'u'), ('ʷ', 'u'), ('ʲ', 'i'),
                 ('ph', 'p')):
        s = s.replace(a, b)
    s = re.sub(r'c(?=[ei])', 's', s).replace('c', 'k').replace('o', 'u')
    s = re.sub(r'[^a-z]', '', s)
    return re.sub(r'(.)\1+', r'\1', s)


def state(sentence):
    """Estado da análise de uma frase, como na camada gold e silver do Corpus Bororo.

    `revisada`: feita ou conferida à mão, sem valor proposto por programa; `parcial`: feita à mão, com algum valor ainda
    por conferir (`Auto=` no MISC); `automatica`: proposta por programa. A treebank original não tem `# annotation`.
    """
    if sentence.get('annotation', 'treebank') == 'automatico':
        return 'automatica'
    return 'parcial' if any('Auto=' in r[9] for r in sentence.words) else 'revisada'


STATES = ('revisada', 'parcial', 'automatica')
