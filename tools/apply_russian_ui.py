#!/usr/bin/env python3
"""Patch hard-coded UI labels to single-byte CP1251 for the PSP bitmap font."""
from pathlib import Path
import re
import sys

translations = {
    'PRESS ANY BUTTON': 'НАЖМИТЕ КНОПКУ',
    'STAGE': 'ЭТАП',
    'VEHICLE': 'МАШИНА',
    'TUNE': 'ТЮНИНГ',
    'EQUIPPED': 'ВЫБРАНО',
    'LOCKED': 'ЗАКРЫТО',
    'MAX': 'МАКС',
    'START': 'СТАРТ',
    'PAUSED': 'ПАУЗА',
    'RESUME': 'ДАЛЕЕ',
    'RESTART': 'ЗАНОВО',
    'GARAGE': 'ГАРАЖ',
    'MUSIC': 'МУЗЫКА',
    'SFX': 'ЗВУК',
    'DRIVER DOWN': 'ВОДИТЕЛЬ УПАЛ',
    'OUT OF FUEL': 'НЕТ БЕНЗИНА',
    'DISTANCE': 'ПУТЬ',
    'COINS COLLECTED': 'МОНЕТЫ',
    'STUNT BONUS': 'ТРЮКИ',
    'DISTANCE BONUS': 'ЗА ПУТЬ',
    'TOTAL EARNED': 'ИТОГО',
    'RETRY': 'ПОВТОР',
    'FUEL': 'ТОПЛИВО',
    'AIR CTRL': 'ВОЗДУХ',
    'DOWNFORCE': 'ПРИЖИМ',
    'STABILITY': 'СТАБИЛЬН.',
    'BOOST': 'БУСТ',
    'SPECIAL': 'ОСОБОЕ',
    'ENGINE': 'ДВИГАТЕЛЬ',
    'SUSPENSION': 'ПОДВЕСКА',
    'TIRES': 'ШИНЫ',
}

def literal(value: str) -> str:
    return '"' + ''.join('\\x%02X' % b for b in value.encode('cp1251')) + '"'

root = Path(sys.argv[1])
counts = {}
for rel in ('src/core/Game.h', 'src/core/Game.cpp'):
    path = root / rel
    text = path.read_text(encoding='utf-8')
    for english, russian in translations.items():
        old = '"' + english + '"'
        n = text.count(old)
        if n:
            text = text.replace(old, literal(russian))
            counts[english] = counts.get(english, 0) + n
    path.write_text(text, encoding='utf-8')

missing = [s for s in translations if s not in counts]
print('Translated UI literals:', sum(counts.values()))
if missing:
    raise SystemExit('Expected UI labels were not found: ' + ', '.join(missing))

font = root / 'assets/fonts/gamefont.fnt'
if font.exists():
    ids = {int(x) for x in re.findall(r'char id=(\\d+)', font.read_text(encoding='latin1'))}
    absent = sorted({b for value in translations.values() for b in value.encode('cp1251') if b >= 128 and b not in ids})
    if absent:
        raise SystemExit('Font lacks CP1251 glyph IDs: ' + ','.join(map(str, absent)))
