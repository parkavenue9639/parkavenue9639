#!/usr/bin/env python3
"""Generate dual-theme (dark & light) blueprint SVG assets for the GitHub Profile README.

Produces:
  - assets/arch-blueprint-{dark,light}.svg        (1200x316 system architecture map)
  - assets/cards/proj-*-{dark,light}.svg          (7 serpentine bento project cards)
  - assets/cards/oss-*-{dark,light}.svg           (6 open-source contribution ledger cards)
  - assets/stack-matrix-{dark,light}.svg          (1200x192 control-plane stack matrix)

Zero external dependencies; run `python3 tools/gen-profile-assets.py` after any edit.
"""

from __future__ import annotations

import base64
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
CARDS = ASSETS / "cards"
OSS_ICONS = ROOT / "tools" / "oss-icons"
FONT_SANS = 'ui-sans-serif, -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", sans-serif'
FONT_MONO = 'ui-monospace, "SF Mono", SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace'

THEMES = {
    "dark": {
        "bg0": "#0b111d",
        "bg1": "#080d17",
        "panel": "#0f1728",
        "panel_border": "#1f304d",
        "border": "#1e2e48",
        "border_hi": "#2d466d",
        "dot": "#213452",
        "dot_op": "0.42",
        "fg": "#e6edf3",
        "fg_sub": "#95a7c2",
        "fg_dim": "#5c708f",
        "chip_bg": "#121d31",
        "chip_border": "#243756",
        "chip_fg": "#b8cae2",
        "divider": "#1b2a42",
        "cyan": "#38bdf8",
        "cyan_soft": "rgba(56,189,248,0.13)",
        "orange": "#fb923c",
        "orange_soft": "rgba(251,146,60,0.14)",
        "emerald": "#34d399",
        "emerald_soft": "rgba(52,211,153,0.14)",
        "violet": "#a78bfa",
        "violet_soft": "rgba(167,139,250,0.14)",
        "amber": "#fbbf24",
        "amber_soft": "rgba(251,191,36,0.14)",
        "pink": "#f472b6",
        "pink_soft": "rgba(244,114,182,0.14)",
        "bar_track": "#17253b",
    },
    "light": {
        "bg0": "#ffffff",
        "bg1": "#f6f8fc",
        "panel": "#f1f5fb",
        "panel_border": "#d4dfee",
        "border": "#d5dfe9",
        "border_hi": "#b4c6dc",
        "dot": "#cbd5e1",
        "dot_op": "0.55",
        "fg": "#0f172a",
        "fg_sub": "#475569",
        "fg_dim": "#64748b",
        "chip_bg": "#eef3f9",
        "chip_border": "#cfdbe9",
        "chip_fg": "#334155",
        "divider": "#dbe4f0",
        "cyan": "#0284c7",
        "cyan_soft": "rgba(2,132,199,0.10)",
        "orange": "#ea580c",
        "orange_soft": "rgba(234,88,12,0.10)",
        "emerald": "#059669",
        "emerald_soft": "rgba(5,150,105,0.10)",
        "violet": "#7c3aed",
        "violet_soft": "rgba(124,58,237,0.10)",
        "amber": "#d97706",
        "amber_soft": "rgba(217,119,6,0.11)",
        "pink": "#db2777",
        "pink_soft": "rgba(219,39,119,0.10)",
        "bar_track": "#dfe8f4",
    },
}


def text_width_mono(s: str, font_size: float) -> float:
    w = 0.0
    for ch in s:
        w += font_size * (1.0 if ord(ch) > 127 else 0.62)
    return w


def pill(x: float, y: float, label: str, bg: str, border: str, fg: str,
         font_size: float = 11.0, height: float = 22.0, pad_x: float = 9.0,
         bold: bool = False) -> tuple[str, float]:
    tw = text_width_mono(label, font_size)
    w = round(tw + pad_x * 2, 1)
    weight = ' font-weight="600"' if bold else ""
    cy = round(y + height * 0.69, 1)
    svg = (
        f'<g>'
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{height:.1f}" rx="{height/2:.1f}" '
        f'fill="{bg}" stroke="{border}" stroke-width="1" />'
        f'<text x="{x + pad_x:.1f}" y="{cy:.1f}" class="mono" font-size="{font_size}" '
        f'fill="{fg}"{weight}>{escape(label)}</text>'
        f'</g>'
    )
    return svg, w


def chip_row(x0: float, y: float, items: list[str], t: dict, gap: float = 8.0,
             font_size: float = 11.0, height: float = 22.0) -> str:
    parts = []
    cx = x0
    for item in items:
        p, w = pill(cx, y, item, t["chip_bg"], t["chip_border"], t["chip_fg"],
                    font_size=font_size, height=height, pad_x=9.0)
        parts.append(p)
        cx += w + gap
    return "\n  ".join(parts)


