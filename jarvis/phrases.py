"""Команды голосом и текстом на всех языках: «стоп», «отмена», «сделай сам: …», вопросы про экран, время словами.

Лишнее срабатывание хуже пропуска: пропущенную фразу разберёт модель, а ложная украдёт вопрос или отправит снимок экрана.
Поэтому русский, английский и итальянский понимаются всегда, остальные языки — только когда выбраны в настройках (langs_of).
В японском, китайском и корейском слова не разделены, а в хинди \\b рвёт слово на гласных знаках:
для хинди границы свои (W), для остальных трёх сравнивается вся фраза без пробелов.
"""
import functools
import re
import unicodedata

from .langs import BUILTIN, LANGUAGES

WIDE = ("ja", "zh", "ko")
MARKS = r"\u0300-\u036f\u0900-\u0963\u0970-\u097f"      # гласные знаки хинди Python не считает буквами
W = rf"[\w{MARKS}]"
WIDE_RX = re.compile("[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")


def langs_of(data):
    """Языки, на которых ждём команды: сначала язык речи и интерфейса, потом те, что понимаем всегда."""
    out = []
    for c in (data.get("stt_language"), data.get("ui_lang"), data.get("reply_lang"), *BUILTIN):
        if c in LANGUAGES and c not in out:
            out.append(c)
    return tuple(out)


def _norm(text):
    t = unicodedata.normalize("NFC", unicodedata.normalize("NFKC", str(text)).replace("İ", "i").lower())
    return t.translate(str.maketrans({"ё": "е", "’": "'", "ʼ": "'", "`": "'", "ş": "ș", "ţ": "ț"}))


def _words(text):
    return re.findall(rf"[\w{MARKS}']+", text)


def is_wide(text):
    """Есть ли иероглифы, кана или хангыль."""
    return bool(WIDE_RX.search(text))


def starts_word(text, stem):
    """Есть ли слово, которое начинается с stem: «груш» находит «грушу», но не «игрушки»."""
    stem, t = _norm(stem).strip(), _norm(text)
    if not stem:
        return False
    return stem in t if is_wide(stem) else bool(re.search(rf"(?<!{W}){re.escape(stem)}", t))


# ---------- «стоп» и «отмена» ----------
STOP = {
    "ru": "стоп|остановись|остановитесь|прекрати|прекратите|перестань|стой|хватит",
    "en": "stop|abort|halt|enough|that's enough",
    "it": "stop|ferma|fermati|smettila|basta",
    "uk": "стоп|стій|зупинись|зупинися|зупиніться|припини|припиніть|досить|годі",
    "pl": "stop|stój|zatrzymaj się|zatrzymaj|przestań|przerwij|dość|wystarczy",
    "de": "stopp|stop|anhalten|halt an|aufhören|hör auf|hören sie auf|halt|genug",
    "fr": "stop|arrête|arrête toi|arrêtez|arrêter|ça suffit|assez",
    "es": "stop|detente|detén|páralo|parar|para|alto|basta",
    "pt": "stop|pare|parar|para|chega|basta",
    "nl": "stop|stoppen|hou op|houd op|ophouden|genoeg",
    "tr": "stop|dur|durdur|bırak|yeter",
    "cs": "stop|stůj|zastav|zastav se|přestaň|dost|stačí",
    "sv": "stopp|stop|sluta|stanna|det räcker",
    "ro": "stop|oprește|oprește te|încetează|gata|ajunge",
    "hi": "स्टॉप|रुको|रुकिए|रुक जाओ|रोको|बंद करो|बस",
    "ja": "ストップ|停止|止まって|止まれ|止めて|とまって|とめて|やめて|やめろ",
    "ko": "멈춰|그만|그만해|정지|중지|스톱|스탑",
    "zh": "停|停止|停下|停下来|停下來|停一下|住手|够了|夠了",
}
# у этих слов есть и другой смысл («хватит ли», «para ti»): рядом не должно быть ничего постороннего
VAGUE = ("хватит стой halt enough ferma basta досить годі dość wystarczy genug assez para alto chega genoeg dur yeter bırak dost stačí "
         "stanna gata ajunge बस").split()
