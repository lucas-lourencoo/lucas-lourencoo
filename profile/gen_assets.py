"""Generate the static profile assets: banner, headings, facts, impact tiles and project cards.

Usage: python profile/gen_assets.py
"""
import base64
import json

import art
from theme import GUTTER, MONO, OUT, RADIUS, SHELL, THEMES, mix, motion, panel, save, staged, text, typed, wrap

# Each fact has one or more columns of (value, detail).
FACTS = [
    ("now", "teal", art.interviewer, "Now", [("Full Stack Developer", "Connectabil")]),
    ("before", "ochre", art.card_and_map, "Before", [("Card payments", "Geospatial interfaces, design systems")]),
    ("degree", "plum", art.graduation, "Degree", [("Information Systems", "B.Sc.")]),
    ("languages", "clay", art.greetings, "Languages", [("Portuguese", "native"), ("Spanish", "advanced"), ("English", "intermediate")]),
]

IMPACT = [
    ("interviews", "clay", "2,500+", "interviews run by Gloria, 100+ more each week"),
    ("effort", "sage", "30%", "less manual recruiting effort"),
    ("franchises", "slate", "660+", "franchise units on the card payment system I delivered"),
]

PROJECTS = [
    ("fast-copy", "slate", art.fast_copy, "Fast Copy",
     "Copies the current tab's URL with one shortcut and keeps your last 10. Regex rules trim links per domain.",
     "TypeScript · Manifest V3", None),
    ("devroast", "clay", art.devroast, "DevRoast",
     "Paste your code, get a score and a review that skips the politeness. The 20 lowest scores make the leaderboard.",
     "Next.js · tRPC · Drizzle", None),
    ("codbar-printer", "ochre", art.codbar_printer, "Codbar Printer",
     "Reads product and invoice data from Protheus and prints barcode and QR labels.",
     "Java · Swing · SQL Server", None),
    ("upload-ai", "sage", art.upload_ai, "Upload AI",
     "Extracts audio from a video in the browser, transcribes it and drafts a YouTube title or description. Built during NLW.",
     "React · FFmpeg · OpenAI", None),
    ("peregrino", "plum", art.peregrino, "O Peregrino",
     "Top-down action RPG in 16-bit pixel art, based on The Pilgrim's Progress. Chapter I is playable in greybox.",
     "Godot 4 · GDScript", "Private"),
    ("escala-meod", "teal", art.escala_meod, "Escala Me'od",
     "Members mark the Saturdays they can't serve. The app drafts the worship team's schedule and exports it as PNG or PDF.",
     "Next.js · Supabase", "Private"),
]

# Icons live in a 20 by 20 box and are drawn with strokes.
LINKS = [
    ("portfolio", "Portfolio", "ochre",
     '<circle cx="10" cy="10" r="7.5"/><path d="M2.5 10h15M10 2.5c2.6 2.2 3.6 4.7 3.6 7.5s-1 5.3-3.6 7.5c-2.6-2.2-3.6-4.7-3.6-7.5s1-5.3 3.6-7.5Z"/>'),
    ("linkedin", "LinkedIn", "slate",
     '<rect x="2.5" y="2.5" width="15" height="15" rx="3"/><path d="M6.5 9v4.8M6.5 6.3v.1M9.8 13.8V9M9.8 11.2c0-1.4.8-2.2 1.9-2.2s1.8.8 1.8 2.2v2.6"/>'),
    ("email", "Email", "clay",
     '<rect x="2.5" y="4" width="15" height="12" rx="2.5"/><path d="M3.2 5.8 10 11l6.8-5.2"/>'),
]