def base_defs(uid: str, t: dict, accent: str | None = None) -> str:
    accent_grad = ""
    if accent:
        accent_grad = f'''
    <linearGradient id="{uid}_top" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.95" />
      <stop offset="55%" stop-color="{accent}" stop-opacity="0.35" />
      <stop offset="100%" stop-color="{accent}" stop-opacity="0" />
    </linearGradient>'''
    return f'''  <defs>
    <linearGradient id="{uid}_bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{t["bg0"]}" />
      <stop offset="100%" stop-color="{t["bg1"]}" />
    </linearGradient>{accent_grad}
    <pattern id="{uid}_dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="2" cy="2" r="1" fill="{t["dot"]}" fill-opacity="{t["dot_op"]}" />
    </pattern>
    <style>
      .sans {{ font-family: {FONT_SANS}; }}
      .mono {{ font-family: {FONT_MONO}; }}
      .flow-fwd {{ stroke-dasharray: 5 5; animation: dashFwd 1.8s linear infinite; }}
      .flow-rev {{ stroke-dasharray: 5 6; animation: dashRev 2.6s linear infinite; }}
      .pulse {{ animation: softPulse 2.4s ease-in-out infinite; }}
      @keyframes dashFwd {{ to {{ stroke-dashoffset: -20; }} }}
      @keyframes dashRev {{ to {{ stroke-dashoffset: 22; }} }}
      @keyframes softPulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
      @media (prefers-reduced-motion: reduce) {{
        .flow-fwd, .flow-rev, .pulse {{ animation: none; }}
      }}
    </style>
  </defs>'''


def card_shell(uid: str, w: int, h: int, t: dict, accent: str | None = None,
               highlight: bool = False) -> str:
    border = t["border_hi"] if highlight else t["border"]
    top_bar = ""
    if accent:
        top_bar = (
            f'\n  <rect x="20" y="1" width="{min(w - 40, 260)}" height="2.5" rx="1.25" '
            f'fill="url(#{uid}_top)" />'
        )
    return f'''  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="url(#{uid}_bg)" stroke="{border}" stroke-width="1.2" />
  <rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="16" fill="url(#{uid}_dots)" />{top_bar}'''


# ---------------------------------------------------------------------------
# Custom Crisp Geometric Project Icons (28x28 coordinate space)
# ---------------------------------------------------------------------------
def project_icon(kind: str, accent: str, t: dict) -> str:
    if kind == "harness":
        return f'''<rect x="0" y="0" width="28" height="28" rx="8" fill="{t["orange_soft"]}" stroke="{accent}" stroke-opacity="0.45" />
    <rect x="6.5" y="6.5" width="6" height="6" rx="1.5" fill="{accent}" />
    <rect x="15.5" y="6.5" width="6" height="6" rx="1.5" fill="none" stroke="{accent}" stroke-width="1.6" />
    <rect x="6.5" y="15.5" width="6" height="6" rx="1.5" fill="none" stroke="{accent}" stroke-width="1.6" />
    <path d="M15.5 18.5 l2.2 2.2 l4.1 -4.4" fill="none" stroke="{t["emerald"]}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />'''
    if kind == "anvil":
        return f'''<rect x="0" y="0" width="28" height="28" rx="8" fill="{t["cyan_soft"]}" stroke="{accent}" stroke-opacity="0.45" />
    <g transform="translate(3,5.5) scale(0.138)">
      <path d="M12 43h105l31-9-9 23-25 13H95v12l17 9v12H47V91l15-9V70H51L20 57z" fill="{t["panel"]}" stroke="{accent}" stroke-width="7" stroke-linejoin="round"/>
      <path d="M18 46h98l24-7-7 15-22 11H52L25 54z" fill="{accent}"/>
      <path d="M80 9v18M71 18h18" fill="none" stroke="{t["orange"]}" stroke-width="7" stroke-linecap="round"/>
    </g>'''
    if kind == "article":
        return f'''<rect x="0" y="0" width="28" height="28" rx="8" fill="{t["pink_soft"]}" stroke="{accent}" stroke-opacity="0.45" />
    <rect x="6.5" y="5.5" width="15" height="17" rx="2.5" fill="none" stroke="{accent}" stroke-width="1.6" />
    <line x1="9.5" y1="10" x2="18.5" y2="10" stroke="{accent}" stroke-width="1.8" stroke-linecap="round" />
    <line x1="9.5" y1="14" x2="16.5" y2="14" stroke="{t["fg_sub"]}" stroke-width="1.5" stroke-linecap="round" />
    <circle cx="17.5" cy="18" r="2.1" fill="{accent}" class="pulse" />'''
    if kind == "jevloop":
        return f'''<rect x="0" y="0" width="28" height="28" rx="8" fill="{t["cyan_soft"]}" stroke="{accent}" stroke-opacity="0.45" />
    <path d="M15.5 5.5 L8.5 15 h5.5 l-1.5 7.5 L19.5 13 h-5.5 Z" fill="{accent}" />'''
    if kind == "loop":
        return f'''<rect x="0" y="0" width="28" height="28" rx="8" fill="{t["violet_soft"]}" stroke="{accent}" stroke-opacity="0.45" />
    <path d="M9.5 11 A5.5 5.5 0 0 1 19 10.5" fill="none" stroke="{accent}" stroke-width="1.8" stroke-linecap="round" />
    <path d="M18.5 17 A5.5 5.5 0 0 1 9 17.5" fill="none" stroke="{accent}" stroke-width="1.8" stroke-linecap="round" />
    <polygon points="19.5,7.5 21,11.5 17,11.2" fill="{accent}" />
    <polygon points="8.5,20.5 7,16.5 11,16.8" fill="{accent}" />'''
    if kind == "cell":
        return f'''<rect x="0" y="0" width="28" height="28" rx="8" fill="{t["emerald_soft"]}" stroke="{accent}" stroke-opacity="0.45" />
    <circle cx="14" cy="14" r="7.5" fill="none" stroke="{accent}" stroke-width="1.6" />
    <circle cx="12.5" cy="13" r="2.6" fill="{accent}" />
    <circle cx="17.5" cy="16.5" r="1.4" fill="{t["cyan"]}" />
    <circle cx="16.8" cy="10.2" r="1.1" fill="{t["emerald"]}" />'''
    if kind == "trace":
        return f'''<rect x="0" y="0" width="28" height="28" rx="8" fill="{t["emerald_soft"]}" stroke="{accent}" stroke-opacity="0.45" />
    <rect x="6" y="7.5" width="16" height="3" rx="1.5" fill="{accent}" />
    <rect x="9" y="12.5" width="10" height="3" rx="1.5" fill="{t["cyan"]}" />
    <rect x="12" y="17.5" width="10" height="3" rx="1.5" fill="{t["violet"]}" />'''
    return ""