CANCEL = {
    "ru": "отмена|отмени|отменить|отменяй|не надо|не нужно|передумал|передумала|забудь|нет",
    "en": "cancel|never mind|nevermind|forget it|i changed my mind|no",
    "it": "annulla|lascia stare|lascia perdere|non importa|non serve|no",
    "uk": "скасуй|скасувати|відміна|не треба|не потрібно|передумав|передумала|ні",
    "pl": "anuluj|nieważne|nie trzeba|zapomnij o tym|nie",
    "de": "abbrechen|abbruch|brich ab|vergiss es|lass es|lass gut sein|nein",
    "fr": "annule|annuler|annulez|laisse tomber|laissez tomber|pas besoin|non",
    "es": "cancela|cancelar|cancele|olvídalo|déjalo|no importa|no hace falta|no",
    "pt": "cancela|cancelar|cancele|deixa pra lá|deixa para lá|esquece|esqueça|não precisa|não",
    "nl": "annuleer|annuleren|laat maar|hoeft niet|vergeet het|nee",
    "tr": "iptal|iptal et|vazgeç|vazgeçtim|boş ver|boşver|gerek yok|hayır",
    "cs": "zruš|zrušit|není třeba|nech to být|nech to|to nic|ne",
    "sv": "avbryt|glöm det|strunt samma|strunta i det|behövs inte|det behövs inte|nej",
    "ro": "anulează|anulați|las o baltă|renunță|nu contează|nu e nevoie|nu",
    "hi": "रद्द|रद्द करो|रद्द कर दो|कैंसिल|कैंसिल करो|रहने दो|छोड़ो|छोड़ दो|नहीं",
    "ja": "キャンセル|キャンセルして|取り消し|取り消して|取消|中止|いらない|いいえ",
    "ko": "취소|취소해|됐어|필요없어|아니|아니요|아니야",
    "zh": "取消|算了|不用|不用了|不要了|没事了|不",
}
EXTRA = {     # вежливые и пустые слова, которые смысла команды не меняют
    "ru": "уже|все|сейчас|пожалуйста|нет|эй|так|ну|это|немедленно|задачу|задание",
    "en": "now|right now|please|it|that|this|hey|no|ok|okay|immediately|already|the task|everything",
    "it": "così|adesso|ora|subito|per favore|tutto|no|ok|dai|il compito",
    "uk": "вже|все|зараз|будь ласка|ні|це|негайно|завдання",
    "pl": "już|teraz|proszę|to|natychmiast|zadanie",
    "de": "jetzt|sofort|bitte|das|es|nein|mal|damit|die aufgabe",
    "fr": "maintenant|tout de suite|s'il te plaît|s'il vous plaît|non|ça|tout",
    "es": "ya|ahora|ahora mismo|por favor|no|eso|esto|todo|la tarea",
    "pt": "já|agora|por favor|não|isso|tudo|a tarefa",
    "nl": "nu|alsjeblieft|alstublieft|maar|nee|dat|meteen",
    "tr": "artık|lütfen|şimdi|hemen|hayır|onu|bunu|görevi",
    "cs": "už|teď|hned|prosím|to|úkol",
    "sv": "nu|snälla|tack|genast|nej|det|uppgiften",
    "ro": "acum|te rog|vă rog|asta|imediat|sarcina",
    "hi": "अब|अभी|कृपया|प्लीज़|प्लीज|इसे|यह",
    "ja": "もう|ください|下さい|お願い|お願いします|ね|よ",
    "ko": "해주세요|해줘|주세요|줘|요|이제|지금|제발",
    "zh": "请|請|吧|现在|現在|马上|馬上|任务|任務",
}


def _alt(tables, langs, skip=()):
    items = {_norm(p) for t in tables for c in langs for p in t[c].split("|")} - {_norm(s) for s in skip}
    return "|".join(re.escape(p) for p in sorted(items, key=len, reverse=True))


@functools.lru_cache(maxsize=64)
def _command_rx(langs, cancel):
    """(фраза целиком с пробелами, начало фразы, фраза целиком без пробелов)."""
    tables = (CANCEL, STOP) if cancel else (STOP,)
    near, wide = [c for c in langs if c not in WIDE] or ["en"], [c for c in langs if c in WIDE]
    p, x = _alt(tables, near), _alt((EXTRA,), near)
    pw, xw = _alt(tables, wide), _alt((EXTRA,), wide)
    return (re.compile(rf"(?:(?:{x}) )*(?:{p})(?: (?:{p}|{x}))*"),
            re.compile(rf"(?:(?:{x}) )*(?:{_alt(tables, near, VAGUE)})(?: |$)"),
            re.compile(rf"(?:{xw})*(?:{pw})(?:{pw}|{xw})*") if wide else None)


def _is_command(text, langs, names, cancel, strict):
    t = _norm(text)
    if len(t) > 80:
        return False
    for n in sorted((_norm(n) for n in names if n), key=len, reverse=True):
        t = t.replace(n, " ") if is_wide(n) else re.sub(rf"(?<!{W}){re.escape(n)}(?!{W})", " ", t)
    whole, start, wide = _command_rx(tuple(langs), cancel)
    words = _words(t)
    flat = " ".join(words)
    if whole.fullmatch(flat) or wide and wide.fullmatch("".join(words)):
        return True
    return not strict and len(words) <= 7 and bool(start.match(flat))


def is_stop(text, langs=BUILTIN, names=(), strict=False):
    """Просят остановиться. strict — во фразе нет ничего, кроме этой просьбы: так проверяем речь без слова активации."""
    return _is_command(text, langs, names, False, strict)


def is_cancel(text, langs=BUILTIN, names=()):
    """Отказ от начатого. Только фраза целиком: «отмени подписку» — это задача, а не отмена."""
    return _is_command(text, langs, names, True, True)