# Logo paths come from Simple Icons (CC0). Each one takes the pigment closest to its brand colour.
ICONS = json.loads((OUT / "icons.json").read_text(encoding="utf-8"))
STACK = [
    ("typescript", "TypeScript", "slate"), ("react", "React", "teal"), ("nextdotjs", "Next.js", None),
    ("redux", "Redux", "plum"), ("tailwindcss", "Tailwind", "teal"), ("storybook", "Storybook", "clay"),
    ("nodedotjs", "Node.js", "sage"), ("nestjs", "NestJS", "clay"), ("graphql", "GraphQL", "plum"),
    ("postgresql", "PostgreSQL", "slate"), ("mongodb", "MongoDB", "sage"), ("redis", "Redis", "clay"),
    ("amazonaws", "AWS", "ochre"), ("docker", "Docker", "slate"), ("jest", "Jest", "clay"), ("sentry", "Sentry", "plum"),
]

# Commands split the way a shell highlights them: (content, token).
SECTIONS = [
    ("about", "About", [("whoami", "command")]),
    ("impact", "Impact", [("cat", "command"), (" impact.log", "string")]),
    ("projects", "Projects", [("ls", "command"), (" projects/", "path")]),
    ("progress", "In progress", [("git", "command"), (" branch", "host"), (" --list", "flag"), (" wip", "string")]),
    ("stack", "Stack", [("cat", "command"), (" stack.json", "string")]),
    ("activity", "Activity", [("git", "command"), (" log", "host"), (" --stat", "flag")]),
    ("contact", "Contact", [("./", "muted"), ("contact.sh", "user")]),
]
PROMPT = [("lucas", "user"), ("@", "muted"), ("github", "host"), (":", "muted"), ("~", "path"), ("$ ", "string")]

# Late afternoon in Campo Grande for the light theme, dusk for the dark one.
SKY = {
    "light": {"top": "#f8ead0", "haze": "#f3d3ac", "sun": ("#ffd9a8", "#e8a06e", "#cf7a5c"), "petal": "#f0b92a", "text": "#33261d", "sub": "#6b5040"},
    "dark": {"top": "#262639", "haze": "#6a4a5a", "sun": ("#ffd2a2", "#e0936f", "#b9645a"), "petal": "#ffd85c", "text": "#f4eadc", "sub": "#d6c3b4"},
}
SCENE = OUT / "scene"
BOXES = json.loads((SCENE / "layers.json").read_text(encoding="utf-8"))


def embed(name):
    return "data:image/webp;base64," + base64.b64encode((SCENE / f"{name}.webp").read_bytes()).decode()


