import os, random
import arabic_reshaper
from bidi.algorithm import get_display
from kivy.app import App
from kivy.animation import Animation
from kivy.core.text import Label as CoreLabel, LabelBase
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.utils import get_color_from_hex as hx
import game

LabelBase.register("ar", "assets/font.ttf")
BG, TEAL, GOLD, CARD, GREEN, RED, GREY = map(
    hx, ["#0B2B33", "#12877F", "#F2B950", "#16424C", "#2E9E5B", "#C8524A", "#53676D"])

def shape(s):
    return get_display(arabic_reshaper.reshape(s))

def wrap(text, width, size):
    """نلف السطور قبل عكس اتجاهها حتى لا ينقلب ترتيبها."""
    m = CoreLabel(font_name="ar", font_size=size)
    lines = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split():
            trial = f"{cur} {word}".strip()
            if cur and m.get_extents(shape(trial))[0] > width:
                lines.append(cur); cur = word
            else:
                cur = trial
        lines.append(cur)
    return "\n".join(shape(x) for x in lines)

def label(text, size=17, color=(1, 1, 1, 1)):
    w = Label(font_name="ar", font_size=sp(size), color=color, halign="center", size_hint_y=None)
    def fit(*_):
        w.text = wrap(text, max(w.width - dp(12), dp(50)), sp(size))
        w.texture_update()
        w.height = w.texture_size[1] + dp(12)
    w.bind(width=fit); fit()
    return w

class Card(Button):
    def __init__(self, text, on_tap=None, bg=CARD, **kw):
        super().__init__(font_name="ar", font_size=sp(17), halign="center", valign="middle",
                         background_normal="", background_down="", background_color=(0, 0, 0, 0),
                         size_hint_y=None, height=dp(72), **kw)
        self.raw, self.bg = text, bg
        self.bind(pos=self.draw, size=self.draw)
        if on_tap:
            self.bind(on_release=lambda *_: on_tap(self))
    def draw(self, *_):
        self.text = wrap(self.raw, max(self.width - dp(24), dp(50)), self.font_size)
        self.text_size = self.size
        self.canvas.before.clear()
        with self.canvas.before:
            Color(*self.bg)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(18)])

def model(name, height):
    """صورة مجسم 3D."""
    return Image(source=f"assets/{name}.png", size_hint_y=None, height=dp(height))

class Robot(Image):
    """دكتور بين: مجسم 3D يطفو ويتفاعل."""
    def __init__(self, mood="happy", **kw):
        super().__init__(source=f"assets/{mood}.png", size_hint_y=None, height=dp(130), **kw)
        up = Animation(height=dp(138), d=1.2, t="in_out_sine")
        self.float = up + Animation(height=dp(130), d=1.2, t="in_out_sine")
        self.float.repeat = True
        self.float.start(self)
    def react(self, mood):
        self.source = f"assets/{mood}.png"

