#!/usr/bin/env python3
"""Recebe textos na ortografia do livro e os grava em `corpus/catecismo-araujo/units.tsv`.

Entrada: um TSV com as colunas `id`, `text_book` e, opcionalmente, `status` (`automatico`, o padrão,
ou `revisado`) e `note`. Unidades já revisadas à mão só mudam com `--overwrite-reviewed`.
O texto da fonte (`text_source`) nunca é alterado.
"""
import argparse
import sys
from pathlib import Path

import common as C


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('tsv', type=Path)
    ap.add_argument('--overwrite-reviewed', action='store_true')
    args = ap.parse_args()
    units = C.read_tsv(C.UNITS)
    by_id = {u['id']: u for u in units}
    changed = skipped = 0
    for n, row in enumerate(C.read_tsv(args.tsv), 2):
        status = row.get('status') or 'automatico'
        if row['id'] not in by_id:
            sys.exit(f'linha {n}: unidade desconhecida {row["id"]!r}; nada foi gravado')
        if status not in ('automatico', 'revisado') or not row['text_book'].strip():
            sys.exit(f'linha {n}: status ou texto inválido; nada foi gravado')
        u = by_id[row['id']]
        if u['status'] == 'revisado' and not args.overwrite_reviewed:
            skipped += 1
            continue
        u.update(text_book=row['text_book'].strip(), status=status)
        if row.get('note'):
            u['note'] = row['note']
        changed += 1
    C.write_tsv(C.UNITS, C.UNIT_FIELDS, units)
    print(f'{changed} unidades atualizadas, {skipped} já revisadas mantidas')


if __name__ == '__main__':
    main()
