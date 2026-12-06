"""Regenerate Glenmore audio packs with Microsoft neural voices (edge-tts).

English: en-GB-SoniaNeural (female, British). Russian: ru-RU-SvetlanaNeural (female).
Output: glenmore/a/c{i}.json = {t, e[], r[]} (base64 mp3), glenmore/a/g.json = [word mp3...].
Usage: python tools/make_audio.py [--test]
"""
import asyncio, base64, json, pathlib, re, sys
import edge_tts

ROOT = pathlib.Path(__file__).resolve().parent.parent
BOOK = ROOT / "glenmore"
EN_VOICE, RU_VOICE = "en-GB-SoniaNeural", "ru-RU-SvetlanaNeural"
EN_RATE, RU_RATE = "-8%", "+0%"

# what the voice says instead of what is printed (pronunciation fixes)
EN_SAY = [
    (r"\bMr Moore read them aloud\b", "Mr Moore red them aloud"),  # past tense: "red", not "reed"
    (r"\b1934\b", "nineteen thirty-four"),
    (r"\b1931\b", "nineteen thirty-one"),
    (r"Gardaí", "Gardee"),
    (r"\bM\. L\.", "Em, El,"),
]
RU_SAY = [
    (r"\(= ", "(то есть "),
    (r"М\. Л\.", "Эм, Эл,"),
    (r"1934 года", "тысяча девятьсот тридцать четвёртого года"),
    (r"\b1931\b", "тысяча девятьсот тридцать первый"),
]

def say(text, rules):
    for a, b in rules:
        text = re.sub(a, b, text)
    return text

def parse():
    html = (BOOK / "index.html").read_text(encoding="utf-8")
    raw = html.split("const RAW = String.raw`\n", 1)[1].split("\n`;", 1)[0]
    chapters = []
    for line in raw.strip().split("\n"):
        line = line.strip()
        if line.startswith("# "):
            en, ru = [s.strip() for s in line[2:].split("||")]
            chapters.append({"en": en, "ru": ru, "s": []})
        elif line:
            en, ru = [s.strip() for s in line.split("||")]
            chapters[-1]["s"].append((en, ru))
    gloss_src = html.split("const GLOSS = {", 1)[1].split("};", 1)[0]
    keys = re.findall(r'"([^"]+)":"', gloss_src)
    return chapters, keys

sem = asyncio.Semaphore(2)
CACHE = ROOT / "tools" / "cache"
CACHE.mkdir(exist_ok=True)
import hashlib

async def tts(text, voice, rate):
    key = CACHE / (hashlib.sha1(f"{voice}|{rate}|{text}".encode()).hexdigest() + ".b64")
    if key.exists():
        return key.read_text()
    for attempt in range(10):
        try:
            async with sem:
                buf = bytearray()
                async for ch in edge_tts.Communicate(text, voice, rate=rate).stream():
                    if ch["type"] == "audio":
                        buf += ch["data"]
            if len(buf) < 500:
                raise RuntimeError("empty audio")
            await asyncio.sleep(0.3)
            out = base64.b64encode(bytes(buf)).decode()
            key.write_text(out)
            return out
        except Exception as e:
            print("retry", attempt, text[:40], e, flush=True)
            await asyncio.sleep(2 + attempt * 3)
    raise RuntimeError("failed: " + text)

async def main():
    chapters, keys = parse()
    test = "--test" in sys.argv
    if test:
        out = ROOT / "tools" / "test"
        out.mkdir(exist_ok=True)
        for name, text, v, r in [("read_en", "Mr Moore read them aloud.", EN_VOICE, EN_RATE),
                                 ("read_fixed", say("Mr Moore read them aloud.", EN_SAY), EN_VOICE, EN_RATE),
                                 ("ru", say(chapters[0]["s"][5][1], RU_SAY), RU_VOICE, RU_RATE)]:
            (out / f"{name}.mp3").write_bytes(base64.b64decode(await tts(text, v, r)))
        print("test files in", out)
        return
    (BOOK / "a").mkdir(exist_ok=True)
    for i, c in enumerate(chapters):
        title = f"Chapter {i+1}. {c['en']}."
        jobs = [tts(say(title, EN_SAY), EN_VOICE, EN_RATE)]
        jobs += [tts(say(en, EN_SAY), EN_VOICE, EN_RATE) for en, _ in c["s"]]
        jobs += [tts(say(ru, RU_SAY), RU_VOICE, RU_RATE) for _, ru in c["s"]]
        res = await asyncio.gather(*jobs)
        n = len(c["s"])
        pack = {"t": res[0], "e": res[1:1+n], "r": res[1+n:]}
        (BOOK / "a" / f"c{i}.json").write_text(json.dumps(pack), encoding="utf-8")
        print(f"chapter {i+1}: {n} sentences", flush=True)
    g = await asyncio.gather(*[tts(say(k, EN_SAY), EN_VOICE, EN_RATE) for k in keys])
    (BOOK / "a" / "g.json").write_text(json.dumps(g), encoding="utf-8")
    print(f"glossary: {len(g)} words. done", flush=True)

asyncio.run(main())
