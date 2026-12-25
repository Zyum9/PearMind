"""Шаблоны: готовые просьбы с пропусками. Встроенные живут на странице (web/features/templates.js), здесь — только свои.

Пропуск в тексте — [подпись] или [подпись|пример]. Заполняет и отправляет его человек на странице:
модель может лишь показать страницу, но не запустить и не изменить шаблон.
"""
import re
import secrets

from ..core import Refused
from . import Base

MAX, NAME_MAX, TEXT_MAX = 60, 60, 2000
KINDS = ("ask", "auto", "build")
OPEN = re.compile(r"(?:(?:открой|покажи) (?:мне )?(?:мои |все )?шаблоны"
                  r"|(?:open|show) (?:me )?(?:my |the |all )?templates"
                  r"|(?:apri|mostra|mostrami) (?:i )?(?:miei )?(?:template|modelli di richiesta))")
ONE = re.compile(r"(?:(?:открой|покажи|возьми) )?шаблон (.+)|(?:(?:open|show|use) )?(?:the |my )?template (.+)|(?:(?:apri|mostra|usa) )?(?:il )?template (.+)")


def key(s):
    return " ".join(re.sub(r"[^\w\s]", " ", s.lower().replace("ё", "е")).split())


class Feature(Base):
    id = "templates"
    TOOLS = {"show_templates": '{"type":"show_templates"}   open the page with ready-made request templates; only when the user asks to see templates'}
    STR = {
        "empty": {"ru": "Напишите название и текст шаблона.", "en": "Write a name and the text of the template.", "it": "Scrivi un nome e il testo del template."},
        "gone": {"ru": "Этого шаблона больше нет.", "en": "That template no longer exists.", "it": "Questo template non esiste più."},
        "dup": {"ru": "Шаблон с таким названием уже есть.", "en": "There is already a template with this name.", "it": "Esiste già un template con questo nome."},
        "full": {"ru": "Больше шаблонов не поместится. Удалите лишний.", "en": "There is no room for more templates. Delete one first.",
                 "it": "Non c’è posto per altri template. Eliminane uno."},
        "shown": {"ru": "Открываю шаблоны.", "en": "Here are the templates.", "it": "Ecco i template."},
        "one": {"ru": "Открываю шаблон «{x}».", "en": "Opening the template “{x}”.", "it": "Apro il template «{x}»."},
    }

    def __init__(self, core):
        super().__init__(core)
        self.show = dict(n=0, id="")            # n растёт с каждой просьбой голосом: по нему страница понимает, что её зовут
        self.items = self._read()

    def _read(self):
        """Файл могли поправить руками: берём только целые записи."""
        data, out = self.load([]), {}
        for x in data if isinstance(data, list) else []:
            if isinstance(x, dict) and x.get("kind") in KINDS and all(isinstance(x.get(k), str) and x[k].strip() for k in ("id", "name", "text")):
                out[x["id"][:16]] = dict(id=x["id"][:16], name=" ".join(x["name"].split())[:NAME_MAX], text=x["text"].strip()[:TEXT_MAX], kind=x["kind"])
        return list(out.values())[:MAX]

    def snapshot(self):
        with self.lock:
            return dict(items=[dict(x) for x in self.items], show=dict(self.show), text_max=TEXT_MAX, name_max=NAME_MAX)

    # ---------- страница ----------
    def do_save(self, id="", name="", text="", kind="ask"):
        if not all(isinstance(x, str) for x in (id, name, text)) or kind not in KINDS:
            raise ValueError("недопустимое значение")
        name, text = " ".join(name.split())[:NAME_MAX].strip(), text.replace("\r\n", "\n").strip()[:TEXT_MAX].strip()
        if not name or not text:
            raise Refused(self.tr("empty"))
        with self.lock:
            old = next((x for x in self.items if x["id"] == id), None) if id else None
            if id and not old:
                raise Refused(self.tr("gone"))
            if any(x is not old and x["name"].casefold() == name.casefold() for x in self.items):
                raise Refused(self.tr("dup"))
            if not old and len(self.items) >= MAX:
                raise Refused(self.tr("full"))
            new = dict(id=id or secrets.token_hex(4), name=name, text=text, kind=kind)
            items = [new if x is old else x for x in self.items] if old else [new, *self.items]
            self.save(items)                    # сначала диск: при ошибке записи список на странице не изменится
            self.items = items
        self.push()
        return dict(id=new["id"])

    def do_delete(self, id=""):
        with self.lock:
            items = [x for x in self.items if x["id"] != id]
            if len(items) == len(self.items):
                return
            self.save(items)
            self.items = items
        self.push()

    # ---------- голос и модель ----------
    def call_page(self, id=""):
        with self.lock:
            self.show = dict(n=self.show["n"] + 1, id=id)
        self.push()

    def match(self, text):
        if len(text) > 120:
            return False
        k = key(text)
        if OPEN.fullmatch(k):
            self.call_page()
            self.say(self.tr("shown"))
            return True
        m = ONE.fullmatch(k)                    # «шаблон …» — только точное имя своего шаблона, иначе это обычный вопрос
        name = next((g for g in m.groups() if g), "") if m else ""
        x = next((x for x in self.items if key(x["name"]) == name), None) if name else None
        if not x:
            return False
        self.call_page(x["id"])
        self.say(self.tr("one", x=x["name"]))
        return True

    def tool_show_templates(self, a):
        self.call_page()
        return self.ok(self.tr("shown"))
