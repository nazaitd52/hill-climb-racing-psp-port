from pathlib import Path

p = Path("src/core/Game.h")
s = p.read_text(encoding="utf-8")
replacements = {
    'const char* tabNames[3] = { "STAGE", "VEHICLE", "TUNE" };':
        'const char* tabNames[3] = { "КАРТА", "МАШИНА", "УЛУЧШЕНИЯ" };',
    '"BEST %dm"': '"РЕКОРД %dм"',
    '"EQUIPPED"': '"УСТАНОВЛЕНО"',
    '"LVL %d/%d"': '"УР. %d/%d"',
    '"LOCKED"': '"ЗАКРЫТО"',
    '"MAX"': '"МАКС."',
    '"START"': '"СТАРТ"',
    '"UNLOCK %d"': '"ОТКРЫТЬ %d"',
    '"TUNE"': '"УЛУЧШИТЬ"',
    '"PAUSED"': '"ПАУЗА"',
    '{ "RESUME", "RESTART", "GARAGE" }': '{ "ПРОДОЛЖИТЬ", "ЗАНОВО", "ГАРАЖ" }',
    '{ "MUSIC", "SFX" }': '{ "МУЗЫКА", "ЗВУКИ" }',
    '"DRIVER DOWN"': '"ВОДИТЕЛЬ ВЫБЫЛ"',
    '"OUT OF FUEL"': '"НЕТ ТОПЛИВА"',
    '"NEW RECORD!"': '"НОВЫЙ РЕКОРД!"',
    '"DISTANCE"': '"ДИСТАНЦИЯ"',
    '{ "COINS COLLECTED", "STUNT BONUS", "DISTANCE BONUS" }':
        '{ "СОБРАНО МОНЕТ", "ТРЮКИ", "ЗА ДИСТАНЦИЮ" }',
    '"TOTAL EARNED"': '"ВСЕГО ЗАРАБОТАНО"',
    '"RETRY"': '"ПОВТОРИТЬ"',
    '"PRESS ANY BUTTON"': '"НАЖМИ КНОПКУ"',
}
for old, new in replacements.items():
    if old not in s:
        print("UI text not found (may be absent):", old)
    else:
        s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
print("Russian garage/pause/results labels patched")
