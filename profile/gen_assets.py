"""Generate the static profile assets: banner, impact tiles and project cards.

Usage: python profile/gen_assets.py
"""
import art
from theme import GUTTER, MONO, RADIUS, mix, motion, panel, save, staged, text, typed, wrap

IMPACT = [
    ("interviews", "lime", "2,500+", "interviews run by Gloria, 100+ more each week"),
    ("effort", "violet", "30%", "less manual recruiting effort"),
    ("franchises", "plain", "660+", "franchise units on the card payment system I delivered"),
]

PROJECTS = [
    ("fast-copy", "lime", art.fast_copy, "Fast Copy",
     "Copies the current tab's URL with one shortcut and keeps your last 10. Regex rules trim links per domain.",
     "TypeScript · Manifest V3", None),
    ("devroast", "violet", art.devroast, "DevRoast",
     "Paste your code, get a score and a review that skips the politeness. The 20 lowest scores make the leaderboard.",
     "Next.js · tRPC · Drizzle", None),
    ("codbar-printer", "violet", art.codbar_printer, "Codbar Printer",
     "Reads product and invoice data from Protheus and prints barcode and QR labels.",
     "Java · Swing · SQL Server", None),
    ("upload-ai", "lime", art.upload_ai, "Upload AI",
     "Extracts audio from a video in the browser, transcribes it and drafts a YouTube title or description. Built during NLW.",
     "React · FFmpeg · OpenAI", None),
    ("peregrino", "violet", art.peregrino, "O Peregrino",
     "Top-down action RPG in 16-bit pixel art, based on The Pilgrim's Progress. Chapter I is playable in greybox.",
     "Godot 4 · GDScript", "Private"),
    ("escala-meod", "lime", art.escala_meod, "Escala Me'od",
     "Members mark the Saturdays they can't serve. The app drafts the worship team's schedule and exports it as PNG or PDF.",
     "Next.js · Supabase", "Private"),
]