# ---------------------------------------------------------------------------
# 1. Architecture Blueprint (1200 x 316)
# ---------------------------------------------------------------------------
def build_arch_blueprint(theme_name: str) -> str:
    t = THEMES[theme_name]
    uid = f"arch_{theme_name}"
    W, H = 1200, 316

    layers = [
        {
            "x": 28,
            "num": "01",
            "title": "GOVERNANCE & SKILLS",
            "sub": "Human specs, bounded loops & visual comms",
            "color": t["orange"],
            "soft": t["orange_soft"],
            "nodes": [
                ("agent-friendly-repo", "harness · verifiers"),
                ("loop-engineering", "maker-checker goals"),
                ("dynamic-article", "animated preprints"),
            ],
        },
        {
            "x": 428,
            "num": "02",
            "title": "HARNESS & RUNTIME",
            "sub": "Model routing, guarded tools & sandboxes",
            "color": t["cyan"],
            "soft": t["cyan_soft"],
            "nodes": [
                ("omp-anvil", "worker host · routing"),
                ("jevloop", "System-1 Jev · Docker"),
                ("external-agent-mcp", "async CLI delegation"),
            ],
        },
        {
            "x": 828,
            "num": "03",
            "title": "OBSERVE & APPLIED AI",
            "sub": "Read-only telemetry & reproducible science",
            "color": t["emerald"],
            "soft": t["emerald_soft"],
            "nodes": [
                ("jaeger-mcp", "privacy-aware traces"),
                ("OmniCell-Agent", "scRNA-seq workflow"),
                ("oss-ledger", "orca · cc-switch · magpie"),
            ],
        },
    ]

    col_svgs = []
    col_w = 344
    col_y = 58
    col_h = 194
    for layer in layers:
        lx = layer["x"]
        c = layer["color"]
        rows = []
        for idx, (repo, role) in enumerate(layer["nodes"]):
            ry = col_y + 66 + idx * 39
            rows.append(
                f'    <rect x="{lx + 14}" y="{ry}" width="{col_w - 28}" height="31" rx="8" '
                f'fill="{t["bg0"]}" stroke="{t["panel_border"]}" stroke-width="1" />\n'
                f'    <circle cx="{lx + 28}" cy="{ry + 15.5}" r="3" fill="{c}" />\n'
                f'    <text x="{lx + 39}" y="{ry + 19.5}" class="mono" font-size="12" font-weight="600" fill="{t["fg"]}">{escape(repo)}</text>\n'
                f'    <text x="{lx + col_w - 24}" y="{ry + 19.5}" text-anchor="end" class="mono" font-size="10.5" fill="{t["fg_dim"]}">{escape(role)}</text>'
            )
        col_svgs.append(
            f'  <g>\n'
            f'    <rect x="{lx}" y="{col_y}" width="{col_w}" height="{col_h}" rx="12" '
            f'fill="{t["panel"]}" stroke="{t["panel_border"]}" stroke-width="1.1" />\n'
            f'    <rect x="{lx + 14}" y="{col_y + 1}" width="118" height="2.5" rx="1.25" fill="{c}" />\n'
            f'    <text x="{lx + 16}" y="{col_y + 27}" class="mono" font-size="12" font-weight="700" fill="{c}">{escape(layer["num"])} · {escape(layer["title"])}</text>\n'
            f'    <text x="{lx + 16}" y="{col_y + 48}" class="sans" font-size="12" fill="{t["fg_sub"]}">{escape(layer["sub"])}</text>\n'
            + "\n".join(rows)
            + "\n  </g>"
        )

    # Connectors between columns
    connectors = f'''  <!-- forward control flow -->
  <g>
    <line x1="374" y1="154" x2="424" y2="154" stroke="{t["orange"]}" stroke-width="1.8" class="flow-fwd" />
    <polygon points="426,154 418,149.5 418,158.5" fill="{t["orange"]}" />
    <text x="400" y="142" text-anchor="middle" class="mono" font-size="9.5" fill="{t["fg_dim"]}">bounds</text>

    <line x1="774" y1="154" x2="824" y2="154" stroke="{t["cyan"]}" stroke-width="1.8" class="flow-fwd" />
    <polygon points="826,154 818,149.5 818,158.5" fill="{t["cyan"]}" />
    <text x="800" y="142" text-anchor="middle" class="mono" font-size="9.5" fill="{t["fg_dim"]}">signals</text>
  </g>

  <!-- closed-loop feedback bus -->
  <g>
    <path d="M 1000 253 L 1000 282 Q 1000 290 992 290 L 208 290 Q 200 290 200 282 L 200 256"
          fill="none" stroke="{t["emerald"]}" stroke-width="1.5" stroke-opacity="0.75" class="flow-rev" />
    <polygon points="200,253 195.5,261 204.5,261" fill="{t["emerald"]}" />
    <rect x="386" y="276" width="428" height="24" rx="12" fill="{t["bg0"]}" stroke="{t["panel_border"]}" stroke-width="1" />
    <text x="600" y="292" text-anchor="middle" class="mono" font-size="11" fill="{t["fg_sub"]}">◀──  evidence · trace · independent verification · human gate  ──</text>
  </g>'''

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="{uid}_title">
  <title id="{uid}_title">Agent Engineering Control Plane Architecture Blueprint</title>
{base_defs(uid, t, t["cyan"])}
{card_shell(uid, W, H, t, t["cyan"])}

  <!-- top blueprint bar -->
  <text x="28" y="34" class="mono" font-size="12" font-weight="700" fill="{t["fg"]}">CONTROL PLANE <tspan fill="{t["fg_dim"]}">//</tspan> <tspan fill="{t["cyan"]}">SYSTEM ARCHITECTURE</tspan></text>
  <circle cx="916" cy="30" r="3.5" fill="{t["emerald"]}" class="pulse" />
  <text x="928" y="34" class="mono" font-size="11" fill="{t["fg_sub"]}">OBSERVABLE · VERIFIABLE · STOPPABLE</text>

