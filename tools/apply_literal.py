"""Put the literal translations into glenmore/index.html and make glosses literal."""
import re, sys, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
html_p = root / "glenmore" / "index.html"
raw_p = root / "tools" / "raw_literal.txt"
html = html_p.read_text(encoding="utf-8")
raw = raw_p.read_text(encoding="utf-8").strip("\n")

start = html.index("const RAW = String.raw`\n") + len("const RAW = String.raw`\n")
end = html.index("\n`;", start)
old = html[start:end]

# safety: English side must be identical, line for line
def en_lines(t):
    return [l.split("||")[0].strip() for l in t.split("\n")]
if en_lines(old) != en_lines(raw):
    for a, b in zip(en_lines(old), en_lines(raw)):
        if a != b:
            print("MISMATCH:\n", a, "\n", b)
            break
    sys.exit("English text differs, not applying")
html = html[:start] + raw + html[end:]

gloss_fix = {
    "catch your death": "поймать свою смерть (= сильно простудиться)",
    "household": "домочадцы (все, кто живёт в доме)",
    "owed": "был должен",
    "went silent": "стала тихой (= затихла)",
    "went white": "стал белым (= побледнел)",
    "lied": "солгал",
    "screaming": "кричал",
    "pushed past": "протолкнулся мимо",
    "notice": "замечаете",
    "argued": "поспорили",
    "cut me out": "вырезать меня (= исключить из завещания)",
    "rather than": "скорее, чем",
    "paid back": "заплачено обратно (= возвращено)",
    "wonder": "задаваться вопросом",
    "covered": "закрыл",
    "gardaí": "Гарда (ирландская полиция)",
    "i'll believe it when i see it": "я поверю этому, когда я увижу это",
    "anyway": "всё равно",
    "to lose": "(чтобы) потерять",
    "to hide": "(чтобы) скрывать",
    "immediately": "немедленно",
    "handsome": "красивый (о мужчине)",
    "in turn": "по очереди",
    "bent down": "наклонился вниз",
    "trust": "доверять",
    "drawer": "ящик (стола)",
}
for k, v in gloss_fix.items():
    pat = re.compile(r'("' + re.escape(k) + r'":")[^"]*(")')
    html, n = pat.subn(lambda m: m.group(1) + v + m.group(2), html, count=1)
    if n != 1:
        sys.exit("gloss key not found: " + k)

html = html.replace("(женский и мужской голоса)", "(английский — женский голос, русский перевод — мужской)")
html = html.replace("Нажмите на предложение — появится перевод.", "Нажмите на предложение — появится дословный перевод.")
html_p.write_text(html, encoding="utf-8")
print("ok")
