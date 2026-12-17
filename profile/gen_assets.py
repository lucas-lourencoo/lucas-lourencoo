"""Generate the static profile assets: banner, impact tiles and project cards.

Usage: python profile/gen_assets.py
"""
from html import escape

from theme import GUTTER, MONO, panel, save, text, wrap

# The banner is the only thing that moves, once, on load. Content is visible by
# default, so viewers that skip CSS animation or ask for reduced motion see the
# finished state.
BANNER_MOTION = """<style>
@media (prefers-reduced-motion: no-preference) {
  .enter { animation: enter 500ms cubic-bezier(0.23, 1, 0.32, 1) both; }
  .name { --rise: 12px; animation-duration: 600ms; }
  .role { --rise: 8px; animation-delay: 80ms; }
  .code { --rise: 6px; animation-delay: 140ms; }
}
@keyframes enter { from { opacity: 0; transform: translateY(var(--rise)); } }
</style>"""

CODE = [
    ("base", '"Campo Grande, Brazil"'),
    ("now", '"Full Stack at Connectabil"'),
    ("focus", '["AI agents", "RAG"]'),
    ("speaks", '["pt", "es", "en"]'),
]

IMPACT = [
    ("interviews", "2,500+", "interviews run by Gloria, 100+ more each week"),
    ("effort", "30%", "less manual recruiting effort"),
    ("franchises", "660+", "franchise units on the card payment system I delivered"),
]

PROJECTS = [
    ("fast-copy", "Fast Copy",
     "Copies the current tab's URL with one shortcut and keeps your last 10. Regex rules trim links per domain.",
     "TypeScript · Manifest V3", None),
    ("devroast", "DevRoast",
     "Paste your code, get a score and a review that skips the politeness. The 20 lowest scores make the leaderboard.",
     "Next.js · tRPC · Drizzle", None),
    ("codbar-printer", "Codbar Printer",
     "Reads product and invoice data from Protheus and prints barcode and QR labels.",
     "Java · Swing · SQL Server", None),
    ("upload-ai", "Upload AI",
     "Extracts audio from a video in the browser, transcribes it and drafts a YouTube title or description. Built during NLW.",
     "React · FFmpeg · OpenAI", None),
    ("peregrino", "O Peregrino",
     "Top-down action RPG in 16-bit pixel art, based on The Pilgrim's Progress. Chapter I is playable in greybox.",
     "Godot 4 · GDScript", "Private"),
    ("escala-meod", "Escala Me'od",
     "Members mark the Saturdays they can't serve. The app drafts the worship team's schedule and exports it as PNG or PDF.",
     "Next.js · Supabase", "Private"),
]


def banner():
    width, height = 880, 232
    panel_x, panel_y, panel_w = 520, 8, 360

    def draw(t):
        def line(index, content):
            y = panel_y + 48 + index * 26
            return (f'<text x="{panel_x + 24}" y="{y}" font-family="{MONO}" font-size="14" '
                    f'fill="{t["muted"]}" xml:space="preserve">{content}</text>')

        value = lambda v: f'<tspan fill="{t["text"]}">{escape(v)}</tspan>'
        code = [line(0, f'const {value("lucas")} = {{')]
        code += [line(i, f"  {key}: {value(val)},") for i, (key, val) in enumerate(CODE, 1)]
        code.append(line(len(CODE) + 1, "};"))

        return "\n".join([
            BANNER_MOTION,
            '<g class="enter name">',
            text(0, 108, "Lucas Lourenço", 56, t["text"], weight=600, spacing="-1.4"),
            "</g>",
            '<g class="enter role">',
            text(1, 148, "Software engineer.", 20, t["text"]),
            text(1, 176, "Full stack and AI agents.", 20, t["muted"]),
            "</g>",
            '<g class="enter code">',
            panel(panel_w, height - 2 * panel_y, t, panel_x, panel_y),
            *code,
            "</g>",
        ])

    save("banner", width, height, "Lucas Lourenço, software engineer. Full stack and AI agents.", draw)


def impact(slug, number, label):
    width, height = 273, 136

    def draw(t):
        lines = wrap(label, 32)
        return "\n".join([
            panel(width, height, t),
            text(24, 62, number, 40, t["text"], weight=600, spacing="-1"),
            *(text(24, 92 + i * 20, line, 14, t["muted"]) for i, line in enumerate(lines)),
        ])

    save(f"impact-{slug}", width, height + GUTTER, f"{number} {label}", draw)


def project(slug, name, description, stack, status):
    width, height = 412, 192

    def draw(t):
        lines = wrap(description, 49)
        return "\n".join([
            panel(width, height, t),
            text(24, 44, name, 20, t["text"], weight=600, spacing="-0.2"),
            text(width - 24, 43, status, 14, t["muted"], anchor="end") if status else "",
            *(text(24, 74 + i * 22, line, 15, t["muted"]) for i, line in enumerate(lines)),
            text(24, height - 24, stack, 14, t["text"], font=MONO),
        ])

    save(f"project-{slug}", width, height + GUTTER, f"{name}. {description} {stack}", draw)


if __name__ == "__main__":
    banner()
    for tile in IMPACT:
        impact(*tile)
    for card in PROJECTS:
        project(*card)