{chr(10).join(col_svgs)}
{connectors}
</svg>
'''


# ---------------------------------------------------------------------------
# 2. Spotlight Wide Project Cards (744 x 248)
# ---------------------------------------------------------------------------
def spotlight_diagram_afr(t: dict) -> str:
    """Mini verification pipeline diagram inside agent-friendly-repo spotlight card."""
    x0, y0, w, h = 466, 48, 250, 174
    steps = [
        ("HUMAN", "Design & Scope", t["orange"], t["orange_soft"]),
        ("WORKER", "Bounded Execution", t["cyan"], t["cyan_soft"]),
        ("VERIFIER", "Independent Check", t["violet"], t["violet_soft"]),
        ("DELIVERY", "Verified Merge", t["emerald"], t["emerald_soft"]),
    ]
    rows = []
    for i, (role, desc, col, soft) in enumerate(steps):
        ry = y0 + 14 + i * 38
        rows.append(
            f'    <rect x="{x0 + 12}" y="{ry}" width="{w - 24}" height="28" rx="7" fill="{t["bg0"]}" stroke="{t["panel_border"]}" stroke-width="1" />\n'
            f'    <rect x="{x0 + 17}" y="{ry + 5}" width="64" height="18" rx="4" fill="{soft}" />\n'
            f'    <text x="{x0 + 49}" y="{ry + 17.5}" text-anchor="middle" class="mono" font-size="9.5" font-weight="700" fill="{col}">{escape(role)}</text>\n'
            f'    <text x="{x0 + 90}" y="{ry + 17.5}" class="sans" font-size="11" fill="{t["fg_sub"]}">{escape(desc)}</text>'
        )
        if i < len(steps) - 1:
            rows.append(
                f'    <line x1="{x0 + 49}" y1="{ry + 28}" x2="{x0 + 49}" y2="{ry + 38}" stroke="{col}" stroke-width="1.3" stroke-opacity="0.7" />'
            )
    return (
        f'  <g>\n'
        f'    <rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="12" fill="{t["panel"]}" stroke="{t["panel_border"]}" stroke-width="1" />\n'
        + "\n".join(rows)
        + "\n  </g>"
    )


def spotlight_diagram_jevloop(t: dict) -> str:
    """Mini System-1 vs LLM fallback + Docker sandbox diagram inside jevloop spotlight card."""
    x0, y0, w, h = 466, 48, 250, 174
    return f'''  <g>
    <rect x="{x0}" y="{y0}" width="{w}" height="{h}" rx="12" fill="{t["panel"]}" stroke="{t["panel_border"]}" stroke-width="1" />
    <text x="{x0 + 14}" y="{y0 + 23}" class="mono" font-size="10.5" font-weight="700" fill="{t["fg_dim"]}">EXECUTION TELEMETRY</text>
    <circle cx="{x0 + w - 18}" cy="{y0 + 19}" r="3.5" fill="{t["emerald"]}" class="pulse" />

    <!-- Jev System-1 bar -->
    <text x="{x0 + 14}" y="{y0 + 48}" class="mono" font-size="11" fill="{t["fg"]}">Jev System-1</text>
    <text x="{x0 + w - 14}" y="{y0 + 48}" text-anchor="end" class="mono" font-size="10.5" fill="{t["cyan"]}">typed · fast</text>
    <rect x="{x0 + 14}" y="{y0 + 55}" width="{w - 28}" height="8" rx="4" fill="{t["bar_track"]}" />
    <rect x="{x0 + 14}" y="{y0 + 55}" width="{int((w - 28) * 0.78)}" height="8" rx="4" fill="{t["cyan"]}" />

    <!-- LLM fallback bar -->
    <text x="{x0 + 14}" y="{y0 + 87}" class="mono" font-size="11" fill="{t["fg"]}">LLM Fallback</text>
    <text x="{x0 + w - 14}" y="{y0 + 87}" text-anchor="end" class="mono" font-size="10.5" fill="{t["orange"]}">only if needed</text>
    <rect x="{x0 + 14}" y="{y0 + 94}" width="{w - 28}" height="8" rx="4" fill="{t["bar_track"]}" />
    <rect x="{x0 + 14}" y="{y0 + 94}" width="{int((w - 28) * 0.28)}" height="8" rx="4" fill="{t["orange"]}" />

    <!-- bottom sandbox & compare boxes -->
    <rect x="{x0 + 14}" y="{y0 + 120}" width="106" height="38" rx="8" fill="{t["bg0"]}" stroke="{t["panel_border"]}" />
    <text x="{x0 + 24}" y="{y0 + 136}" class="mono" font-size="9.5" fill="{t["fg_dim"]}">SANDBOX</text>
    <text x="{x0 + 24}" y="{y0 + 150}" class="mono" font-size="11" font-weight="600" fill="{t["emerald"]}">Docker Guard</text>

    <rect x="{x0 + 130}" y="{y0 + 120}" width="106" height="38" rx="8" fill="{t["bg0"]}" stroke="{t["panel_border"]}" />
    <text x="{x0 + 140}" y="{y0 + 136}" class="mono" font-size="9.5" fill="{t["fg_dim"]}">BENCHMARK</text>
    <text x="{x0 + 140}" y="{y0 + 150}" class="mono" font-size="11" font-weight="600" fill="{t["violet"]}">Jev vs LLM</text>
  </g>'''


def build_project_card(spec: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = spec["size"]
    accent = t[spec["color"]]
    accent_soft = t[f'{spec["color"]}_soft']
    uid = f'proj_{spec["slug"].replace("-", "_")}_{theme_name}'
    is_wide = w >= 700

    # Top-right meta badges (stars / license)
    meta_parts = []
    rx = w - 24
    for badge_txt, is_accent in reversed(spec["meta"]):
        bg = accent_soft if is_accent else t["chip_bg"]
        bd = accent if is_accent else t["chip_border"]
        fg = accent if is_accent else t["fg_sub"]
        tw = text_width_mono(badge_txt, 10.5)
        bw = round(tw + 16, 1)
        rx -= bw
        p, _ = pill(rx, 20, badge_txt, bg, bd, fg, font_size=10.5, height=21, pad_x=8, bold=is_accent)
        meta_parts.append(p)
        rx -= 7

    # Description lines
    desc_y0 = 114 if is_wide else (112 if h >= 240 else 102)
    line_step = 21 if h >= 240 else 19.5
    desc_size = 13.5 if is_wide else 13.0
    desc_svgs = []
    for i, line in enumerate(spec["desc"]):
        desc_svgs.append(
            f'  <text x="26" y="{desc_y0 + i * line_step:.1f}" class="sans" font-size="{desc_size}" fill="{t["fg_sub"]}">{escape(line)}</text>'
        )

    # Extra micro-visual for spotlight wide cards
    extra = ""
    if spec.get("diagram") == "afr":
        extra = "\n" + spotlight_diagram_afr(t)
    elif spec.get("diagram") == "jevloop":
        extra = "\n" + spotlight_diagram_jevloop(t)

    # Bottom chips + arrow affordance
    chip_y = h - 44
    chips = chip_row(26, chip_y, spec["tags"], t, gap=7.5, font_size=10.8, height=22)

    title_y = 84 if h >= 240 else 78
    icon_y = 62 if h >= 240 else 56
    title_size = 22 if is_wide else (19.5 if h >= 240 else 18.5)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="{uid}_title">
  <title id="{uid}_title">{escape(spec["title"])} — {escape(" ".join(spec["desc"]))}</title>
{base_defs(uid, t, accent)}
{card_shell(uid, w, h, t, accent, highlight=is_wide)}

  <!-- kicker & meta -->
  <text x="26" y="34" class="mono" font-size="11" font-weight="700" fill="{accent}">{escape(spec["kicker"])}</text>
  {" ".join(meta_parts)}

  <!-- icon & title -->
  <g transform="translate(26, {icon_y})">
    {project_icon(spec["icon"], accent, t)}
  </g>
  <text x="64" y="{title_y}" class="sans" font-size="{title_size}" font-weight="700" fill="{t["fg"]}">{escape(spec["title"])}</text>

  <!-- description -->
{chr(10).join(desc_svgs)}
{extra}

  <!-- tags -->
  {chips}
</svg>
'''


