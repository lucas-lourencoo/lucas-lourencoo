"""Design tokens and SVG helpers shared by the profile generators.

Every asset is rendered twice, once per GitHub theme. Colour is reserved for
activity data; everything else is neutral.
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
        "accent": "#8fa88a",
    },
    "light": {
        "text": "#1c1c1a",
        "muted": "#63625c",
        "line": "#dedfe0",
        "track": "#ebecec",
        "accent": "#5c7a58",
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