# ---------- «сделай сам: …» ----------
AUTO = {     # после этих слов нужен знак препинания или конец фразы: с них начинаются и обычные вопросы
    "ru": r"режим\s+автоматизации", "en": r"take\s+over", "it": r"fai\s+tu|prendi\s+il\s+controllo|modalit[àa]\s+automatica",
    "uk": r"зроби\s+(?:це\s+)?сам(?:остійно)?|зроблю\s+сам|виконай\s+сам(?:остійно)?|візьми\s+керування",
    "pl": r"zrób\s+(?:to\s+)?sam(?:odzielnie)?|zrobię\s+(?:to\s+)?sam|przejmij\s+(?:kontrolę|sterowanie)",
    "de": r"mach\s+(?:es|das)\s+selbst|machen\s+sie\s+(?:es|das)\s+selbst|übernimm\s+(?:die\s+(?:kontrolle|steuerung)|das)",
    "fr": r"fais[-\s](?:le|ça)\s+(?:toi[-\s]même|tout\s+seul)|faites[-\s]le\s+vous[-\s]même|prends\s+le\s+contrôle",
    "es": r"hazlo\s+t[úu](?:\s+mism[oa])?|hazlo\s+sol[oa]|toma\s+el\s+control",
    "pt": r"faça\s+(?:isso\s+)?(?:você\s+mesm[oa]|sozinh[oa])|faz\s+(?:isso\s+)?(?:você(?:\s+mesm[oa])?|sozinh[oa])|assuma\s+o\s+controle",
    "nl": r"doe\s+het\s+zelf|neem\s+(?:de\s+)?(?:controle|besturing)\s+over",
    "tr": r"kendin\s+yap|sen\s+yap|kontrolü\s+(?:ele\s+)?al",
    "cs": r"udělej\s+to\s+s[áa]m|převezmi\s+(?:ovládání|řízení|kontrolu)",
    "sv": r"gör\s+det\s+själv|ta\s+(?:över\s+)?kontrollen|ta\s+över\s+styrningen",
    "ro": r"fă(?:-o|\s+asta)?\s+(?:tu|singur)|preia\s+controlul",
    "hi": r"(?:यह\s+|इसे\s+)?(?:खुद|ख़ुद|स्वयं)\s+(?:करो|कर\s+दो|करें)|(?:कंट्रोल|नियंत्रण)\s+(?:ले\s+)?लो",
    "ja": r"自分でやって(?:ください)?|代わりに(?:操作して|やって)(?:ください)?|自動でやって(?:ください)?",
    "ko": r"(?:네가\s*)?직접\s*해(?:\s*줘|\s*주세요)?|네가\s*해(?:\s*줘)?|알아서\s*해(?:\s*줘|\s*주세요)?",
    "zh": r"你自己(?:来|來|做|操作)|你来(?:操作|做|控制)|你來(?:操作|做|控制)|接管(?:电脑|電腦)",
}
AUTO_FREE = {     # а после этих задача может идти сразу
    "ru": r"сделаю\s+сам|сделай\s+(?:это\s+|вс[её]\s+)?сам(?:остоятельно)?|выполни\s+сам(?:остоятельно)?|возьми\s+управление",
    "en": r"do\s+it\s+yourself(?!\s+(?:projects?|ideas?|kits?|stores?|shops?|guides?|videos?|tutorials?|home|repairs?|crafts?|"
          r"furniture|is|are|or|vs|means?)\b)|take\s+control(?!\s+of\b(?!\s+(?:my|the|this)\s+(?:computer|pc|mouse|screen)\b))",
    "it": r"f(?:ai|accio)\s+da\s+solo",
}


@functools.lru_cache(maxsize=64)
def _auto_rx(langs):
    tight = "|".join(AUTO[c] for c in langs)
    free = "|".join(AUTO_FREE[c] for c in langs if c in AUTO_FREE) or "(?!)"
    mark = r"[:,;.!—–：，、。；！।]+|\s+-"
    return tuple(re.compile(unicodedata.normalize("NFC", s), re.I | re.S) for s in (
        rf"\s*(?:{free})(?!{W})[\s:,;.!—–：，、。；！।-]*(.*)", rf"\s*(?:{tight})\s*(?:(?:{mark})\s*(.*)|$)"))


def auto_task(text, langs=BUILTIN):
    """«Сделай сам: открой блокнот» -> «открой блокнот»; без задачи -> ""; не эта команда -> None."""
    t = unicodedata.normalize("NFC", str(text))
    for rx in _auto_rx(tuple(langs)):
        m = rx.fullmatch(t)
        if m:
            return (m.group(1) or "").strip()
    return None


def words(kind):
    """Слова команд STOP, CANCEL или AUTO на ru, en и it одним выражением. Простое «нет» сюда не входит."""
    if kind == "AUTO":
        return "|".join(t[c] for t in (AUTO, AUTO_FREE) for c in BUILTIN)
    return _alt(({"STOP": STOP, "CANCEL": CANCEL}[kind],), BUILTIN, ("нет", "no"))