class PharmaAcademy(App):
    title = "دليلي"

    def build(self):
        Window.clearcolor = BG
        Window.softinput_mode = "below_target"
        self.drugs = game.load_drugs()
        self.save_path = os.path.join(self.user_data_dir, "save.json")
        self.data = game.load_save(self.save_path)
        self.root_box = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
        Window.bind(on_keyboard=self.on_back)
        self.home()
        return self.root_box

    def on_back(self, _w, key, *_):
        if key == 27 and not self.at_home:
            self.home()
            return True
        return False

    def page(self, message, mood="happy"):
        self.at_home = False
        self.root_box.clear_widgets()
        self.robot = Robot(mood)
        self.root_box.add_widget(self.robot)
        self.bubble = BoxLayout(size_hint_y=None)
        self.bubble.bind(minimum_height=self.bubble.setter("height"))
        self.say(message)
        self.root_box.add_widget(self.bubble)
        body = BoxLayout(orientation="vertical", spacing=dp(10), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))
        scroll = ScrollView(); scroll.add_widget(body)
        self.root_box.add_widget(scroll)
        return body

    def say(self, text):
        self.bubble.clear_widgets()
        self.bubble.add_widget(label(f"دكتور بين: {text}", 16, GOLD))

    def home(self, *_):
        body = self.page("أهلاً بك يا بطل! اختر مرحلتك وابدأ الرحلة.")
        self.at_home = True
        body.add_widget(label(f"دليلي\nنقاطك: {self.data['xp']}", 20))
        for i, (name, _) in enumerate(game.STAGES):
            is_open = i <= self.data["unlocked"]
            body.add_widget(model(f"stage{i}", 110))
            body.add_widget(Card(f"المرحلة {i+1}: {name}" + ("" if is_open else " (مغلقة)"),
                                 (lambda _b, i=i: self.start(i)) if is_open else None,
                                 TEAL if is_open else GREY))
        body.add_widget(Card("دليل الأدوية", self.guide, CARD))

    def start(self, i):
        self.stage, self.queue = i, game.questions(i, self.drugs)
        self.n, self.hearts, self.score = 0, 3, 0
        self.ask()

    def ask(self):
        q, right, w1, w2, why = self.queue[self.n]
        body = self.page(f"سؤال {self.n+1} من {len(self.queue)}. المحاولات: {self.hearts}")
        body.add_widget(model(f"stage{self.stage}", 90))
        body.add_widget(label(q, 20))
        options = [right, w1, w2]; random.shuffle(options)
        self.cards, self.answered = [], False
        for text in options:
            card = Card(text, lambda b: self.answer(b, right, why))
            self.cards.append(card); body.add_widget(card)
        self.body = body

    def answer(self, card, right, why):
        if self.answered:
            return
        self.answered = True
        ok = card.raw == right
        for c in self.cards:
            if c.raw == right: c.bg = GREEN
            elif c is card: c.bg = RED
            c.draw()
        if ok: self.score += 1
        else: self.hearts -= 1
        self.robot.react("happy" if ok else "sad")
        self.say(("أحسنت! " if ok else "لا بأس، حاول مجدداً. ") + why)
        self.body.add_widget(Card("التالي", self.next, GOLD, color=BG))

    def next(self, *_):
        self.n += 1
        if self.hearts and self.n < len(self.queue):
            return self.ask()
        won = self.hearts > 0
        if won:
            self.data["xp"] += self.score * 10
            self.data["unlocked"] = max(self.data["unlocked"], min(self.stage + 1, len(game.STAGES) - 1))
            game.write_save(self.save_path, self.data)
        body = self.page("مبروك! اجتزت المرحلة." if won else "انتهت المحاولات. أنا واثق أنك ستنجح.",
                         "happy" if won else "sad")
        body.add_widget(model(f"stage{self.stage}", 150))
        body.add_widget(label(f"إجاباتك الصحيحة: {self.score}", 20))
        if not won:
            body.add_widget(Card("أعد المرحلة", lambda _b: self.start(self.stage), TEAL))
        body.add_widget(Card("الخريطة", self.home))

    def guide(self, *_):
        body = self.page("اكتب اسم الدواء بالإنجليزية أو المادة الفعالة ثم اضغط بحث. الأسعار استرشادية.")
        box = TextInput(multiline=False, size_hint_y=None, height=dp(48), font_name="ar",
                        hint_text="Panadol")
        results = BoxLayout(orientation="vertical", spacing=dp(8), size_hint_y=None)
        results.bind(minimum_height=results.setter("height"))
        def find(*_):
            results.clear_widgets()
            found = game.search(self.drugs, box.text)
            for d in found:
                results.add_widget(label(
                    f"{d['commercial_name_en']}\n{d['scientific_name']}\nالسعر: {d['price_egp']} ج", 15))
            if not found:
                results.add_widget(label("لا توجد نتائج"))
        box.bind(on_text_validate=find)
        for w in (model("stage1", 100), box, Card("بحث", find, TEAL), results, Card("رجوع", self.home)):
            body.add_widget(w)

if __name__ == "__main__":
    PharmaAcademy().run()