def banner():
    """3D landscape rendered by scene.py. Its layers drift at different speeds, like a slow camera move."""
    width, height = 880, 280
    frames, cell = 16, 280

    style = motion(
        ".in{animation:rise 900ms cubic-bezier(0.23,1,0.32,1) both} .name{--y:14px} .role{--y:8px;animation-delay:110ms}"
        ".sun{--y:70px;animation-duration:1800ms} .far{--y:20px;animation-delay:60ms} .mid{--y:28px;animation-delay:100ms}"
        ".near{--y:36px;animation-delay:130ms} .front{--y:44px;animation-delay:150ms}"
        ".drift{animation:drift 18s ease-in-out infinite alternate}"
        ".glow{animation:glow 7s ease-in-out infinite alternate}"
        f".fly{{animation:fly 34s linear infinite}} .flap{{animation:flap 1s steps({frames}) infinite}}"
        ".sway{animation:sway 5.5s ease-in-out infinite alternate;transform-origin:737px 256px}"
        ".petal{animation:fall 9s linear infinite both} .spin{animation:spin 1.9s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:center}",
        "@keyframes rise{from{opacity:0;transform:translateY(var(--y))}}"
        "@keyframes drift{from{transform:translateX(var(--d))}to{transform:translateX(calc(var(--d) * -1))}}"
        "@keyframes glow{from{opacity:.72}}"
        "@keyframes fly{from{transform:translate(-660px,12px)}50%{transform:translate(-40px,-6px)}to{transform:translate(580px,8px)}}"
        f"@keyframes flap{{to{{transform:translateX(-{frames * cell}px)}}}}"
        "@keyframes sway{from{transform:rotate(-.45deg)}to{transform:rotate(.45deg)}}"
        "@keyframes fall{0%{opacity:0;transform:none}8%{opacity:1}35%{transform:translate(-26px,34px)}65%{transform:translate(-22px,70px)}"
        "86%{opacity:1}100%{opacity:0;transform:translate(-54px,112px)}}"
        "@keyframes spin{from{transform:rotate(-30deg) scaleY(1)}to{transform:rotate(70deg) scaleY(.35)}}")

    petals = [(700, 150, 0, 1), (728, 158, -1.7, .8), (760, 154, -3.4, 1.1), (786, 150, -5.2, .85), (712, 142, -6.4, .7), (746, 160, -7.7, 1)]

    def draw(t):
        theme = "dark" if t is THEMES["dark"] else "light"
        c = SKY[theme]

        def layer(name, drift, content=""):
            x, y, w, h = BOXES[f"{theme}-{name}"]
            return (f'<g class="drift" style="--d:{drift}px"><image x="{x}" y="{y}" width="{w}" height="{h}" '
                    f'preserveAspectRatio="none" href="{embed(f"{theme}-{name}")}"/>{content}</g>')

        def macaw(x, y, size, delay, beat):
            return (f'<g class="fly" style="animation-delay:{delay}s"><svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="0 0 {cell} {cell}">'
                    f'<use href="#macaw" class="flap" style="animation-duration:{beat}s"/></svg></g>')

        x, y, w, h = BOXES[f"{theme}-tree"]
        tree = f'<g class="sway"><image x="{x}" y="{y}" width="{w}" height="{h}" preserveAspectRatio="none" href="{embed(f"{theme}-tree")}"/></g>'
        falling = "".join(
            f'<g class="petal" style="animation-delay:{delay}s" opacity="0"><ellipse class="spin" style="animation-delay:{delay}s" cx="{px}" cy="{py}" '
            f'rx="{3 * size:.1f}" ry="{2 * size:.1f}" fill="{c["petal"]}"/></g>' for px, py, delay, size in petals)
        light, middle, deep = c["sun"]
        return "\n".join([
            style,
            f'<defs><clipPath id="frame"><rect width="{width}" height="{height}" rx="{RADIUS}"/></clipPath>'
            f'<linearGradient id="sky" x2="0" y2="1"><stop stop-color="{c["top"]}"/><stop offset=".72" stop-color="{c["haze"]}"/></linearGradient>'
            f'<radialGradient id="disc" cy=".1" r=".98"><stop stop-color="{light}"/><stop offset=".5" stop-color="{middle}"/><stop offset="1" stop-color="{deep}"/></radialGradient>'
            f'<radialGradient id="halo"><stop offset=".28" stop-color="{middle}" stop-opacity=".42"/><stop offset=".55" stop-color="{middle}" stop-opacity=".13"/>'
            f'<stop offset="1" stop-color="{middle}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="mist" x2="0" y2="1"><stop stop-color="{c["haze"]}" stop-opacity="0"/><stop offset=".3" stop-color="{c["haze"]}" stop-opacity=".06"/>'
            f'<stop offset=".75" stop-color="{c["haze"]}" stop-opacity=".5"/>'
            f'<stop offset="1" stop-color="{c["haze"]}" stop-opacity="0"/></linearGradient>'
            f'<image id="macaw" width="{frames * cell}" height="{cell}" href="{embed(f"{theme}-macaw")}"/></defs>',
            '<g clip-path="url(#frame)">',
            f'<rect width="{width}" height="{height}" fill="url(#sky)"/>',
            '<g class="in sun"><circle class="glow" cx="572" cy="152" r="190" fill="url(#halo)"/><circle cx="572" cy="152" r="54" fill="url(#disc)"/></g>',
            f'<rect y="112" width="{width}" height="110" fill="url(#mist)"/>',
            f'<g class="in far">{layer("far", 2)}</g>',
            f'<g class="in mid">{layer("mid", 4)}</g>',
            macaw(446, 2, 126, -17, 1.04), macaw(372, 28, 96, -16.6, .92),
            f'<g class="in near">{layer("near", 7)}</g>',
            f'<g class="in front">{layer("ground", 12, tree + falling)}</g>',
            f'<g class="in name">{text(40, 118, "Lucas Lourenço", 56, c["text"], weight=700, spacing="-1.4")}</g>',
            f'<g class="in role">{text(42, 154, "Software engineer. Full stack and AI agents.", 20, c["sub"], weight=500)}</g>',
            "</g>",
        ])

    save("banner", width, height, "Lucas Lourenço, software engineer. Full stack and AI agents.", draw)


