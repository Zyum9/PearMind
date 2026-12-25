"""Единый список языков и переводы.

Русский, английский и итальянский лежат рядом с кодом; для остальных языков есть файл web/lang/<код>.json:
  {"ui": {ключ: текст}, "app": {ключ: текст}}     ui — страница (text.js и features/*.js), app — программа.
Полный список ключей собирает devtools/catalog.py, он же проверяет переводы. Нет перевода — берётся английский.
"""
import functools
import json
import re
import unicodedata
from pathlib import Path

# код: название на самом языке, английское название (для модели), обращение по умолчанию, голоса Edge (первый — по умолчанию)
LANGUAGES = {
    "ru": dict(name="Русский", english="Russian", address="сэр", voices=("ru-RU-DmitryNeural", "ru-RU-SvetlanaNeural")),
    "en": dict(name="English", english="English", address="sir", voices=("en-GB-RyanNeural", "en-GB-SoniaNeural", "en-GB-ThomasNeural", "en-US-GuyNeural", "en-US-JennyNeural", "en-US-AndrewNeural", "en-US-AriaNeural")),
    "it": dict(name="Italiano", english="Italian", address="signore", voices=("it-IT-DiegoNeural", "it-IT-IsabellaNeural", "it-IT-ElsaNeural")),
    "uk": dict(name="Українська", english="Ukrainian", address="сер", voices=("uk-UA-OstapNeural", "uk-UA-PolinaNeural")),
    "pl": dict(name="Polski", english="Polish", address="sir", voices=("pl-PL-MarekNeural", "pl-PL-ZofiaNeural")),
    "de": dict(name="Deutsch", english="German", address="Sir", voices=("de-DE-ConradNeural", "de-DE-KatjaNeural")),
    "fr": dict(name="Français", english="French", address="monsieur", voices=("fr-FR-HenriNeural", "fr-FR-DeniseNeural")),
    "es": dict(name="Español", english="Spanish", address="señor", voices=("es-ES-AlvaroNeural", "es-ES-ElviraNeural")),
    "pt": dict(name="Português (Brasil)", english="Brazilian Portuguese", address="senhor", voices=("pt-BR-AntonioNeural", "pt-BR-FranciscaNeural")),
    "nl": dict(name="Nederlands", english="Dutch", address="meneer", voices=("nl-NL-MaartenNeural", "nl-NL-ColetteNeural")),
    "tr": dict(name="Türkçe", english="Turkish", address="efendim", voices=("tr-TR-AhmetNeural", "tr-TR-EmelNeural")),
    "cs": dict(name="Čeština", english="Czech", address="pane", voices=("cs-CZ-AntoninNeural", "cs-CZ-VlastaNeural")),
    "sv": dict(name="Svenska", english="Swedish", address="sir", voices=("sv-SE-MattiasNeural", "sv-SE-SofieNeural")),
    "ro": dict(name="Română", english="Romanian", address="domnule", voices=("ro-RO-EmilNeural", "ro-RO-AlinaNeural")),
    "ja": dict(name="日本語", english="Japanese", address="ご主人様", voices=("ja-JP-KeitaNeural", "ja-JP-NanamiNeural")),
    "ko": dict(name="한국어", english="Korean", address="주인님", voices=("ko-KR-InJoonNeural", "ko-KR-SunHiNeural")),
    "zh": dict(name="简体中文", english="Simplified Chinese", address="先生", voices=("zh-CN-YunxiNeural", "zh-CN-XiaoxiaoNeural")),
    "hi": dict(name="हिन्दी", english="Hindi", address="सर", voices=("hi-IN-MadhurNeural", "hi-IN-SwaraNeural")),
}
CODES = tuple(LANGUAGES)
BUILTIN = ("ru", "en", "it")
EXTRA = tuple(c for c in CODES if c not in BUILTIN)
DIR = Path(__file__).resolve().parent / "web" / "lang"


