"""Design tokens and SVG helpers shared by the profile generators.

Every asset is rendered twice, once per GitHub theme. Text and outlines are
neutral. Colour comes from six earthy pigments, each with a foreground and a
quiet tint to sit on.
"""
from html import escape
from pathlib import Path

OUT = Path(__file__).parent

THEMES = {
    "dark": {
        "text": "#ededec",
        "muted": "#a1a09a",
        "line": "#30343a",
        "track": "#20242a",
        "paper": "#f1e9dc",
        "gold": "#d3a954",
        "clay": ("#d98b6c", "#35241e"),
        "ochre": ("#d3a954", "#322a1a"),
        "sage": ("#93b88b", "#212d21"),
        "slate": ("#8fb0cf", "#1e2a37"),
        "plum": ("#c096b5", "#30232e"),
        "teal": ("#7fb3ac", "#1a2c2b"),
    },
    "light": {
        "text": "#1c1c1a",
        "muted": "#63625c",
        "line": "#dedfe0",
        "track": "#ebecec",
        "paper": "#fffdf8",
        "gold": "#dda63a",  # fills only, too light for text
        "clay": ("#b4573a", "#f6e2d7"),
        "ochre": ("#96680f", "#f7eac9"),
        "sage": ("#4a7a48", "#e0ecdb"),
        "slate": ("#41678c", "#dce7f1"),
        "plum": ("#7d4f73", "#f0e1ec"),
        "teal": ("#33736e", "#d8ebe7"),
    },
}

# An SVG inside <img> cannot load web fonts, so both stacks are system fonts.
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace"

RADIUS = 10

# Transparent strip under each card, so wrapped rows do not touch.
GUTTER = 6


def text(x, y, content, size, fill, *, font=SANS, weight=400, anchor="start", spacing=None):
    tracking = f' letter-spacing="{spacing}"' if spacing else ""
    return (
        f'<text x="{x}" y="{y}" font-family="{font}" font-size="{size}" font-weight="{weight}" '
        f'fill="{fill}" text-anchor="{anchor}"{tracking} xml:space="preserve">{escape(str(content))}</text>'
    )


def panel(width, height, theme, x=0, y=0):
    """1px outline, inset by half a pixel so it stays crisp. It has no fill, so the
    card sits on whatever background the reader's GitHub theme uses."""
    return (
        f'<rect x="{x + .5}" y="{y + .5}" width="{width - 1}" height="{height - 1}" rx="{RADIUS}" '
        f'fill="none" stroke="{theme["line"]}"/>'
    )


def motion(rules, keyframes):
    """Scope animation to readers who allow it. The resting state drawn in the SVG
    is always the finished picture, so nothing is lost without motion."""
    return (f"<style>@media (prefers-reduced-motion: no-preference) {{{rules}}}\n{keyframes}</style>")


def staged(name, starts, seconds, hidden, leave=80):
    """Looping group: items enter one after another and all leave together.

    Each item gets its own keyframes on one shared clock. Using animation-delay
    instead would stagger the exit too. starts and leave are cycle percentages.
    """
    rules = f".{name}{{animation:{seconds}s cubic-bezier(0.23, 1, 0.32, 1) infinite}}"
    frames = ""
    for i, start in enumerate(starts):
        rules += f".{name}{i}{{animation-name:{name}{i}}}"
        frames += (f"@keyframes {name}{i}{{0%,{start:.1f}%{{opacity:0;transform:{hidden}}}"
                   f"{start + 7:.1f}%,{leave}%{{opacity:1;transform:none}}{leave + 5}%,100%{{opacity:0;transform:none}}}}")
    return rules, frames


def wrap(content, limit):
    lines, current = [], ""
    for word in content.split():
        candidate = f"{current} {word}".strip()
        if current and len(candidate) > limit:
            lines.append(current)
            current = word
        else:
            current = candidate
    return [*lines, current]


def mix(start, end, amount):
    """Blend two #rrggbb colours; amount 0 returns start, 1 returns end."""
    a, b = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (start, end))
    return "#" + "".join(f"{round(p + (q - p) * amount):02x}" for p, q in zip(a, b))


def save(name, width, height, title, draw):
    """Render draw(theme) for both themes into <name>-dark.svg and <name>-light.svg."""
    for theme_name, theme in THEMES.items():
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'width="{width}" height="{height}" role="img">\n'
            f"<title>{escape(title)}</title>\n{draw(theme)}\n</svg>\n"
        )
        (OUT / f"{name}-{theme_name}.svg").write_text(svg, encoding="utf-8")