# ---------- вопросы про экран ----------
E = (r"(?=\s*(?:[?!.,]|$)|\s+(?:здесь|тут|сейчас|на|тепер|зараз|here|now|right|on|qui|adesso|sullo|sul|teraz|tu|na|jetzt|gerade|hier|auf|"
     r"maintenant|ici|sur|à|ahora|aquí|en|agora|aqui|nu|op|teď|tady|här|på|acum|aici|pe)(?!" + W + "))")
SCREEN = {
    "ru": r"на\s+(?:(?:моем|этом)\s+)?(?:экране|мониторе)|(?:посмотри|взгляни|глянь)\s+на\s+(?:(?:мой|этот)\s+)?(?:экран|монитор|рабочий\s+стол)|"
          r"что\s+(?:(?:у\s+меня|сейчас|открыто|лежит)\s+)*на\s+рабочем\s+столе|что\s+(?:ты\s+)?(?:(?:сейчас|тут|здесь)\s+)?видишь" + E +
          r"|видишь\s+(?:мой\s+)?экран|(?:сделай|сними)\s+(?:скриншот|снимок\s+экрана)|прочитай\s+(?:текст\s+)?с\s+экрана",
    "en": r"(?:on|at|see|read)\s+(?:my|the|this)\s+screen(?!\s+(?:time|size|protector|saver|resolution))|look\s+at\s+(?:my|the|this)\s+(?:desktop|window)|"
          r"what(?:'s|\s+is)\s+on\s+(?:my|the)\s+desktop|what\s+(?:do|can)\s+you\s+see" + E + r"|what\s+am\s+i\s+looking\s+at|(?<!to )(?<!i )take\s+a\s+screenshot",
    "it": r"sul(?:lo|\s+mio)\s+schermo|(?:guarda|leggi|vedi)\s+(?:lo|il\s+mio)\s+schermo|cosa\s+vedi" + E +
          r"|cosa\s+c'è\s+sul\s+(?:mio\s+)?desktop|(?:fai|scatta)\s+(?:uno\s+screenshot|una\s+schermata)",
    "uk": r"на\s+(?:моєму\s+)?екрані|(?:подивись|подивися|глянь)\s+на\s+(?:мій\s+)?екран|що\s+(?:ти\s+)?(?:зараз\s+)?бачиш" + E + r"|зроби\s+(?:скриншот|знімок\s+екрана)",
    "pl": r"na\s+(?:moim\s+)?ekranie|(?:spójrz|popatrz)\s+na\s+(?:mój\s+)?ekran|co\s+(?:teraz\s+)?widzisz" + E + r"|zrób\s+zrzut\s+ekranu",
    "de": r"auf\s+(?:meinem|dem)\s+(?:bildschirm|monitor)|schau\s+(?:dir\s+|auf\s+)?(?:meinen|den)\s+bildschirm|was\s+siehst\s+du" + E +
          r"|mache?\s+(?:einen\s+screenshot|ein\s+bildschirmfoto)",
    "fr": r"(?:à|sur)\s+(?:l'|mon\s+)écran|regarde\s+(?:l'|mon\s+)écran|(?:que\s+vois[-\s]tu|qu'est-ce\s+que\s+tu\s+vois|tu\s+vois\s+quoi)" + E +
          r"|fais\s+une\s+capture(?:\s+d'écran)?",
    "es": r"en\s+(?:la|mi)\s+pantalla|mira\s+(?:la|mi)\s+pantalla|qué\s+ves" + E + r"|haz\s+una\s+captura(?:\s+de\s+pantalla)?",
    "pt": r"na\s+(?:minha\s+)?tela|(?:olhe|olha|veja)\s+(?:para\s+)?(?:a\s+)?(?:minha\s+)?tela|o\s+que\s+(?:você\s+)?(?:está\s+vendo|vê)" + E +
          r"|tir[ae]\s+(?:um\s+print|uma\s+captura)",
    "nl": r"op\s+(?:mijn|het)\s+scherm|kijk\s+(?:eens\s+)?naar\s+(?:mijn|het)\s+scherm|wat\s+zie\s+je" + E + r"|maak\s+een\s+(?:screenshot|schermafbeelding)",
    "tr": r"ekran(?:ım)?da|ekran(?:ım)?a\s+bak|ne\s+görüyorsun|ekran\s+görüntüsü\s+al",
    "cs": r"na\s+(?:mé\s+|mojí\s+)?obrazovce|podívej\s+se\s+na\s+(?:mou\s+|moji\s+)?obrazovku|co\s+(?:teď\s+)?vidíš" + E + r"|udělej\s+snímek\s+obrazovky",
    "sv": r"på\s+(?:min\s+skärm|skärmen)|vad\s+ser\s+du" + E + r"|ta\s+en\s+(?:skärmbild|skärmdump)",
    "ro": r"pe\s+ecran(?:ul\s+meu)?|uită-te\s+la\s+ecran(?:ul\s+meu)?|ce\s+vezi" + E + r"|fă\s+o\s+captură\s+de\s+ecran",
    "hi": r"स्क्रीन\s+पर|स्क्रीन\s+(?:को\s+)?(?:देखो|पढ़ो)|तुम्हें\s+क्या\s+दिख|स्क्रीनशॉट\s+(?:ले\s+)?लो",
    "ja": r"画面(?:に|上|を見|を読)|(?:何|なに)が見え|(?:スクリーンショット|スクショ)を?(?:撮|とっ)",
    "ko": r"화면에|화면을?\s*(?:봐|보고|읽어)|(?:뭐가|무엇이|뭐)\s*보(?:여|이)|스크린샷\s*찍|화면\s*캡처\s*해",
    "zh": r"屏幕上|螢幕上|(?:看|读|讀)(?:一下|看|下)?(?:我的?)?(?:屏幕|螢幕)|你(?:能)?看到(?:了)?什[么麼]|(?:帮我|幫我)截(?:个|個|张|張)?[图圖屏]|截[个個张張][图圖]",
}