def link(slug, label, pigment, icon):
    """Contact button. Three fit a row on desktop and they stack on phones."""
    width, height = 273, 52

    def draw(t):
        ink, tint = t[pigment]
        return "\n".join([
            panel(width, height, t),
            f'<rect x="10" y="10" width="32" height="32" rx="7" fill="{tint}"/>',
            f'<g transform="translate(16 16)" fill="none" stroke="{ink}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{icon}</g>',
            text(54, 31, label, 15, t["text"], weight=600),
            f'<path d="M{width - 27} 31l9-9m-7.500 0h7.500v7.500" fill="none" stroke="{t["muted"]}" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round"/>',
        ])

    save(f"link-{slug}", width, height + GUTTER, label, draw)


def stack_tile(index, slug, label, pigment):
    """One technology. Eight fit a row on desktop, three on a phone."""
    width, height = 100, 92

    def draw(t):
        ink = t[pigment][0] if pigment else t["text"]
        # Tiles share a clock, so the small lift travels along the grid.
        lift = motion(f".logo{{animation:lift 7s ease-in-out {index * .12:.2f}s infinite}}",
                      "@keyframes lift{0%,14%,100%{transform:none}7%{transform:translateY(-4px)}}")
        return "\n".join([
            lift,
            panel(width, height, t),
            f'<g class="logo"><path transform="translate(34 18) scale(1.3333)" fill="{ink}" d="{ICONS[slug]}"/></g>',
            text(width / 2, 74, label, 13, t["muted"], anchor="middle", weight=500),
        ])

    save(f"stack-{slug}", width, height + GUTTER, label, draw)


def section(index, slug, name, command):
    """Section heading drawn as a shell prompt. It is narrow on purpose: the README
    places it inside an <h2>, so it stays readable on phones and GitHub adds the rule.
    The prompt is there from the start and only the command is typed."""
    width, height, size = 456, 30, 18
    prompt = [(f"{index:02d} ", "muted"), *PROMPT]
    prompt_width = sum(len(content) for content, _ in prompt) * size * .602

    def draw(t):
        colors = SHELL["dark" if t is THEMES["dark"] else "light"]
        spans = "".join(f'<tspan fill="{colors[token]}" font-weight="{600 if token == "user" else 400}">{content}</tspan>'
                        for content, token in prompt)
        parts = [(content, colors[token], 700 if token in ("command", "user") else 400) for content, token in command]
        return (f'<text x="0" y="21" font-family="{MONO}" font-size="{size}" textLength="{prompt_width:.1f}" '
                f'xml:space="preserve">{spans}</text>' + typed(round(prompt_width, 1), 21, [parts], size, colors["user"]))

    save(f"section-{slug}", width, height, f"{name}: {''.join(content for content, _ in command)}", draw)


def fact(slug, pigment, illustration, label, columns):
    """One line of the About section: a small scene on the left, the fact on the right."""
    width, height, side = 412, 112, 96

    def draw(t):
        ink, tint = t[pigment]
        size, offsets = (17, (0,)) if len(columns) == 1 else (15, (0, 104, 188))
        return "\n".join([
            f'<clipPath id="card"><rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="{RADIUS}"/></clipPath>',
            f'<g clip-path="url(#card)"><rect width="{side}" height="{height}" fill="{tint}"/>{illustration(t, ink, tint)}</g>',
            panel(width, height, t),
            text(side + 20, 35, label, 14, ink, weight=600),
            *(text(side + 20 + offset, 63, value, size, t["text"], weight=600) for offset, (value, _) in zip(offsets, columns)),
            *(text(side + 20 + offset, 86, detail, 14, t["muted"]) for offset, (_, detail) in zip(offsets, columns)),
        ])

    facts = ", ".join(f"{value} ({detail})" for value, detail in columns)
    save(f"about-{slug}", width, height + GUTTER, f"{label}: {facts}", draw)


