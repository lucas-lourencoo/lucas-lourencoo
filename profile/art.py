"""Animated illustrations: wide scenes for the project cards, small ones for the About facts.

A card may be scrolled into view at any moment, so the scenes loop: the action
takes the first part of the cycle and the finished picture rests for the remainder.
Only transform and opacity move, except for the score ring's stroke.
"""
from theme import MONO, SANS, THEMES, mix, motion, staged, text

WIDTH, HEIGHT = 412, 140
EASE = "cubic-bezier(0.23, 1, 0.32, 1)"


def rect(x, y, w, h, fill, rx=0, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" {extra}/>'


def fast_copy(t, ink, tint):
    """The shortcut is pressed, the URL is selected and the toast confirms it."""
    soft = mix(tint, ink, .3)
    style = motion(
        f".key{{animation:key 6s {EASE} infinite}} .sel{{animation:sel 6s {EASE} infinite}}"
        f".toast{{animation:toast 6s {EASE} infinite}}",
        "@keyframes key{0%,8%,16%,100%{transform:none}11%{transform:translateY(3px)}}"
        "@keyframes sel{0%,10%{opacity:0}13%,80%{opacity:1}86%,100%{opacity:0}}"
        "@keyframes toast{0%,13%{opacity:0;transform:translateY(8px)}19%,80%{opacity:1;transform:none}"
        "86%,100%{opacity:0;transform:none}}")
    keys, x = [], 60
    for label, width in (("Ctrl", 52), ("Shift", 60), ("U", 36)):
        keys.append(rect(x, 89, width, 30, soft, 7)
                    + f'<g class="key">{rect(x, 85, width, 30, t["paper"], 7)}'
                    + text(x + width / 2, 105, label, 14, "#3a3530", weight=500, anchor="middle") + "</g>")
        x += width + 8
    return style + rect(60, 28, 292, 38, t["paper"], 19) + \
        rect(80, 37, 226, 20, soft, 4, 'class="sel" opacity=".55"') + \
        text(84, 52, "github.com/lucas-lourencoo", 14, "#3a3530", font=MONO) + "".join(keys) + \
        f'<g class="toast">{rect(250, 85, 102, 30, ink, 15)}' + \
        text(301, 105, "Copied", 14, tint, weight=600, anchor="middle") + "</g>"


def devroast(t, ink, tint):
    """The review underlines the bad line, then the score lands."""
    soft = mix(tint, ink, .38)
    arc = 2 * 3.14159 * 34
    style = motion(
        f".bad{{animation:bad 7s {EASE} infinite}} .arc{{animation:arc 7s {EASE} infinite}}"
        f".score{{animation:score 7s {EASE} infinite;transform-box:fill-box;transform-origin:center}}",
        "@keyframes bad{0%,8%{opacity:0}13%,88%{opacity:1}94%,100%{opacity:0}}"
        f"@keyframes arc{{0%,16%{{stroke-dashoffset:{arc * .2:.1f}}}30%,88%{{stroke-dashoffset:0}}94%,100%{{stroke-dashoffset:{arc * .2:.1f}}}}}"
        "@keyframes score{0%,18%{opacity:0;transform:scale(.9)}26%,88%{opacity:1;transform:none}94%,100%{opacity:0;transform:none}}")
    lines = [(0, 84, soft), (16, 124, soft), (16, 104, ink), (16, 66, soft), (0, 28, soft)]
    code = "".join(rect(60 + x, 30 + i * 18, w, 8, fill, 4) for i, (x, w, fill) in enumerate(lines))
    wave = "M76 79" + " q3 -4 6 0 t6 0" * 8 + " q3 -4 6 0"
    return style + code + \
        f'<path class="bad" d="{wave}" fill="none" stroke="{ink}" stroke-width="2" stroke-linecap="round"/>' + \
        f'<circle cx="304" cy="70" r="34" fill="none" stroke="{soft}" stroke-opacity=".5" stroke-width="8"/>' + \
        f'<circle class="arc" cx="304" cy="70" r="34" fill="none" stroke="{ink}" stroke-width="8" stroke-linecap="round" ' \
        f'stroke-dasharray="{arc * .2:.1f} {arc:.1f}" transform="rotate(-90 304 70)"/>' + \
        f'<g class="score">{text(304, 79, "2", 26, ink, weight=700, anchor="middle")}</g>'


def codbar_printer(t, ink, tint):
    """A label feeds out of the printer."""
    soft = mix(tint, ink, .4)
    style = motion(
        ".label{animation:feed 6s linear infinite}",
        "@keyframes feed{0%,4%{transform:translateY(-92px);opacity:1}14%,17%{transform:translateY(-46px)}"
        "28%,88%{transform:none;opacity:1}93%{transform:none;opacity:0}94%,100%{transform:translateY(-92px);opacity:0}}")
    bars, x = [], 160
    for i, width in enumerate((3, 2, 5, 2, 3, 6, 2, 4, 2, 5, 3, 2, 6, 2, 3)):
        bars.append(rect(x, 60, width, 38, "#3a3530"))
        x += width + (2 if i % 3 else 4)
    return style + '<clipPath id="slot"><rect x="120" y="46" width="172" height="94"/></clipPath>' + \
        rect(110, 18, 192, 34, t["gold"], 8) + f'<circle cx="284" cy="32" r="3.5" fill="{tint}"/>' + \
        rect(132, 42, 148, 5, mix(t["gold"], "#000000", .4), 2.5) + \
        f'<g clip-path="url(#slot)"><g class="label">{rect(146, 40, 120, 86, t["paper"], 3)}{"".join(bars)}' + \
        text(206, 115, "LOT 0427", 14, "#3a3530", font=MONO, anchor="middle") + "</g></g>" + \
        rect(96, 130, 220, 3, soft, 1.5)


def upload_ai(t, ink, tint):
    """Sound on the left becomes lines of text on the right."""
    soft = mix(tint, ink, .38)
    heights = (18, 34, 52, 30, 64, 78, 46, 60, 36, 70, 48, 26, 40, 20)
    lines = (132, 112, 126, 74)
    enter, frames = staged("line", (6, 14, 21, 27), 6, "scaleX(.2)")
    rules = [".bar{animation:wave 1.1s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:center}",
             ".line{transform-box:fill-box;transform-origin:left}", enter]
    rules += [f".b{i}{{animation-delay:-{(i * 37 % 110) / 100}s}}" for i in range(len(heights))]
    style = motion("".join(rules),
                   "@keyframes wave{from{transform:scaleY(.45)}to{transform:scaleY(1)}}" + frames)
    bars = "".join(rect(52 + i * 10, 70 - h / 2, 5, h, ink, 2.5, f'class="bar b{i}"') for i, h in enumerate(heights))
    written = "".join(rect(224, 38 + i * 19, w, 8, ink if i == 0 else soft, 4, f'class="line line{i}"') for i, w in enumerate(lines))
    return style + bars + written


PILGRIM = {
    "body": [
        "...hhh..",
        "..hhhhh.",
        "...sss..",
        "ppp.ss..",
        "ppprrrr.",
        "ppprrrss",
        "ppprrrr.",
        ".pprrrr.",
        "...rrrr.",
    ],
    "step_a": ["...b..b.", "..bb..bb"],
    "step_b": ["....bb..", "....bbb."],
}


def peregrino(t, ink, tint):
    """The pilgrim carries the burden towards the lit gate."""
    size = 5
    soft = mix(tint, ink, .28)
    colors = {"h": t["gold"], "s": "#d9a583", "p": "#8a5a3c", "r": ink, "b": "#a8744f"}

    def sprite(rows, top):
        return "".join(rect(x * size, (top + y) * size, size, size, colors[c], 0, 'shape-rendering="crispEdges"')
                       for y, row in enumerate(rows) for x, c in enumerate(row) if c != ".")

    style = motion(
        ".walk{animation:walk 11s linear infinite} .a{animation:step .56s steps(1) infinite}"
        ".b{animation:step .56s steps(1) -.28s infinite} .glow{animation:glow 3.2s ease-in-out infinite alternate}",
        "@keyframes walk{0%{transform:translateX(-150px);opacity:0}5%{opacity:1}86%{opacity:1}93%,100%{transform:translateX(92px);opacity:0}}"
        "@keyframes step{0%{opacity:1}50%{opacity:0}}"
        "@keyframes glow{from{opacity:.35}to{opacity:.75}}")
    light = t["gold"]
    hills = (f'<path d="M0 118 V92 H30 V82 H70 V72 H120 V82 H150 V92 H200 V82 H235 V66 H285 V82 H330 V92 H412 V118Z" '
             f'fill="{soft}" shape-rendering="crispEdges"/>')
    gate = (f'<g class="glow" opacity=".6">{rect(316, 38, 60, 80, light, 0, "fill-opacity=\'.35\'")}</g>'
            + rect(326, 48, 40, 70, mix(ink, "#1a1418", .45)) + rect(334, 58, 24, 60, light))
    stones = "".join(rect(x, 126, w, 4, soft) for x, w in ((24, 20), (84, 10), (140, 25), (206, 10), (262, 20), (330, 15), (376, 10)))
    return style + hills + gate + rect(0, 118, WIDTH, 22, mix(tint, ink, .14)) + stones + \
        '<g transform="translate(210 63)"><g class="walk">' + sprite(PILGRIM["body"], 0) + \
        f'<g class="a">{sprite(PILGRIM["step_a"], 9)}</g><g class="b" opacity="0">{sprite(PILGRIM["step_b"], 9)}</g></g></g>'


def escala_meod(t, ink, tint):
    """The schedule fills in, one Saturday at a time, around the person who is away."""
    soft = mix(tint, ink, .3)
    people = [t["teal"][0], t["clay"][0], t["gold"], t["slate"][0], t["plum"][0]]
    rows = ((0, 1, 2, 3), (4, 0, 3, 1), (2, 3, None, 0))
    cells, starts = [], []
    for column in range(4):
        x = 116 + column * 60
        cells.append(text(x, 34, f"Sat {5 + column * 7}", 14, ink, font=SANS, weight=600, anchor="middle"))
        for row in range(3):
            y, person = 56 + row * 28, rows[row][column]
            cells.append(rect(x - 23, y - 11, 46, 22, soft, 11, 'fill-opacity=".55"'))
            if person is None:
                cells.append(f'<path d="M{x - 4} {y - 4} l8 8 m0 -8 l-8 8" stroke="{ink}" stroke-width="2" stroke-linecap="round"/>')
                continue
            cells.append(f'<g class="p p{len(starts)}">{rect(x - 23, y - 11, 46, 22, people[person], 11)}</g>')
            starts.append(4 + column * 5 + row)
    rules, frames = staged("p", starts, 7, "scale(.92)")
    style = motion(rules + ".p{transform-box:fill-box;transform-origin:center}", frames)
    return style + "".join(cells)


# --- About facts, drawn in a 96 by 112 panel -----------------------------------

def interviewer(t, ink, tint):
    """Gloria is typing the next question."""
    style = motion(
        ".dot{animation:dot 2.4s ease-in-out infinite}",
        "@keyframes dot{0%,45%,100%{transform:none;opacity:.55}18%{transform:translateY(-4px);opacity:1}}")
    dots = "".join(f'<circle class="dot" style="animation-delay:{i * .16:.2f}s" cx="{36 + i * 12}" cy="54" r="3.6" fill="{tint}"/>' for i in range(3))
    star = "M74 18C75 24.500 77.500 27 84 28C77.500 29 75 31.500 74 38C73 31.500 70.500 29 64 28C70.500 27 73 24.500 74 18Z"
    return (style + rect(18, 36, 60, 36, ink, 11) + f'<path d="M28 68V83L44 70Z" fill="{ink}"/>' + dots
            + f'<path d="{star}" fill="{t["paper"] if t is THEMES["dark"] else ink}" stroke="{tint}" stroke-width="3" paint-order="stroke"/>')


def card_and_map(t, ink, tint):
    """A bank card for the payment system, with a pin for the maps."""
    style = motion(
        f".pin{{animation:pin 6s {EASE} infinite}}",
        "@keyframes pin{0%,6%{transform:translateY(-12px);opacity:0}14%,92%{transform:none;opacity:1}100%{transform:none;opacity:0}}")
    soft = mix(ink, tint, .45)
    return (style + rect(14, 42, 60, 40, ink, 7) + rect(14, 51, 60, 7, soft) + rect(21, 67, 16, 7, tint, 2)
            + f'<g transform="translate(68 60)"><g class="pin"><path d="M0 0C-6-8-11-13-11-20A11 11 0 1 1 11-20C11-13 6-8 0 0Z" '
              f'fill="{t["paper"] if t is THEMES["dark"] else ink}" stroke="{tint}" stroke-width="4" paint-order="stroke"/><circle cy="-20" r="4.2" fill="{tint}"/></g></g>')


def graduation(t, ink, tint):
    """The tassel swings from the corner of the cap."""
    style = motion(
        ".tassel{animation:tassel 3.2s ease-in-out infinite alternate;transform-origin:78px 49px}",
        "@keyframes tassel{from{transform:rotate(9deg)}to{transform:rotate(-9deg)}}")
    cord = t["paper"] if t is THEMES["dark"] else mix(ink, tint, .35)
    return (style + f'<path d="M30 54V70C30 79 66 79 66 70V54Z" fill="{mix(ink, tint, .4)}"/><path d="M48 32L82 48L48 64L14 48Z" fill="{ink}"/>'
            + f'<g class="tassel"><path d="M78 49V68" stroke="{cord}" stroke-width="2.4" stroke-linecap="round"/>{rect(74.5, 67, 7, 11, cord, 2.5)}</g>')


def greetings(t, ink, tint):
    """The same hello in three languages, one after another."""
    words = ("Olá", "Hola", "Hello")
    frames = ("@keyframes hi0{0%,29%{opacity:1;transform:none}33%,96%{opacity:0;transform:translateY(5px)}100%{opacity:1;transform:none}}"
              "@keyframes hi1{0%,33%{opacity:0;transform:translateY(5px)}37%,62%{opacity:1;transform:none}66%,100%{opacity:0;transform:none}}"
              "@keyframes hi2{0%,66%{opacity:0;transform:translateY(5px)}70%,92%{opacity:1;transform:none}96%,100%{opacity:0;transform:none}}")
    style = motion("".join(f".hi{i}{{animation:hi{i} 9s {EASE} infinite}}" for i in range(3)), frames)
    said = "".join(f'<g class="hi{i}"{" opacity=\'0\'" if i else ""}>{text(48, 59, word, 17, tint, weight=700, anchor="middle")}</g>' for i, word in enumerate(words))
    return style + rect(14, 34, 68, 38, ink, 12) + f'<path d="M68 68V84L52 70Z" fill="{ink}"/>' + said