@functools.lru_cache(maxsize=64)
def _screen_rx(langs):
    near = "|".join(SCREEN[c] for c in langs if c not in WIDE) or "(?!)"
    wide = "|".join(SCREEN[c] for c in langs if c in WIDE)
    return re.compile(unicodedata.normalize("NFC", rf"(?<!{W})(?:{near})(?!{W})" + (f"|{wide}" if wide else "")))


def asks_screen(text, langs=BUILTIN):
    """Спрашивают ли о том, что сейчас на экране. По этому ответу снимок уходит модели, поэтому сомнение — это «нет»."""
    return bool(_screen_rx(tuple(langs)).search(_norm(text)))


# ---------- время словами ----------
def _numbers(spec):
    return {_norm(w): float(part.split()[0]) for part in spec.split("|") for w in part.split()[1:]}


def _joined(tens, ones, link="", swap=False):
    """fünfundzwanzig, vijfentwintig, tjugofem, venticinque."""
    return {_norm(o + link + t if swap else t + link + o): float(tv + ov) for t, tv in tens.items() for o, ov in ones.items()}


def _enum(text, start=1, step=1):
    return {w: start + i * step for i, w in enumerate(text.split())}


NUMBERS = {
    "ru": _numbers("0.5 пол|1 один одна одну одно одной|1.5 полтора полторы полутора|2 два две двух пара пару|3 три трех|4 четыре четырех|5 пять пяти|"
                   "6 шесть шести|7 семь семи|8 восемь|9 девять|10 десять десяти|11 одиннадцать|12 двенадцать|13 тринадцать|14 четырнадцать|"
                   "15 пятнадцать пятнадцати|16 шестнадцать|17 семнадцать|18 восемнадцать|19 девятнадцать|20 двадцать двадцати|30 тридцать тридцати|"
                   "40 сорок|50 пятьдесят|60 шестьдесят|70 семьдесят|80 восемьдесят|90 девяносто|100 сто|200 двести|300 триста"),
    "en": _numbers("1 one|2 two couple|3 three|4 four|5 five|6 six|7 seven|8 eight|9 nine|10 ten|11 eleven|12 twelve|13 thirteen|14 fourteen|15 fifteen|"
                   "16 sixteen|17 seventeen|18 eighteen|19 nineteen|20 twenty|30 thirty|40 forty|50 fifty|60 sixty|70 seventy|80 eighty|90 ninety|100 hundred"),
    "it": {**_joined(_enum("venti trenta quaranta cinquanta", 20, 10), {**_enum("due tre quattro cinque sei sette", 2), "tré": 3}),
           **_joined(_enum("vent trent quarant cinquant", 20, 10), {"uno": 1, "un": 1, "otto": 8}),
           **_numbers("1 un uno una|2 due paio|3 tre|4 quattro|5 cinque|6 sei|7 sette|8 otto|9 nove|10 dieci|11 undici|12 dodici|13 tredici|14 quattordici|"
                      "15 quindici|16 sedici|17 diciassette|18 diciotto|19 diciannove|20 venti|30 trenta|40 quaranta|50 cinquanta|60 sessanta|70 settanta|80 ottanta|90 novanta|100 cento|120 centoventi|200 duecento")},
    "uk": _numbers("0.5 пів|1 один одна одну одне|1.5 півтори півтора|2 два дві|3 три|4 чотири|5 п'ять пять|6 шість|7 сім|8 вісім|9 дев'ять девять|"
                   "10 десять|11 одинадцять|12 дванадцять|15 п'ятнадцять пятнадцять|20 двадцять|30 тридцять|40 сорок|50 п'ятдесят пятдесят|60 шістдесят|"
                   "90 дев'яносто девяносто"),
    "pl": _numbers("1 jeden jedna jedną jedno|1.5 półtorej półtora|2 dwa dwie|3 trzy|4 cztery|5 pięć|6 sześć|7 siedem|8 osiem|9 dziewięć|10 dziesięć|"
                   "11 jedenaście|12 dwanaście|15 piętnaście|20 dwadzieścia|30 trzydzieści|40 czterdzieści|50 pięćdziesiąt|60 sześćdziesiąt|90 dziewięćdziesiąt"),
    "de": {**_joined({"zwanzig": 20, "dreißig": 30, "vierzig": 40, "fünfzig": 50}, _enum("ein zwei drei vier fünf sechs sieben acht neun"), "und", True),
           **_numbers("1 ein eine einen einer eins|1.5 eineinhalb anderthalb|2 zwei|2.5 zweieinhalb|3 drei|3.5 dreieinhalb|4 vier|5 fünf|6 sechs|7 sieben|"
                      "8 acht|9 neun|10 zehn|11 elf|12 zwölf|15 fünfzehn|20 zwanzig|30 dreißig|40 vierzig|50 fünfzig|60 sechzig|90 neunzig")},
    "fr": _numbers("1 un une|2 deux|3 trois|4 quatre|5 cinq|6 six|7 sept|8 huit|9 neuf|10 dix|11 onze|12 douze|13 treize|14 quatorze|15 quinze|16 seize|"
                   "20 vingt|30 trente|40 quarante|50 cinquante|60 soixante|80 quatrevingt"),
    "es": _numbers("1 un uno una|2 dos|3 tres|4 cuatro|5 cinco|6 seis|7 siete|8 ocho|9 nueve|10 diez|11 once|12 doce|15 quince|20 veinte|22 veintidós|"
                   "25 veinticinco|30 treinta|40 cuarenta|50 cincuenta|60 sesenta|90 noventa"),
    "pt": _numbers("1 um uma|2 dois duas|3 três tres|4 quatro|5 cinco|6 seis|7 sete|8 oito|9 nove|10 dez|11 onze|12 doze|15 quinze|20 vinte|30 trinta|"
                   "40 quarenta|50 cinquenta|60 sessenta|90 noventa"),
    "nl": {**_joined(_enum("twintig dertig veertig vijftig", 20, 10), _enum("een twee drie vier vijf zes zeven acht negen"), "en", True),
           **_numbers("1 een één|1.5 anderhalf anderhalve|2 twee|3 drie|4 vier|5 vijf|6 zes|7 zeven|8 acht|9 negen|10 tien|11 elf|12 twaalf|15 vijftien|"
                      "20 twintig|22 tweeëntwintig|23 drieëntwintig|30 dertig|40 veertig|50 vijftig|60 zestig|90 negentig")},
    "tr": _numbers("0.5 yarım|1 bir|2 iki|3 üç|4 dört|5 beş|6 altı|7 yedi|8 sekiz|9 dokuz|10 on|20 yirmi|30 otuz|40 kırk|50 elli|60 altmış|90 doksan"),
    "cs": _numbers("1 jeden jedna jednu jedno|2 dva dvě|3 tři|4 čtyři|5 pět|6 šest|7 sedm|8 osm|9 devět|10 deset|11 jedenáct|12 dvanáct|15 patnáct|"
                   "20 dvacet|25 pětadvacet|30 třicet|40 čtyřicet|45 pětačtyřicet|50 padesát|60 šedesát|90 devadesát"),
    "sv": {**_joined(_enum("tjugo trettio fyrtio femtio", 20, 10), {"en": 1, "ett": 1, **_enum("två tre fyra fem sex sju åtta nio", 2)}),
           **_numbers("1 en ett|2 två|3 tre|4 fyra|5 fem|6 sex|7 sju|8 åtta|9 nio|10 tio|11 elva|12 tolv|15 femton|20 tjugo|30 trettio|40 fyrtio|50 femtio|"
                      "60 sextio|90 nittio")},
    "ro": _numbers("1 un una o|2 doi două|3 trei|4 patru|5 cinci|6 șase|7 șapte|8 opt|9 nouă|10 zece|11 unsprezece|12 doisprezece|15 cincisprezece|"
                   "20 douăzeci|30 treizeci|40 patruzeci|50 cincizeci|60 șaizeci|90 nouăzeci"),
    "hi": _numbers("0.5 आधा आधे आधी|1 एक|1.5 डेढ़|2 दो|2.5 ढाई|3 तीन|4 चार|5 पांच पाँच|6 छह छः छे|7 सात|8 आठ|9 नौ|10 दस|11 ग्यारह|12 बारह|15 पंद्रह पन्द्रह|"
                   "20 बीस|25 पच्चीस|30 तीस|35 पैंतीस|40 चालीस|45 पैंतालीस|50 पचास|60 साठ|90 नब्बे"),
}
UNITS = {      # секунды | минуты | часы
    "ru": "секунда секунды секунд секунду сек|минута минуты минут минуту минутку минуток мин|час часа часов часик",
    "en": "second seconds sec secs|minute minutes min mins|hour hours hr hrs",
    "it": "secondo secondi sec|minuto minuti min|ora ore",
    "uk": "секунда секунди секунд секунду сек|хвилина хвилини хвилин хвилину хвилинку хвилинки хв|година години годин годину год",
    "pl": "sekunda sekundy sekund sekundę sek|minuta minuty minut minutę min|godzina godziny godzin godzinę godz",
    "de": "sekunde sekunden sek|minute minuten min|stunde stunden std", "fr": "seconde secondes sec|minute minutes min|heure heures",
    "es": "segundo segundos seg|minuto minutos min|hora horas", "pt": "segundo segundos seg|minuto minutos min|hora horas",
    "nl": "seconde seconden sec|minuut minuten minuutje minuutjes min|uur uren uurtje", "tr": "saniye sn|dakika dakikalık dk|saat saatlik",
    "cs": "sekunda sekundy sekund sekundu vteřina vteřiny vteřin vteřinu sek|minuta minuty minut minutu min|hodina hodiny hodin hodinu hod",
    "sv": "sekund sekunder sek|minut minuter min|timme timmar timma", "ro": "secundă secunde sec|minut minute min|oră ore",
    "hi": "सेकंड सेकेंड सेकण्ड|मिनट|घंटा घंटे घण्टा घण्टे",
}
SHORT = {"s": 1, "m": 60, "h": 3600, "с": 1, "м": 60, "ч": 3600}      # «5 s», «2h30»: только сразу после числа
NEED_NUMBER = {"ora", "ore", "saat", "год"}                              # ora — ещё и «сейчас», saat — «часы»
BACKWARDS = {"минут", "минуты", "часа", "часов", "хвилин", "хвилини", "годин", "години"}     # «минут пять»
LINKS = set("и с and a an of the e di d y et de und i і й та з en och și ve".split())
PLUS_HALF = _norm("साढ़े")
HALF = {       # «с половиной» и «половина»: и после числа, и сами по себе
    "ru": r"с\s+половиной|половин[ауы]", "en": r"half", "it": r"e\s+mezz[oa]|(?:una?\s+)?mezz[oa]?", "uk": r"з\s+половиною|половин[ау]",
    "pl": r"i\s+pół|pół", "de": r"(?:und\s+)?(?:eine?\s+)?halbe[nr]?", "fr": r"et\s+demie?|(?:une?\s+)?demie?", "es": r"y\s+medi[oa]|(?:una?\s+)?medi[oa]",
    "pt": r"e\s+mei[oa]|(?:uma?\s+)?mei[oa]", "nl": r"(?:en\s+)?een\s+hal(?:f|ve)|hal(?:f|ve)", "tr": r"buçuk", "cs": r"a\s+půl|půl",
    "sv": r"och\s+en\s+halvt?|(?:en\s+)?halvt?", "ro": r"și\s+(?:jumătate|jumate)|(?:o\s+)?jumătate",
}
FIXED = {      # устойчивые выражения -> секунды; длинные раньше коротких
    "ru": ((r"три\s+четверти\s+часа", 2700), (r"четверть\s+часа", 900), (r"полчас(?:а|ика)", 1800), (r"полминуты", 30)),
    "en": ((r"three\s+quarters\s+of\s+an\s+hour", 2700), (r"quarter\s+(?:of\s+an\s+)?hour", 900)),
    "it": ((r"tre\s+quarti\s+d'ora", 2700), (r"quarto\s+d'ora", 900)),
    "uk": ((r"чверть\s+години", 900), (r"півгодини", 1800), (r"півхвилини", 30)),
    "pl": ((r"trzy\s+kwadranse", 2700), (r"kwadrans", 900)),
    "de": ((r"dreiviertelstunde", 2700), (r"viertelstunde", 900)),
    "fr": ((r"trois\s+quarts\s+d'heure", 2700), (r"quart\s+d'heure", 900)),
    "es": ((r"tres\s+cuartos\s+de\s+hora", 2700), (r"cuarto\s+de\s+hora", 900)), "pt": ((r"quarto\s+de\s+hora", 900),),
    "nl": ((r"drie\s+kwartier", 2700), (r"kwartier", 900)), "tr": ((r"çeyrek\s+saat", 900),),
    "cs": ((r"tři\s+čtvrtě\s+hodiny", 2700), (r"čtvrt\s*hodin[auy]?", 900), (r"půlhodin[auy]", 1800)),
    "sv": ((r"tre\s+kvart", 2700), (r"en\s+kvart", 900), (r"halvtimm[ea]", 1800)),
    "ro": ((r"trei\s+sferturi\s+de\s+oră", 2700), (r"sfert\s+de\s+oră", 900)),
}
HAN = dict(zip("零〇一二三四五六七八九两兩", (0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 2, 2)))
SINO = dict(zip("일이삼사오육칠팔구", range(1, 10)))
NATIVE = dict(zip("한 두 세 네 다섯 여섯 일곱 여덟 아홉 열 스무 서른".split(), (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 20, 30)))
WIDE_TIME = re.compile(rf"(\d+(?:\.\d+)?|(?<![가-힣])(?:{'|'.join(NATIVE)}|[일이삼사오육칠팔구십]+|반)|[零〇一二三四五六七八九十两兩]+|半)\s*[个個]?\s*(半)?\s*"
                       r"(小时|小時|钟头|鐘頭|時間|시간|分钟|分鐘|分間|分|분|秒钟|秒|초|刻钟|刻鐘)\s*(半|반)?")


