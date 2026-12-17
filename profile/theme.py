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

# Section headings imitate a terminal, so they have their own syntax colours.
SHELL = {
    "dark": {"user": "#b2cf76", "host": "#7cc4bd", "path": "#9a9cf0", "string": "#dcb56a", "flag": "#dd8fa6",
             "command": "#f2f1ed", "muted": "#8b8a92"},
    "light": {"user": "#4f7010", "host": "#1f7a73", "path": "#5153c8", "string": "#8f6108", "flag": "#b23a63",
              "command": "#151518", "muted": "#6b6a72"},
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


def typed(x, y, lines, size, cursor, *, pause=.8, pace=.085, hold=5.0):
    """Monospace lines typed, held and erased in turn, forever, with a block cursor.

    It loops because GitHub keeps images hidden until its own script has run, and an
    SVG animates even while hidden or off screen, so a single run would go unseen.

    Each line is a list of (content, fill, weight). textLength pins the width, so each
    step reveals exactly one character whichever monospace font the reader has.
    Without motion, the first line is shown complete.
    """
    advance = size * .602
    counts = [sum(len(content) for content, _, _ in line) for line in lines]
    total = sum(pause + count * pace + hold + count * .025 for count in counts)
    hidden, shown = "inset(-20% 100% -20% 0)", "inset(-20% 0 -20% 0)"

    rules = [f".cursor{{animation:move {total:.2f}s linear infinite,blink 1.1s steps(1) infinite}}"]
    frames, moves, body, clock = [], ["0%{transform:translateX(0)}"], [], 0.0
    for i, (line, count) in enumerate(zip(lines, counts)):
        width = count * advance
        start = clock + pause
        end = start + count * pace
        erase = end + hold
        clock = erase + count * .025
        at = [f"{moment / total * 100:.3f}%" for moment in (start, end, erase, clock)]
        step = f"animation-timing-function:steps({count})"
        rules.append(f".typed{i}{{opacity:1;animation:type{i} {total:.2f}s linear infinite}}")
        tail = "" if i == len(lines) - 1 else f"100%{{clip-path:{hidden}}}"
        frames.append(f"@keyframes type{i}{{0%{{clip-path:{hidden}}}{at[0]}{{clip-path:{hidden};{step}}}{at[1]}{{clip-path:{shown}}}"
                      f"{at[2]}{{clip-path:{shown};{step}}}{at[3]}{{clip-path:{hidden}}}{tail}}}")
        moves.append(f"{at[0]}{{transform:translateX(0);{step}}}{at[1]}{{transform:translateX({width:.1f}px)}}"
                     f"{at[2]}{{transform:translateX({width:.1f}px);{step}}}{at[3]}{{transform:translateX(0)}}")
        spans = "".join(f'<tspan fill="{fill}" font-weight="{weight}">{escape(content)}</tspan>' for content, fill, weight in line)
        body.append(f'<text class="typed{i}" x="{x}" y="{y}" font-family="{MONO}" font-size="{size}" '
                    f'textLength="{width:.1f}" xml:space="preserve"{" opacity=\'0\'" if i else ""}>{spans}</text>')

    style = motion("".join(rules), "".join(frames) + f"@keyframes move{{{''.join(moves)}}}@keyframes blink{{65%{{opacity:0}}}}")
    return (style + "".join(body)
            + f'<rect class="cursor" x="{x + 3}" y="{y - size * .88:.1f}" width="{size * .5:.1f}" height="{size * 1.1:.1f}" '
              f'rx="1" fill="{cursor}" transform="translate({counts[0] * advance:.1f} 0)"/>')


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