def impact_figure(slug, ink, tint):
    """Small figure in the tile's top right corner, about 88 by 40."""
    soft = mix(tint, ink, .32)
    ease = "cubic-bezier(0.23,1,0.32,1)"
    if slug == "interviews":
        # Question, answer, follow-up.
        style = motion(*staged("m", (3, 14, 25), 6, "translateY(6px)"))
        return style + (f'<rect class="m m0" x="179" y="24" width="42" height="11" rx="5.5" fill="{ink}"/>'
                        f'<rect class="m m1" x="199" y="40" width="50" height="11" rx="5.5" fill="{soft}"/>'
                        f'<rect class="m m2" x="179" y="56" width="30" height="11" rx="5.5" fill="{ink}"/>')
    if slug == "effort":
        # The bar gives up 30% of its length.
        style = motion(
            f".cut{{animation:cut 6s {ease} infinite}}",
            "@keyframes cut{0%,12%{opacity:1;transform:none}24%,86%{opacity:0;transform:translateX(8px)}92%,100%{opacity:1;transform:none}}")
        return style + (f'<rect x="149" y="42" width="100" height="10" rx="5" fill="{soft}" fill-opacity=".6"/>'
                        f'<rect x="149" y="42" width="70" height="10" rx="5" fill="{ink}"/>'
                        f'<rect class="cut" x="213" y="42" width="36" height="10" rx="5" fill="{ink}" opacity="0"/>')
    # Units coming online.
    dots, rules = [], []
    for column in range(7):
        rules.append(f".c{column}{{animation-delay:{column * .13:.2f}s}}")
        for row in range(3):
            dots.append(f'<circle class="d c{column}" cx="{161 + column * 14}" cy="{31 + row * 14}" r="4" fill="{ink}"/>')
    style = motion(".d{animation:on 5s ease-in-out infinite both}" + "".join(rules),
                   "@keyframes on{0%,100%{opacity:.28}16%,74%{opacity:1}}")
    return style + "".join(dots)


def impact(slug, pigment, number, label):
    width, height = 273, 136

    def draw(t):
        ink, tint = t[pigment]
        return "\n".join([
            f'<rect width="{width}" height="{height}" rx="{RADIUS}" fill="{tint}"/>',
            text(24, 62, number, 40, ink, weight=700, spacing="-1"),
            impact_figure(slug, ink, tint),
            *(text(24, 92 + i * 20, line, 14, t["text"]) for i, line in enumerate(wrap(label, 32))),
        ])

    save(f"impact-{slug}", width, height + GUTTER, f"{number} {label}", draw)


def project(slug, pigment, illustration, name, description, stack, status):
    width, height = 412, 324

    def draw(t):
        ink, tint = t[pigment]
        return "\n".join([
            f'<clipPath id="card"><rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="{RADIUS}"/></clipPath>',
            f'<g clip-path="url(#card)"><rect width="{width}" height="{art.HEIGHT}" fill="{tint}"/>{illustration(t, ink, tint)}</g>',
            panel(width, height, t),
            text(24, 180, name, 20, t["text"], weight=600, spacing="-0.2"),
            text(width - 24, 179, status, 14, t["muted"], anchor="end") if status else "",
            *(text(24, 208 + i * 22, line, 15, t["muted"]) for i, line in enumerate(wrap(description, 49))),
            text(24, height - 24, stack, 14, ink, font=MONO),
        ])

    save(f"project-{slug}", width, height + GUTTER, f"{name}. {description} {stack}", draw)


if __name__ == "__main__":
    banner()
    for index, tech in enumerate(STACK):
        stack_tile(index, *tech)
    for button in LINKS:
        link(*button)
    for index, heading in enumerate(SECTIONS, 1):
        section(index, *heading)
    for item in FACTS:
        fact(*item)
    for tile in IMPACT:
        impact(*tile)
    for card in PROJECTS:
        project(*card)