def _wide_number(s):
    if s in ("半", "반"):
        return .5
    if s in NATIVE:
        return NATIVE[s]
    if s[0].isdecimal():
        return float(s)
    digits, tens = {**HAN, **SINO}, re.split("[十십]", s)
    if len(tens) == 1:
        return digits.get(s)
    if len(tens) > 2 or any(len(p) > 1 for p in tens):
        return None
    return (digits[tens[0]] if tens[0] else 1) * 10 + (digits[tens[1]] if tens[1] else 0)


def _wide_seconds(t):
    total = 0
    for num, half, unit, tail in WIDE_TIME.findall(t):
        n = _wide_number(num)
        if n is None or unit == "分" and num in ("半", "十"):      # 半分 — «половина», 十分 — «достаточно»
            continue
        size = 900 if unit[0] == "刻" else 1 if unit[0] in "秒초" else 60 if unit[0] in "分분" else 3600
        total += (n + (.5 if half else 0) + (.5 if tail else 0)) * size
    return total or None


@functools.lru_cache(maxsize=64)
def _time_words(langs):
    nums, units = {}, {}
    for c in reversed(langs):               # основной язык последним: его слова главнее
        nums.update(NUMBERS.get(c, {}))
        units.update({_norm(w): s for s, part in zip((1, 60, 3600), UNITS.get(c, "").split("|")) for w in part.split()})
    if langs[0] == "uk":
        units.pop("час", None)              # по-украински это «время»
    rules = [(p, f" ={sec} ") for c in langs for p, sec in FIXED.get(c, ())] + [(HALF[c], " # ") for c in langs if c in HALF]
    return nums, units, [(re.compile(rf"(?<!{W})(?:{_norm(p)})(?!{W})"), sign) for p, sign in rules]


