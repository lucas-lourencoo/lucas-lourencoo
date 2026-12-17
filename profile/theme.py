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
        # Extra hues for shell syntax only.
        "host": "#7cc4bd",
        "string": "#dcb56a",
        "flag": "#dd8fa6",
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
        "host": "#1f7a73",
        "string": "#8f6108",
        "flag": "#b23a63",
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


def typed(x, y, parts, size, cursor, *, delay=.5, pace=.06, every=None):
    """Monospace text typed one character at a time, with a block cursor.

    An SVG animates from page load even while it is off screen, so text further down
    would finish unseen. Pass every (seconds) to erase and retype it on a cycle.

    parts is a list of (content, fill, weight). textLength pins the width, so each
    step reveals exactly one character whichever monospace font the reader has.
    """
    count = sum(len(content) for content, _, _ in parts)
    advance = size * .602
    width, seconds = count * advance, count * pace
    spans = "".join(f'<tspan fill="{fill}" font-weight="{weight}">{escape(content)}</tspan>' for content, fill, weight in parts)
    hidden, shown = "inset(-20% 100% -20% 0)", "inset(-20% 0 -20% 0)"
    back = f"translateX(-{width:.1f}px)"
    if every:
        start, end, erase = delay / every * 100, (delay + seconds) / every * 100, (1 - .4 / every) * 100

        def cycle(name, prop, before, after):
            step = f"animation-timing-function:steps({count})"
            return (f"@keyframes {name}{{0%{{{prop}:{before}}}{start:.2f}%{{{prop}:{before};{step}}}"
                    f"{end:.2f}%{{{prop}:{after}}}{erase:.2f}%{{{prop}:{after};{step}}}100%{{{prop}:{before}}}}}")

        rules = f".typed{{animation:type {every}s linear infinite}}.cursor{{animation:move {every}s linear infinite,blink 1.2s steps(1) {delay}s infinite}}"
        frames = cycle("type", "clip-path", hidden, shown) + cycle("move", "transform", back, "translateX(0)")
    else:
        timing = f"{seconds:.2f}s steps({count}) {delay}s both"
        rules = f".typed{{animation:type {timing}}}.cursor{{animation:move {timing},blink 1.2s steps(1) {delay + seconds + .3:.2f}s infinite}}"
        frames = f"@keyframes type{{from{{clip-path:{hidden}}}to{{clip-path:{shown}}}}}@keyframes move{{from{{transform:{back}}}}}"
    style = motion(rules, frames + "@keyframes blink{60%{opacity:0}}")
    return (f'{style}<text class="typed" x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" '
            f'textLength="{width:.1f}" xml:space="preserve">{spans}</text>'
            f'<rect class="cursor" x="{x + width + 4:.1f}" y="{y - size * .88:.1f}" width="{size * .5:.1f}" '
            f'height="{size * 1.1:.1f}" rx="1" fill="{cursor}"/>')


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
