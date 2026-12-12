"""The maker's plate that closes every README.

    python3 plate.py path/to/plate.json

Writes <out>-dark.svg and <out>-light.svg next to the JSON. Two kinds:
  engine  the full plate of a featured project: name, signature, spec line and a serial
          of real bytes the project produces ("serial", hex) or real text ("serial_text",
          one string per line), pinned by one of its tests.
  tag     the riveted tag of a learning project: one line of name and signature, the spec
          line and a short serial.
"""
import json
import math
import os
import sys
from xml.sax.saxutils import escape

FONT = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
SIGNATURE_FONT = "Georgia,'Times New Roman',serif"
MAKER = "Ymid Ortega"

THEMES = {
    "dark": dict(value="#e0708a", plate=("#2b3138", "#1b1f24", "#272c33"), plate_edge="#454d57", cut="#aeb7c1",
                 lip="#0b0e12", screw=("#5b636d", "#1d2228"), slot="#0b0e12", sheen="#ffffff"),
    "light": dict(value="#800020", plate=("#f3f5f7", "#d6dbe0", "#eceff2"), plate_edge="#b4bcc5", cut="#4b535c",
                  lip="#ffffff", screw=("#fbfcfd", "#9aa3ad"), slot="#4b535c", sheen="#000000"),
}


def engraved(c, x, y, s, size, extra="", anchor="middle", fill=None):
    s = escape(s)
    return (f'<text x="{x}" y="{y + 1}" font-size="{size}" fill="{c["lip"]}" fill-opacity="0.55" text-anchor="{anchor}" {extra}>{s}</text>\n'
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill or c["cut"]}" text-anchor="{anchor}" {extra}>{s}</text>')


def metal(c, W, H, px, py, pw, ph, rx):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="{FONT}">',
            '<defs>',
            f'<linearGradient id="metal" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c["plate"][0]}"/>'
            f'<stop offset="0.55" stop-color="{c["plate"][1]}"/><stop offset="1" stop-color="{c["plate"][2]}"/></linearGradient>',
            f'<pattern id="brush" width="7" height="3" patternUnits="userSpaceOnUse"><line x1="0" y1="1.5" x2="7" y2="1.5" stroke="{c["sheen"]}" stroke-opacity="0.045" stroke-width="0.8"/></pattern>',
            f'<radialGradient id="screw" cx="0.35" cy="0.3" r="0.8"><stop offset="0" stop-color="{c["screw"][0]}"/><stop offset="1" stop-color="{c["screw"][1]}"/></radialGradient>',
            '</defs>',
            f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="{rx}" fill="url(#metal)" stroke="{c["plate_edge"]}"/>',
            f'<rect x="{px}" y="{py}" width="{pw}" height="{ph}" rx="{rx}" fill="url(#brush)"/>',
            f'<rect x="{px + 7}" y="{py + 7}" width="{pw - 14}" height="{ph - 14}" rx="{rx - 5}" fill="none" stroke="{c["cut"]}" stroke-opacity="0.35"/>']


def screw(c, sx, sy, angle, r=8.5):
    return [f'<circle cx="{sx}" cy="{sy}" r="{r}" fill="url(#screw)" stroke="{c["plate_edge"]}"/>',
            f'<line x1="{sx - r + 3}" y1="{sy}" x2="{sx + r - 3}" y2="{sy}" stroke="{c["slot"]}" stroke-width="1.8" stroke-linecap="round" transform="rotate({angle} {sx} {sy})"/>']


def accent_mask(spec, data):
    rule = spec.get("accent", "nonzero")
    if rule == "nonzero":
        return [b != 0 for b in data]
    marked = [False] * len(data)
    for start, end in rule:
        for i in range(start, end):
            marked[i] = True
    return marked


def serial_lines(spec, data):
    per_line = spec.get("per_line") or math.ceil(len(data) / math.ceil(len(data) / 37))
    return [range(i, min(i + per_line, len(data))) for i in range(0, len(data), per_line)]


