# (c) 2025-2026 Kevin G. Schlosser

"""Put ``round_terminal`` (and the missing ``blade_size``) of the TE terminals into ``TE/terminals.json`` without regenerating it.

``scrapers/te/convert.py`` writes only what the current raw download holds, while ``TE/terminals.json`` also holds the corrections
of earlier runs, so the file cannot simply be replaced. After ``te_tables.round_contact`` learned what makes a terminal round, run
``convert.py --raw RAW --out SOME_FOLDER`` and then::

    python scripts/round_terminals_from_te.py SOME_FOLDER/terminals.json

A terminal is round (user, 2026-11-18) when TE gives it a ``Mating Pin Diameter`` (or ``Contact Diameter``), a ``Round`` contact
shape or a ``Size NN`` contact size. ``blade_size`` is ALWAYS a measurement in mm (the pin diameter of a round part, the tab width
of a blade), never the size number: a part that only has a ``Size NN`` gets the diameter of that size when TE's own parts agree on
it (see ``te_tables._CONTACT_SIZE_MM``).

Rows are matched on part number and description. For every row:

* ``round_terminal`` is set from the converted file (the key is added to every row, right after ``sealing``);
* ``blade_size`` is set only when it is 0.0 in ``TE/terminals.json``; a value that is already there is never overwritten;
* a row whose ``blade_size`` is already set to a DIFFERENT value than the converted one (it states both a tab width and a pin
  diameter) is left exactly as it is and listed, for the user to decide.

Idempotent. The file's layout is kept exactly (4 spaces, CRLF, escaped non ASCII).
"""

import json
import os
import re
import sys

TARGET = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'TE', 'terminals.json')


def with_round_terminal(row: dict, value: int) -> dict:
    """The row with ``round_terminal`` right after ``sealing`` (the order of ``common.DEFAULTS``)."""
    result = {}

    for key, item in row.items():
        if key == 'round_terminal':
            continue

        result[key] = item

        if key == 'sealing':
            result['round_terminal'] = value

    if 'round_terminal' not in result:
        result['round_terminal'] = value

    return result


def main(converted: str) -> None:
    with open(TARGET, encoding='utf8', newline='') as f:
        rows = json.loads(f.read())

    with open(converted, encoding='utf8') as f:
        fresh = {(r['part_number'], r['description']): r for r in json.load(f)}

    matched = 0
    round_count = 0
    blade_filled = 0
    conflicts = []
    output = []

    for row in rows:
        new = fresh.get((row['part_number'], row['description']))

        if new is None:
            output.append(with_round_terminal(row, row.get('round_terminal', 0)))
            continue

        matched += 1
        old_blade = row.get('blade_size', 0.0)

        if old_blade and new['blade_size'] and old_blade != new['blade_size']:
            conflicts.append((row['mfg'], row['part_number'], old_blade, new['blade_size'], new['round_terminal']))
            output.append(with_round_terminal(row, row.get('round_terminal', 0)))
            continue

        output.append(with_round_terminal(row, new['round_terminal']))
        round_count += new['round_terminal']

        if not old_blade and new['blade_size']:
            output[-1]['blade_size'] = new['blade_size']
            blade_filled += 1

    inch_fixed = 0

    for row in output:
        blade = row.get('blade_size', 0.0)

        # TE labels the inch value of some AMP contacts "mm" ('.03 mm' on a Size 22 pin, 0.76 mm in fact); a round contact of a
        # listed size cannot have a pin thinner than 0.3 mm
        if row['round_terminal'] and 0 < blade < 0.3 and re.search(r'\bSize \d+\b', row['description']):
            row['blade_size'] = round(blade * 25.4, 2)
            inch_fixed += 1

    text = json.dumps(output, indent=4, ensure_ascii=True).replace('\n', '\r\n') + '\r\n'

    with open(TARGET, 'w', encoding='utf8', newline='') as f:
        f.write(text)

    print(f'{len(rows)} rows, {matched} found in the converted file, {round_count} of them round, '
          f'{blade_filled} blade sizes filled, {inch_fixed} inch values converted to mm in {TARGET}')

    if conflicts:
        print(f'{len(conflicts)} rows left as they were (blade_size already set to another value than the converted one):')

        for mfg, part_number, old_blade, new_blade, is_round in conflicts:
            print(f'    {mfg} {part_number}: file {old_blade}, converted {new_blade} (round {is_round})')


if __name__ == '__main__':
    main(sys.argv[1])
