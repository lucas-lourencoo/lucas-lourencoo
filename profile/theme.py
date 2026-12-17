"""Design tokens and SVG helpers shared by the profile generators.

Every asset is rendered twice, once per GitHub theme. Text and outlines are
neutral. Colour comes from the portfolio's lime and violet, each with a
foreground and a quiet tint to sit on.
"""
from html import escape
from pathlib import Path

OUT = Path(__file__).parent

# Dark values are the portfolio's own tokens (negotech.com.br). The site has no
# light theme, so the light column darkens lime and violet until they read as text.
THEMES = {
    "dark": {
        "text": "#f2f1ed",
        "muted": "#a09fa7",
        "line": "#29292f",
        "surface": "#111113",
        "track": "#222227",
        "paper": "#f2f1ed",
        "accent": "#c7ff5e",  # full strength, for one small detail per image
        "lime": ("#b2cf76", "#191c14"),
        "violet": ("#9092ff", "#181824"),
        "plain": ("#c8c6cd", "#19191d"),
    },
    "light": {
        "text": "#151518",
        "muted": "#5f5e66",
        "line": "#dddce1",
        "surface": "#ffffff",
        "track": "#ebeaee",
        "paper": "#ffffff",
        "accent": "#b4ea4c",  # fills only, too light for text
        "lime": ("#4f7010", "#eff6dd"),
        "violet": ("#5153c8", "#ebebfb"),
        "plain": ("#4b4a52", "#f2f1ed"),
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


def panel(width, height, theme, filled=True):
    """1px outline, inset by half a pixel so it stays crisp."""
    return (
        f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="{RADIUS}" '
        f'fill="{theme["surface"] if filled else "none"}" stroke="{theme["line"]}"/>'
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