# ---------------------------------------------------------------------------
# 3. Open Source Ledger Cards (388 x 214)
# ---------------------------------------------------------------------------
def oss_icon_defs_and_markup(slug: str, uid: str, t: dict) -> tuple[str, str]:
    """Return (clip_def, icon_group) for a 36x36 official OSS project icon."""
    clip_id = f"{uid}_iconclip"
    clip_def = f'    <clipPath id="{clip_id}"><rect x="0" y="0" width="36" height="36" rx="9" /></clipPath>'

    if slug == "pawbench":
        # Official PawBench favicon vector scaled cleanly into 36x36
        body = (
            f'<g clip-path="url(#{clip_id})">'
            f'<g transform="scale(0.5625)">'
            f'<rect width="64" height="64" rx="14" fill="#0f766e" />'
            f'<g fill="#ffffff">'
            f'<ellipse cx="32" cy="40" rx="13" ry="10" />'
            f'<circle cx="16" cy="26" r="6" />'
            f'<circle cx="48" cy="26" r="6" />'
            f'<circle cx="22" cy="14" r="5" />'
            f'<circle cx="42" cy="14" r="5" />'
            f'</g></g></g>'
            f'<rect x="0.5" y="0.5" width="35" height="35" rx="8.5" fill="none" stroke="{t["panel_border"]}" stroke-width="1" />'
        )
        return clip_def, body

    png_map = {
        "orca": "orca.png",
        "cc-switch": "cc-switch.png",
        "magpie": "magpie.png",
        "agnes-harness": "agnes-harness.png",
        "magpie-plugins": "magpie.png",
    }
    png_path = OSS_ICONS / png_map[slug]
    b64 = base64.b64encode(png_path.read_bytes()).decode("ascii")
    extra_badge = ""
    if slug == "magpie-plugins":
        extra_badge = (
            f'<circle cx="31" cy="31" r="7.5" fill="{t["emerald"]}" stroke="{t["bg0"]}" stroke-width="2" />'
            f'<path d="M28.2 31 h5.6 M31 28.2 v5.6" stroke="#ffffff" stroke-width="1.8" stroke-linecap="round" />'
        )
    body = (
        f'<rect x="0" y="0" width="36" height="36" rx="9" fill="{t["panel"]}" />'
        f'<image href="data:image/png;base64,{b64}" x="0" y="0" width="36" height="36" '
        f'preserveAspectRatio="xMidYMid slice" clip-path="url(#{clip_id})" />'
        f'<rect x="0.5" y="0.5" width="35" height="35" rx="8.5" fill="none" stroke="{t["panel_border"]}" stroke-width="1" />'
        f'{extra_badge}'
    )
    return clip_def, body