PHRASES = [
    "built an AI agent that interviews candidates",
    "shipped card payments to 660+ franchise units",
    "making a pixel-art RPG in Godot",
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

# Campo Grande in the portfolio's colours: night in the dark theme, day in the light one.
SCENE = {
    "dark": {"sky": "#111113", "haze": "#17171f", "sun": "#9092ff", "far": "#2a2a44", "mid": "#212135", "near": "#191925",
             "ground": "#121219", "trunk": "#3a3a43", "bloom": ("#9ab566", "#7c9452", "#b2cf76"), "wing": "#9092ff", "belly": "#c7ff5e",
             "text": "#f2f1ed", "sub": "#c8c6cd", "edge": "#29292f"},
    "light": {"sky": "#f2f1ed", "haze": "#e6e5f3", "sun": "#9092ff", "far": "#cccdf4", "mid": "#a9abea", "near": "#6f71cf",
              "ground": "#4547a0", "trunk": "#29292f", "bloom": ("#a9cc66", "#8db04f", "#c0dd86"), "wing": "#5153c8", "belly": "#b4ea4c",
              "text": "#111113", "sub": "#4b4a52", "edge": "#dddce1"},
}


def macaw(x, y, scale, duration, delay, scene):
    blue, gold = scene["wing"], scene["belly"]
    far_wing = mix(blue, "#0b0b0d", .35)
    return (
        f'<g transform="translate({x} {y}) scale({scale})"><g class="fly" style="animation-duration:{duration}s;animation-delay:{delay}s">'
        f'<path class="flap" d="M2 -1 Q0 -18 -12 -27 Q-16 -12 -8 0Z" fill="{far_wing}"/>'
        f'<path d="M17 -2 Q8 -8 -6 -3 L-36 5 L-6 4 Q10 7 17 -2Z" fill="{blue}"/>'
        f'<path d="M14 1 Q6 6 -6 4 L-14 4.6 Q0 1 14 1Z" fill="{gold}"/>'
        f'<circle cx="16" cy="-3" r="4.6" fill="{blue}"/><path d="M19 -5 Q25 -3 21 3 Q19 1 18 -1Z" fill="{scene["text"]}"/>'
        f'<path class="flap" d="M5 0 Q6 -18 -4 -30 Q-13 -15 -7 1Z" fill="{blue}"/></g></g>'
    )


def banner():
    width, height = 880, 280

    style = motion(
        ".in{animation:rise 900ms cubic-bezier(0.23,1,0.32,1) both} .name{--y:14px}"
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
        c = SCENE["dark" if t["surface"] == "#111113" else "light"]
        return "\n".join([
            style,
            f'<clipPath id="frame"><rect width="{width}" height="{height}" rx="{RADIUS}"/></clipPath>',
            '<g clip-path="url(#frame)">',
            f'<rect width="{width}" height="{height}" fill="{c["sky"]}"/>',
            f'<path d="M0 168 Q220 142 440 160 T880 146 V280 H0Z" fill="{c["haze"]}"/>',
            f'<circle class="in sun" cx="572" cy="152" r="54" fill="{c["sun"]}"/>',
            f'<path class="in far" d="M0 214 C90 196 150 206 230 198 S380 176 470 192 S640 206 720 188 S840 190 880 182 V340 H0Z" fill="{c["far"]}"/>',
            f'<path class="in mid" d="M0 236 C120 214 240 232 360 222 S560 204 680 220 S820 216 880 208 V340 H0Z" fill="{c["mid"]}"/>',
            macaw(540, 44, 1, 30, -13, c), macaw(492, 58, .78, 30, -12.4, c),
            '<g class="in near">',
            f'<path d="M0 258 C160 240 300 254 460 246 S740 226 880 238 V340 H0Z" fill="{c["near"]}"/>',
            '<g class="crown">',
            f'<path d="M728 246 C733 214 731 196 722 178 L704 152 L709 149 L730 172 L733 130 L739 130 L741 174 L764 148 L769 152 L749 182 C743 200 743 220 748 246Z" fill="{c["trunk"]}"/>',
            *(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c["bloom"][shade]}"/>' for x, y, r, shade in crown),
            "</g>",
            f'<path d="M0 274 C200 260 420 272 600 264 S800 252 880 258 V340 H0Z" fill="{c["ground"]}"/>',
            *(f'<ellipse class="petal" style="animation-delay:{delay}s" cx="{x}" cy="{y}" rx="3.4" ry="2.2" fill="{t["accent"]}"/>' for x, y, delay in petals),
            "</g>",
            f'<g class="in name">{text(40, 104, "Lucas Lourenço", 56, c["text"], weight=700, spacing="-1.4")}</g>',
            text(42, 140, "Software engineer. Full stack and AI agents.", 20, c["sub"], weight=500),
            text(42, 176, "$", 16, t["string"], font=MONO),
            typed(62, 176, [[(phrase, c["text"], 400)] for phrase in PHRASES], 16, t["accent"], pace=.06, hold=2.4),
            "</g>",
            f'<rect x=".5" y=".5" width="{width - 1}" height="{height - 1}" rx="{RADIUS}" fill="none" stroke="{c["edge"]}"/>',
        ])

    save("banner", width, height, "Lucas Lourenço, software engineer. Full stack and AI agents.", draw)


def section(index, slug, name, command):
    """Section heading drawn as a shell prompt. It is narrow on purpose: the README
    places it inside an <h2>, so it stays readable on phones and GitHub adds the rule.
    The prompt is there from the start and only the command is typed."""
    width, height, size = 456, 30, 18
    prompt = [(f"{index:02d} ", "muted"), *PROMPT]
    prompt_width = sum(len(content) for content, _ in prompt) * size * .602

    def draw(t):
        colors = {"user": t["lime"][0], "path": t["violet"][0], "command": t["text"], "muted": t["muted"],
                  "host": t["host"], "string": t["string"], "flag": t["flag"]}
        spans = "".join(f'<tspan fill="{colors[token]}" font-weight="{600 if token == "user" else 400}">{content}</tspan>'
                        for content, token in prompt)
        parts = [(content, colors[token], 700 if token in ("command", "user") else 400) for content, token in command]
        return (f'<text x="0" y="21" font-family="{MONO}" font-size="{size}" textLength="{prompt_width:.1f}" '
                f'xml:space="preserve">{spans}</text>' + typed(round(prompt_width, 1), 21, [parts], size, t["accent"]))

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
            f'<g clip-path="url(#card)"><rect width="{width}" height="{height}" fill="{t["surface"]}"/><rect width="{width}" height="{art.HEIGHT}" fill="{tint}"/>{illustration(t, ink, tint)}</g>',
            panel(width, height, t, filled=False),
            text(24, 180, name, 20, t["text"], weight=600, spacing="-0.2"),
            text(width - 24, 179, status, 14, t["muted"], anchor="end") if status else "",
            *(text(24, 208 + i * 22, line, 15, t["muted"]) for i, line in enumerate(wrap(description, 49))),
            text(24, height - 24, stack, 14, t["plain"][0], font=MONO),
        ])

    save(f"project-{slug}", width, height + GUTTER, f"{name}. {description} {stack}", draw)


if __name__ == "__main__":
    banner()
    for index, heading in enumerate(SECTIONS, 1):
        section(index, *heading)
    for tile in IMPACT:
        impact(*tile)
    for card in PROJECTS:
        project(*card)