@functools.lru_cache(maxsize=None)
def catalog(code):
    """Перевод из файла; нет файла или он испорчен — пустой словарь."""
    if code not in EXTRA:
        return {}
    try:
        data = json.loads((DIR / f"{code}.json").read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def pick(key, table, lang):
    """Текст key на языке lang. table = {"ru": ..., "en": ..., "it": ...} — строки, которые лежат в коде."""
    return table.get(lang) or catalog(lang).get("app", {}).get(key) or table["en"]


# ---------- на каком языке написан текст ----------
# Алфавит решает сразу, латинские языки различаем по частым словам (1 балл), словам из коротких ответов (2 балла) и буквам.
SCRIPTS = {
    "kana": "\u3041-\u3096\u309d-\u309f\u30a1-\u30fa\u30fd-\u30ff\uff66-\uff9d",
    "hangul": "\u1100-\u11ff\u3131-\u318e\uac00-\ud7a3",
    "han": "\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\u3005",
    "devanagari": "\u0900-\u0963\u0966-\u097f",
    "cyrillic": "\u0400-\u052f",
}
SCRIPT_OF = {"ru": ("cyrillic",), "uk": ("cyrillic",), "ja": ("kana", "han"), "ko": ("hangul",), "zh": ("han",), "hi": ("devanagari",)}
_SCRIPT_RX = {k: re.compile(f"[{v}]") for k, v in SCRIPTS.items()}

_COMMON = {k: frozenset(v.split()) for k, v in {
    "en": "the and you your is are was this that with for from what how can will have has not of it it's i'm i've i'll don't can't couldn't "
          "that's here's there's you're here there they we be been would should when where which now open closed at my by or if but all any more "
          "done ready set playing file minutes today tomorrow"
          " screenshot saved started finished good evening morning afternoon",
    "it": "il lo la gli le che non per con sono come della delle dei degli del nel nella questo questa più anche perché cosa sì è ho hai ha "
          "di un una alle sul sulla al ora oggi domani c'è po' i"
          " tutti tutte prossimo prossima finito terminato aperta trovato inizia buon riunione a",
    "pl": "jest nie się na że jak dla co już są oraz czy mam z w do o tak ci to pan pani od po za jego teraz dziś jutro można będzie"
          " procent wszystkie",
    "de": "der die das und ist nicht ich sie ein eine einen mit für auf den dem zu es hier wird jetzt ihr ihre im wir sind auch von wie "
          "habe haben bei aus heute morgen um uhr noch kann alle",
    "fr": "le la les des de du est une un et vous pour dans avec je ce cette pas sur ai que au aux votre vos sont qui fait en il elle "
          "c'est j'ai n'est qu'il d'accord maintenant demain à été a tous toutes",
    "es": "el la los las que para con una un está esto por de del y es su en hay ya no lo se al pero más como he ahora hoy mañana son"
          " ha todos todas próxima terminado buenas tardes tiene",
    "pt": "o os as que para com uma um não você está isso por de do da em foi já é seu sua no na mas mais como ao às agora hoje amanhã são"
          " a todos todas próxima terminou terminado",
    "nl": "de het een en van ik je u is niet dat die voor met op zijn er aan om te maar ook uw nu hebt heb wordt naar bij wat hoe vandaag "
          "morgen nog kan geen alle",
    "tr": "bir ve bu için ile de da değil var yok mi mı ne çok daha şimdi sizin size olarak gibi kadar ben siz bugün yarın saat oldu"
          " yüzde bitti ses",
    "cs": "je se na že jak pro co už jsou nebo to v z do s o tak ale jsem není máte vám vaše jeho teď dnes zítra které může byl bylo"
          " skončil všechny",
    "sv": "och är det att en ett som för med på jag du inte av till den har kan din ditt nu vi om från så var idag imorgon de",
    "ro": "și este nu un o la de cu în pe că pentru sunt ce mai din am ați vă al ale acum să se care azi mâine fost dar"
          " s-a a terminat toate s",
}.items()}
_STRONG = {k: frozenset(v.split()) for k, v in {
    "en": "opening closing sorry hello thanks please okay done sure couldn't goodbye paused saved",
    "it": "fatto ecco apro aperto chiudo grazie signore prego ciao buongiorno buonasera è certo arrivederci buonanotte",
    "pl": "gotowe zrobione otwieram zamykam dziękuję proszę cześć oczywiście dzień widzenia dobranoc",
    "de": "fertig erledigt öffne schließe danke bitte hallo guten gerne geöffnet wiedersehen tschüss gute",
    "fr": "voici ouvre ouverture merci bonjour bonsoir monsieur terminé voilà bien revoir bonne",
    "es": "listo hecho abriendo abro cierro gracias hola señor buenos claro abierto adiós buenas",
    "pt": "pronto feito abrindo abro obrigado obrigada olá senhor bom claro aberto você logo boa tchau",
    "nl": "klaar gedaan geopend bedankt goedemorgen goedemiddag meneer graag alstublieft ik het ziens tot",
    "tr": "tamam hazır açıyorum açılıyor kapatıyorum merhaba teşekkürler efendim lütfen günaydın elbette görüşürüz hoşça",
    "cs": "hotovo otevírám zavírám děkuji prosím dobrý ahoj pane samozřejmě shledanou hlasitost",
    "sv": "klart öppnar stänger tack hej varsågod självklart och är hejdå",
    "ro": "gata deschid închid mulțumesc bună salut domnule desigur sunt revedere deschis",
}.items()}
_LETTERS = (("pl", "ąęłńśźż", 3), ("pl", "ćó", 1), ("de", "ß", 3), ("de", "äöü", 1), ("sv", "å", 2), ("sv", "äö", 1), ("es", "¿¡", 3),
            ("es", "ñ", 2), ("es", "áéíóú", 1), ("pt", "ãõ", 3), ("pt", "àáâçéêíóôú", 1), ("it", "ìò", 2), ("it", "àèéù", 1),
            ("fr", "œû", 2), ("fr", "àâçèéêëîïôù", 1), ("tr", "ğış", 3), ("tr", "öüç", 1), ("cs", "řůě", 3), ("cs", "čšžýťďň", 2),
            ("cs", "áéíóú", 1), ("ro", "șțăţ", 3), ("ro", "âîş", 1), ("nl", "ëï", 1))
_UK = (re.compile("[іїєґ]"), frozenset("що це вже буде від немає дякую або також зараз можу відкриваю побачення завершено відсотків".split()))
_RU = (re.compile("[ыэъё]"), frozenset("и что это уже будет от нет спасибо или также сейчас могу если только открываю".split()))
_WORD = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?")


def has_letters(text):
    return any(ch.isalpha() for ch in text)


def scripts(text):
    """{алфавит: сколько букв} — только нелатинские алфавиты наших языков."""
    return {k: n for k, rx in _SCRIPT_RX.items() if (n := len(rx.findall(text)))}


def fits(text, code):
    """Может ли текст быть на этом языке, если судить по алфавиту. Латинский язык не подходит, если есть чужие буквы."""
    have = scripts(text)
    if code in SCRIPT_OF:
        return any(s in have for s in SCRIPT_OF[code])
    return code in LANGUAGES and not have and has_letters(text)


def _latin(text):
    words = []
    for w in _WORD.findall(text):
        words += [w] if "'" not in w or any(w in c for c in _COMMON.values()) else w.split("'")
    res = {c: sum(1 for w in words if w in _COMMON[c]) + sum(2 for w in words if w in _STRONG[c]) for c in _COMMON}
    for code, letters, points in _LETTERS:
        if any(ch in text for ch in letters):
            res[code] += points
    return res


def detect(text, prefer="en"):
    """Язык готового текста. prefer — код или несколько кодов по важности (язык ответов, язык интерфейса):
    решают, когда сам текст ничего не говорит («42.», «Visual Studio Code»)."""
    prefs = [c for c in ((prefer,) if isinstance(prefer, str) else prefer) if c in LANGUAGES]
    text = unicodedata.normalize("NFC", str(text)).replace("’", "'")
    if not has_letters(text):
        return prefs[0] if prefs else "en"
    have, low = scripts(text), text.replace("İ", "i").lower()
    if have:
        # в одном ответе два чужих алфавита («Слово 猫 значит кошка»): сначала язык человека, потом большинство
        mine = next((c for c in prefs if any(s in have for s in SCRIPT_OF.get(c, ()))), "")
        script = next((s for s in SCRIPT_OF.get(mine, ()) if s in have), "") or max(have, key=have.get)
        if script == "han":
            return "ja" if "kana" in have else "ko" if "hangul" in have else "ja" if "ja" in prefs else "zh"
        if script != "cyrillic":
            return {"kana": "ja", "hangul": "ko", "devanagari": "hi"}[script]
        words = _WORD.findall(low)
        uk, ru = (2 * len(rx.findall(low)) + sum(w in known for w in words) for rx, known in (_UK, _RU))
        if uk != ru:
            return "uk" if uk > ru else "ru"
        return next((c for c in prefs if c in ("ru", "uk")), "ru")
    scores = _latin(low)
    best, mine = max(scores.values()), next((c for c in prefs if c in scores), "")
    top = [c for c in scores if scores[c] == best]
    if mine and (mine in top or best < 2):      # одного слова мало: это может быть название («Die Hard»)
        return mine
    return top[0] if len(top) == 1 or best >= 2 and "en" not in top else "en"