def build_oss_card(spec: dict, theme_name: str) -> str:
    t = THEMES[theme_name]
    w, h = 388, 214
    badge_color = t[spec["badge_color"]]
    badge_soft = t[f'{spec["badge_color"]}_soft']
    uid = f'oss_{spec["slug"].replace("-", "_")}_{theme_name}'

    owner, repo = spec["repo"].split("/", 1)
    icon_clip, icon_body = oss_icon_defs_and_markup(spec["slug"], uid, t)

    # Top-right contribution status pill
    b_text = spec["badge"]
    bw = round(text_width_mono(b_text, 10.5) + 18, 1)
    bx = w - 22 - bw
    badge_svg, _ = pill(bx, 18, b_text, badge_soft, badge_color, badge_color,
                        font_size=10.5, height=22, pad_x=9, bold=True)

    desc_svgs = []
    for i, line in enumerate(spec["desc"]):
        desc_svgs.append(
            f'  <text x="22" y="{88 + i * 19}" class="sans" font-size="12.5" fill="{t["fg_sub"]}">{escape(line)}</text>'
        )

    chips = chip_row(22, h - 38, spec["tags"], t, gap=7, font_size=10.5, height=21)
    defs = base_defs(uid, t, badge_color).replace("  </defs>", f"{icon_clip}\n  </defs>")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="{uid}_title">
  <title id="{uid}_title">{escape(spec["repo"])} ({escape(spec["badge"])})</title>
{defs}
{card_shell(uid, w, h, t, badge_color)}

  <!-- official project icon + owner / repo header -->
  <g transform="translate(22, 22)">
    {icon_body}
  </g>
  <text x="68" y="35" class="mono" font-size="11" fill="{t["fg_dim"]}">{escape(owner)}/</text>
  <text x="68" y="57" class="sans" font-size="18.5" font-weight="700" fill="{t["fg"]}">{escape(repo)}</text>
  {badge_svg}

  <!-- project summary -->
{chr(10).join(desc_svgs)}

  <!-- contribution ledger strip -->
  <rect x="20" y="122" width="{w - 40}" height="38" rx="8" fill="{t["panel"]}" stroke="{t["panel_border"]}" stroke-width="1" />
  <text x="31" y="137" class="mono" font-size="9.5" font-weight="700" fill="{badge_color}">{escape(spec["contrib_label"])}</text>
  <text x="31" y="152" class="mono" font-size="10.8" fill="{t["fg"]}">{escape(spec["contrib"])}</text>

  <!-- stack tags -->
  {chips}