def parse_seconds(text, langs=BUILTIN):
    """«две с половиной минуты», «2 часа 30 минут», «5 s», «полчаса», «两个半小时» -> секунды или None.
    Число без единицы: до 10 — минуты, больше — секунды."""
    langs = tuple(langs)
    t = re.sub(r"(?<=\d),(?=\d)", ".", _norm(re.sub("[=#]", " ", str(text)).replace("½", " # ")))
    if any(c in WIDE for c in langs) and is_wide(t):
        found = _wide_seconds(t)
        if found:
            return found
    nums, units, rules = _time_words(langs)
    if "fr" in langs:
        t = re.sub(r"quatre[-\s]vingts?", "quatrevingt", t)
    for rx, sign in rules:
        t = rx.sub(sign, t)
    total = 0.0
    cur = last = bare = None          # число, ждущее единицу; последняя единица; число без единицы
    spoken = lone = plus = False      # число сказано словом; единица была без числа; «साढ़े» прибавит половину
    for tok in re.findall(rf"=\d+|#|\d+(?:\.\d+)?|(?:(?!\d)[\w{MARKS}])+(?:'(?:ять|ятнадцять|ятдесят|яносто))?", t):
        if tok[0] == "=":
            total, cur, last = total + int(tok[1:]), None, None
        elif tok == "#":
            if cur is not None:
                cur += .5
            elif last:
                total, last = total + last / 2, None
            else:
                cur, spoken = .5, True
                bare = cur if bare is None else bare
        elif tok[0].isdecimal() or tok in nums:
            word = not tok[0].isdecimal()
            v = nums[tok] if word else float(tok)
            if plus:
                v, plus = v + .5, False
            tens = word and spoken and cur is not None and cur >= 20 and cur % 10 == 0 and (v < 10 or v < 20 and cur in (60, 80))
            if tok == "hundred" and spoken and cur in range(1, 10):
                v, tens = cur * 100, True
            elif word and spoken and cur in (100, 200, 300, 400, 500, 600, 700, 800, 900) and v < 100:
                v, tens = v + cur, True
            else:
                v += cur if tens else 0         # двадцать пять, treinta y cinco, soixante-dix
            cur, spoken = v, word
            bare = v if bare is None or tens else bare
        elif cur is not None and (tok in units or tok in SHORT):
            last = units.get(tok) or SHORT[tok]
            total, cur, lone = total + cur * last, None, False
        elif units.get(tok, 0) > 1 and tok not in NEED_NUMBER:
            total, last, lone = total + units[tok], units[tok], tok in BACKWARDS
        elif tok == PLUS_HALF:
            plus = True
        elif tok not in LINKS:
            cur, last = None, None
    if cur is not None and last:            # «минут пять», «2h30», «2 минуты 30»
        total += (cur - 1) * last if lone else cur * 60 if last == 3600 else cur if last == 60 and cur >= 10 else 0
    if total:
        return total
    return None if bare is None else bare * 60 if bare <= 10 else bare
