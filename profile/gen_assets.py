"""Generate the static profile assets: banner, impact tiles and project cards.

Usage: python profile/gen_assets.py
"""
import json

import art
from theme import GUTTER, MONO, OUT, RADIUS, SHELL, THEMES, mix, motion, panel, save, staged, text, typed, wrap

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
SCENE = {
    "light": {"sky": "#f6e6c8", "haze": "#f1d3ab", "sun": "#e39a6b", "far": "#d9a988", "mid": "#a9ad80", "near": "#6f8a5f",
              "ground": "#4f6b4a", "trunk": "#5b4334", "bloom": ("#e2b23c", "#d19a24", "#efc861"), "text": "#33261d", "sub": "#6b5040"},
    "dark": {"sky": "#2a2a3d", "haze": "#4a3a4a", "sun": "#d98b6c", "far": "#5a4354", "mid": "#3f3b4b", "near": "#2c3540",
             "ground": "#1f2a30", "trunk": "#171a20", "bloom": ("#c99a3a", "#a97e2c", "#dbb45c"), "text": "#f4eadc", "sub": "#cdb9a8"},
}


def macaw(x, y, scale, duration, delay, theme_name):
    blue, gold = ("#3f78a8", "#e0aa35") if theme_name == "light" else ("#7fa9cc", "#d9ad55")
    far_wing = mix(blue, "#1c2430", .3)
    return (
        f'<g transform="translate({x} {y}) scale({scale})"><g class="fly" style="animation-duration:{duration}s;animation-delay:{delay}s">'
        f'<path class="flap" d="M2 -1 Q0 -18 -12 -27 Q-16 -12 -8 0Z" fill="{far_wing}"/>'
        f'<path d="M17 -2 Q8 -8 -6 -3 L-36 5 L-6 4 Q10 7 17 -2Z" fill="{blue}"/>'
        f'<path d="M14 1 Q6 6 -6 4 L-14 4.6 Q0 1 14 1Z" fill="{gold}"/>'
        f'<circle cx="16" cy="-3" r="4.6" fill="{blue}"/><path d="M19 -5 Q25 -3 21 3 Q19 1 18 -1Z" fill="#2b2b2e"/>'
        f'<path class="flap" d="M5 0 Q6 -18 -4 -30 Q-13 -15 -7 1Z" fill="{blue}"/></g></g>'
    )


def banner():
    width, height = 880, 280

    style = motion(
        ".in{animation:rise 900ms cubic-bezier(0.23,1,0.32,1) both} .name{--y:14px} .role{--y:8px;animation-delay:110ms}"
        ".sun{--y:70px;animation-duration:1800ms} .far{--y:26px;animation-delay:60ms} .mid{--y:36px;animation-delay:110ms}"
        ".near{--y:46px;animation-delay:150ms}"
        ".fly{animation:fly 30s linear infinite} .flap{animation:flap .62s ease-in-out infinite alternate;transform-box:fill-box;transform-origin:50% 100%}"
        ".crown{animation:sway 5s ease-in-out infinite alternate;transform-origin:736px 232px}"
        ".petal{animation:fall 8s linear infinite both}",
        "@keyframes rise{from{opacity:0;transform:translateY(var(--y))}}"
        "@keyframes fly{from{transform:translate(-800px,6px)}50%{transform:translate(-190px,-8px)}to{transform:translate(500px,8px)}}"
        "@keyframes flap{from{transform:scaleY(1)}to{transform:scaleY(-.45)}}"
        "@keyframes sway{from{transform:rotate(-.8deg)}to{transform:rotate(.8deg)}}"
        "@keyframes fall{0%{opacity:0;transform:none}10%{opacity:1}80%{opacity:1}100%{opacity:0;transform:translate(-46px,96px) rotate(200deg)}}")

    crown = [(736, 112, 34, 0), (704, 128, 28, 1), (768, 126, 30, 1), (684, 146, 20, 0), (790, 146, 21, 0),
             (722, 142, 27, 2), (754, 146, 26, 0), (742, 92, 22, 2), (712, 106, 19, 0), (766, 102, 19, 2)]
    petals = [(700, 150, 0), (728, 160, -2.1), (760, 158, -4.3), (784, 152, -6.2), (714, 144, -5.1)]

    def draw(t):
        theme_name = "dark" if t["text"] == "#ededec" else "light"
        c = SCENE[theme_name]
        return "\n".join([
            style,
            f'<clipPath id="frame"><rect width="{width}" height="{height}" rx="{RADIUS}"/></clipPath>',
            '<g clip-path="url(#frame)">',
            f'<rect width="{width}" height="{height}" fill="{c["sky"]}"/>',
            f'<path d="M0 168 Q220 142 440 160 T880 146 V280 H0Z" fill="{c["haze"]}"/>',
            f'<circle class="in sun" cx="572" cy="152" r="54" fill="{c["sun"]}"/>',
            f'<path class="in far" d="M0 214 C90 196 150 206 230 198 S380 176 470 192 S640 206 720 188 S840 190 880 182 V340 H0Z" fill="{c["far"]}"/>',
            f'<path class="in mid" d="M0 236 C120 214 240 232 360 222 S560 204 680 220 S820 216 880 208 V340 H0Z" fill="{c["mid"]}"/>',
            macaw(540, 44, 1, 30, -13, theme_name), macaw(492, 58, .78, 30, -12.4, theme_name),
            '<g class="in near">',
            f'<path d="M0 258 C160 240 300 254 460 246 S740 226 880 238 V340 H0Z" fill="{c["near"]}"/>',
            '<g class="crown">',
            f'<path d="M728 246 C733 214 731 196 722 178 L704 152 L709 149 L730 172 L733 130 L739 130 L741 174 L764 148 L769 152 L749 182 C743 200 743 220 748 246Z" fill="{c["trunk"]}"/>',
            *(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c["bloom"][shade]}"/>' for x, y, r, shade in crown),
            "</g>",
            f'<path d="M0 274 C200 260 420 272 600 264 S800 252 880 258 V340 H0Z" fill="{c["ground"]}"/>',
            *(f'<ellipse class="petal" style="animation-delay:{delay}s" cx="{x}" cy="{y}" rx="3.4" ry="2.2" fill="{c["bloom"][2]}"/>' for x, y, delay in petals),
            "</g>",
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
    for tile in IMPACT:
        impact(*tile)
    for card in PROJECTS:
        project(*card)