</svg>
'''


# ---------------------------------------------------------------------------
# 4. Control-Plane Stack Matrix (1200 x 192)
# ---------------------------------------------------------------------------
def build_stack_matrix(theme_name: str) -> str:
    t = THEMES[theme_name]
    uid = f"stack_{theme_name}"
    W, H = 1200, 170

    cols = [
        ("01 · AI & HARNESS", "orange", ["LangGraph", "MCP", "PyTorch", "MLX", "TypeSafe Jev", "Eval"]),
        ("02 · RUNTIME & WEB", "cyan", ["Python", "TypeScript", "FastAPI", "React", "Node.js", "PostgreSQL"]),
        ("03 · SYSTEMS & OPS", "emerald", ["Docker", "Linux", "macOS", "Shell", "C", "Git", "SONiC"]),
        ("04 · AGENT FLEET", "violet", ["Claude Code", "Codex", "oh-my-pi", "Cursor", "Gemini", "Grok"]),
    ]

    col_w = 272
    gap = 18
    x_start = 28
    col_blocks = []

    for idx, (heading, cname, items) in enumerate(cols):
        cx = x_start + idx * (col_w + gap)
        col = t[cname]
        # Wrap chips into two clean rows inside each column
        chip_svgs = []
        cur_x = cx + 14
        cur_y = 82
        max_x = cx + col_w - 14
        for item in items:
            pw = round(text_width_mono(item, 11) + 18, 1)
            if cur_x + pw > max_x:
                cur_x = cx + 14
                cur_y += 30
            p, w = pill(cur_x, cur_y, item, t["bg0"], t["chip_border"], t["fg"],
                        font_size=11, height=23, pad_x=9)
            chip_svgs.append("    " + p)
            cur_x += w + 7

        col_blocks.append(
            f'  <g>\n'
            f'    <rect x="{cx}" y="44" width="{col_w}" height="106" rx="12" fill="{t["panel"]}" stroke="{t["panel_border"]}" stroke-width="1" />\n'
            f'    <rect x="{cx + 14}" y="45" width="90" height="2.2" rx="1.1" fill="{col}" />\n'
            f'    <text x="{cx + 14}" y="68" class="mono" font-size="11.5" font-weight="700" fill="{col}">{escape(heading)}</text>\n'
            + "\n".join(chip_svgs)
            + "\n  </g>"
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="{uid}_title">
  <title id="{uid}_title">Technical Stack Matrix</title>
{base_defs(uid, t, t["violet"])}
{card_shell(uid, W, H, t, t["violet"])}

  <text x="28" y="29" class="mono" font-size="12" font-weight="700" fill="{t["fg"]}">TOOLING MATRIX <tspan fill="{t["fg_dim"]}">//</tspan> <tspan fill="{t["violet"]}">DAILY STACK &amp; FLEET</tspan></text>
  <text x="1172" y="29" text-anchor="end" class="mono" font-size="11" fill="{t["fg_dim"]}">write less · verify more</text>

{chr(10).join(col_blocks)}
</svg>
'''


# ---------------------------------------------------------------------------
# Data Definitions (Single Source of Truth)
# ---------------------------------------------------------------------------
PROJECTS = [
    # Row 1: 744 + 432 (height 248)
    {
        "slug": "agent-friendly-repo",
        "size": (744, 248),
        "kicker": "01 · HARNESS SKILL",
        "title": "agent-friendly-repo",
        "icon": "harness",
        "color": "orange",
        "meta": [("★ 4", True), ("MIT", False)],
        "desc": [
            "Turns any repository into an agent-friendly harness:",
            "humans align design & scope while workers and",
            "independent verifiers deliver within granted authority.",
        ],
        "tags": ["Python", "Agent Skills", "Harness Engineering", "Verifiers"],
        "diagram": "afr",
    },
    {
        "slug": "omp-anvil",
        "size": (432, 248),
        "kicker": "02 · WORKER HOST",
        "title": "omp-anvil",
        "icon": "anvil",
        "color": "cyan",
        "meta": [("NEW", True), ("MIT", False)],
        "desc": [
            "Open-source Oh My Pi worker host for LCP's",
            "local execution layer — bring-your-own model",
            "providers, role routing & specialist subagents.",
        ],
        "tags": ["TypeScript", "Routing", "Subagents"],
    },
    # Row 2: 432 + 744 (height 248, serpentine flip!)
    {
        "slug": "dynamic-article",
        "size": (432, 248),
        "kicker": "03 · PAPER SKILL",
        "title": "dynamic-article",
        "icon": "article",
        "color": "pink",
        "meta": [("★ 2", True), ("MIT", False)],
        "desc": [
            "Agent skill turning papers & technical notes",
            "into self-contained animated one-page preprints",
            "with synced highlights & 24s silent loops.",
        ],
        "tags": ["HTML", "Agent Skills", "24s Loop"],
    },
    {
        "slug": "jevloop",
        "size": (744, 248),
        "kicker": "04 · AGENT RUNTIME",
        "title": "jevloop",
        "icon": "jevloop",
        "color": "cyan",
        "meta": [("★ 11", True), ("Apache-2.0", False)],
        "desc": [
            "A Jev-driven general-purpose agent harness for faster,",
            "lower-cost execution — guarded tools, Docker sandboxes,",
            "and side-by-side benchmarks against LLM-only agents.",
        ],
        "tags": ["Python", "TypeSafe Jev", "Docker", "LLM Eval"],
        "diagram": "jevloop",
    },
    # Row 3: 388 x 3 (height 214)
    {
        "slug": "loop-engineering",
        "size": (388, 214),
        "kicker": "05 · GOAL LOOPS",
        "title": "loop-engineering",
        "icon": "loop",
        "color": "violet",
        "meta": [("★ 2", True), ("MIT", False)],
        "desc": [
            "Maker-checker goal loops for coding agents:",
            "visible previews, checkpoints & stop bounds.",
        ],
        "tags": ["Agent Skills", "Verification"],
    },
    {
        "slug": "omnicell-agent",
        "size": (388, 214),
        "kicker": "06 · APPLIED AI",
        "title": "OmniCell-Agent",
        "icon": "cell",
        "color": "emerald",
        "meta": [("scRNA-seq", False)],
        "desc": [
            "Observable research agent for reproducible",
            "single-cell RNA-seq analysis workflows.",
        ],
        "tags": ["LangGraph", "FastAPI", "React"],
    },
    {
        "slug": "jaeger-mcp",
        "size": (388, 214),
        "kicker": "07 · OBSERVABILITY",
        "title": "jaeger-mcp",
        "icon": "trace",
        "color": "emerald",
        "meta": [("★ 1", True), ("MCP", False)],
        "desc": [
            "Read-only, privacy-aware MCP server for",
            "querying and summarizing Jaeger traces.",
        ],
        "tags": ["Python", "MCP", "Jaeger"],
    },
]