def engine(spec, t):
    c = THEMES[t]
    text = spec.get("serial_text")
    data = b"" if text else bytes.fromhex(spec["serial"].replace(" ", ""))
    lines = text or serial_lines(spec, data)
    extra = 16 * (len(lines) - 2)
    W, H = 880, 276 + extra
    px, py, pw, ph = 40, 12, 800, 252 + extra
    out = metal(c, W, H, px, py, pw, ph, 16)
    for (sx, sy), angle in zip([(px + 26, py + 26), (px + pw - 26, py + 26), (px + 26, py + ph - 26), (px + pw - 26, py + ph - 26)],
                               [23, -41, 67, 12]):
        out += screw(c, sx, sy, angle)
    cx = W // 2
    out.append(engraved(c, cx, py + 42, spec["name"].upper(), 13, 'letter-spacing="7" font-weight="600"'))
    out.append(engraved(c, cx, py + 70, "HANDBUILT BY", 9, 'letter-spacing="4"'))
    out.append(engraved(c, cx, py + 106, MAKER, 32, f'font-family="{SIGNATURE_FONT}" font-style="italic"', fill=c["value"]))
    out.append(engraved(c, cx, py + 134, spec["spec"], 10, 'letter-spacing="2"'))
    out.append(f'<line x1="{px + 120}" y1="{py + 152}" x2="{px + pw - 120}" y2="{py + 152}" stroke="{c["cut"]}" stroke-opacity="0.4"/>')
    out.append(engraved(c, cx, py + 172, spec["serial_label"], 9, 'letter-spacing="1.5"'))
    if text:
        for li, line in enumerate(text):
            out.append(engraved(c, cx, py + 194 + li * 16, line, 10, 'font-weight="600"'))
        out.append("</svg>")
        return "\n".join(out) + "\n"
    hexes = [f"{b:02X}" for b in data]
    accent = accent_mask(spec, data)
    for li, chunk in enumerate(lines):
        y = py + 194 + li * 16
        cw = 18.4
        start = cx - (len(chunk) * cw) / 2 + cw / 2
        for k, i in enumerate(chunk):
            x = round(start + k * cw, 1)
            if accent[i]:
                out.append(engraved(c, x, y, hexes[i], 10, 'font-weight="600"', fill=c["value"]))
            elif data[i]:
                out.append(engraved(c, x, y, hexes[i], 10, 'font-weight="600"'))
            else:
                out.append(f'<text x="{x}" y="{y}" font-size="10" fill="{c["cut"]}" fill-opacity="0.45" text-anchor="middle">{hexes[i]}</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def tag(spec, t):
    c = THEMES[t]
    W, H = 880, 140
    px, py, pw, ph = 80, 12, 720, 116
    out = metal(c, W, H, px, py, pw, ph, 10)
    for sx, angle in ((px + 24, 34), (px + pw - 24, -52)):
        out += screw(c, sx, py + ph / 2, angle, r=7)
    cx = W // 2
    name = escape(spec["name"].upper())
    line = (f'<tspan font-size="12" font-weight="600" letter-spacing="5">{name}</tspan>'
            f'<tspan font-size="9" letter-spacing="3" dx="14">HANDBUILT BY</tspan>'
            f'<tspan font-size="20" font-family="{SIGNATURE_FONT}" font-style="italic" dx="10" fill="{{sig}}">{MAKER}</tspan>')
    y = py + 40
    out.append(f'<text x="{cx}" y="{y + 1}" fill="{c["lip"]}" fill-opacity="0.55" text-anchor="middle">{line.format(sig=c["lip"])}</text>')
    out.append(f'<text x="{cx}" y="{y}" fill="{c["cut"]}" text-anchor="middle">{line.format(sig=c["value"])}</text>')
    out.append(engraved(c, cx, py + 64, spec["spec"], 9, 'letter-spacing="2"'))
    out.append(f'<line x1="{px + 90}" y1="{py + 76}" x2="{px + pw - 90}" y2="{py + 76}" stroke="{c["cut"]}" stroke-opacity="0.35"/>')
    out.append(engraved(c, cx, py + 96, spec["serial_label"] + "  " + spec["serial"], 10, 'letter-spacing="1"'))
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main(path):
    spec = json.load(open(path))
    draw = {"engine": engine, "tag": tag}[spec["kind"]]
    base = os.path.join(os.path.dirname(os.path.abspath(path)), spec["out"])
    for t in THEMES:
        with open(f"{base}-{t}.svg", "w") as f:
            f.write(draw(spec, t))
        print(f"{base}-{t}.svg")


if __name__ == "__main__":
    main(sys.argv[1])