OSS_CONTRIBUTIONS = [
    {
        "slug": "orca",
        "repo": "stablyai/orca",
        "badge": "MERGED PR",
        "badge_color": "emerald",
        "desc": [
            "Parallel coding-agent fleet ADE across",
            "desktop, mobile & remote runtimes.",
        ],
        "contrib_label": "CONTRIBUTION",
        "contrib": "#24964 restore fix · CLI & subagent UX",
        "tags": ["TypeScript", "Electron", "MIT"],
    },
    {
        "slug": "cc-switch",
        "repo": "farion1231/cc-switch",
        "badge": "3 MERGED PRs",
        "badge_color": "emerald",
        "desc": [
            "Cross-platform provider proxy & switcher",
            "for Claude Code, Codex & coding agents.",
        ],
        "contrib_label": "CONTRIBUTIONS",
        "contrib": "#7936 #7876 #7868 proxy & reasoning fixes",
        "tags": ["Rust", "Tauri", "MIT"],
    },
    {
        "slug": "magpie",
        "repo": "yetone/magpie",
        "badge": "13+ ISSUES",
        "badge_color": "amber",
        "desc": [
            "Multi-plan quota pool & routing gateway",
            "for coding agents (issues-only upstream).",
        ],
        "contrib_label": "ISSUE REPORTS & DIAGNOSIS",
        "contrib": "429 backoff · routing · agy/omp · perf",
        "tags": ["Go", "Issues-Only", "MIT"],
    },
    {
        "slug": "agnes-harness",
        "repo": "AgnesAI-Labs/agnes-harness",
        "badge": "MERGED PR",
        "badge_color": "emerald",
        "desc": [
            "Pluggable agent harness built for trust",
            "in Forward Deployed Engineering (FDE).",
        ],
        "contrib_label": "CONTRIBUTION",
        "contrib": "#705 runtime web embed & CSP frame-src",
        "tags": ["TypeScript", "FDE", "Apache-2.0"],
    },
    {
        "slug": "magpie-plugins",
        "repo": "magpie-community/plugins",
        "badge": "MERGED PR",
        "badge_color": "emerald",
        "desc": [
            "Community OpenCode & Magpie provider",
            "and agent-office plugin ecosystem.",
        ],
        "contrib_label": "CONTRIBUTION",
        "contrib": "#2166 agy support, omp scan & tags",
        "tags": ["JavaScript", "Plugins", "MIT"],
    },
    {
        "slug": "pawbench",
        "repo": "agentscope-ai/PawBench",
        "badge": "2 MERGED PRs",
        "badge_color": "emerald",
        "desc": [
            "Benchmark suite for evaluating",
            "LLM × agent harness performance.",
        ],
        "contrib_label": "CONTRIBUTIONS",
        "contrib": "#15 #16 PDDL grader deps & staging",
        "tags": ["Python", "Eval", "Apache-2.0"],
    },
]


def main() -> None:
    CARDS.mkdir(parents=True, exist_ok=True)
    written = 0

    for theme in ("dark", "light"):
        (ASSETS / f"arch-blueprint-{theme}.svg").write_text(
            build_arch_blueprint(theme), encoding="utf-8"
        )
        written += 1

        (ASSETS / f"stack-matrix-{theme}.svg").write_text(
            build_stack_matrix(theme), encoding="utf-8"
        )
        written += 1

        for spec in PROJECTS:
            path = CARDS / f'proj-{spec["slug"]}-{theme}.svg'
            path.write_text(build_project_card(spec, theme), encoding="utf-8")
            written += 1

        for spec in OSS_CONTRIBUTIONS:
            path = CARDS / f'oss-{spec["slug"]}-{theme}.svg'
            path.write_text(build_oss_card(spec, theme), encoding="utf-8")
            written += 1

    print(f"Generated {written} dual-theme SVG assets in {ASSETS}")


if __name__ == "__main__":
    main()
