F = "font-family:'DejaVu Sans',Arial,sans-serif"
def node(x, y, t, fill="#fff", stroke="#3b3a36"):
    return f'<circle cx="{x}" cy="{y}" r="16" fill="{fill}" stroke="{stroke}" stroke-width="2.5"/><text x="{x}" y="{y+5}" text-anchor="middle" font-size="13" font-weight="700" fill="#3b3a36">{t}</text>'
def git():
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="620" height="300" viewBox="0 0 620 300" style="{F}"><rect width="620" height="300" rx="14" fill="#F7F5EF"/>']
    for oy, lab in ((20, "Prima"), (160, "Dopo il rebase")):
        s.append(f'<text x="24" y="{oy+22}" font-size="15" font-weight="700" fill="#3b3a36">{lab}</text>')
    # prima
    y1, y2 = 85, 135
    s.append(f'<line x1="70" y1="{y1}" x2="330" y2="{y1}" stroke="#3b3a36" stroke-width="3"/>')
    s.append(f'<path d="M150 {y1} C 175 {y1}, 175 {y2}, 210 {y2} L 300 {y2}" fill="none" stroke="#7C5CC4" stroke-width="3"/>')
    for x, t in ((70, "A"), (150, "B"), (330, "C")): s.append(node(x, y1, t))
    for x, t in ((230, "D"), (300, "E")): s.append(node(x, y2, t, "#EDE5FF", "#7C5CC4"))
    s.append(f'<text x="360" y="{y1+5}" font-size="13" fill="#3b3a36">main</text><text x="330" y="{y2+5}" font-size="13" fill="#7C5CC4">feature</text>')
    # dopo
    y = 240
    s.append(f'<line x1="70" y1="{y}" x2="490" y2="{y}" stroke="#3b3a36" stroke-width="3"/>')
    s.append(f'<line x1="330" y1="{y}" x2="490" y2="{y}" stroke="#7C5CC4" stroke-width="3"/>')
    for x, t in ((70, "A"), (150, "B"), (330, "C")): s.append(node(x, y, t))
    for x, t in ((410, "D′"), (490, "E′")): s.append(node(x, y, t, "#EDE5FF", "#7C5CC4"))
    s.append(f'<text x="520" y="{y+5}" font-size="13" fill="#7C5CC4">feature</text>')
    s.append('</svg>'); return "".join(s)
def wip():
    cols = (("Da fare", ["Login", "Report", "Export", "Filtri"], "#FFF1A8"), ("In corso · max 3", ["API", "Test UAT", "Grafici"], "#CFE4FF"), ("Fatto", ["Kick-off", "Mockup"], "#CFF0D8"))
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="620" height="300" viewBox="0 0 620 300" style="{F}"><rect width="620" height="300" rx="14" fill="#F7F5EF"/>']
    for i, (t, items, c) in enumerate(cols):
        x = 20 + i * 200
        s.append(f'<rect x="{x}" y="20" width="180" height="260" rx="10" fill="#fff" stroke="#E2DED3"/>')
        s.append(f'<text x="{x+14}" y="46" font-size="14" font-weight="700" fill="#3b3a36">{t}</text>')
        for j, it in enumerate(items):
            yy = 62 + j * 52
            s.append(f'<rect x="{x+12}" y="{yy}" width="156" height="42" rx="4" fill="{c}"/><text x="{x+24}" y="{yy+26}" font-size="13" fill="#3b3a36">{it}</text>')
    s.append('</svg>'); return "".join(s)
def piramide():
    lv = ["Costituzione e leggi costituzionali", "Leggi e atti con forza di legge", "Regolamenti", "Usi"]
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="620" height="320" viewBox="0 0 620 320" style="{F}"><rect width="620" height="320" rx="14" fill="#F7F5EF"/>']
    cols = ["#FFDDB8", "#FFF1A8", "#CFE4FF", "#CFF0D8"]
    for i, t in enumerate(lv):
        top, bot = 30 + i * 68, 30 + (i + 1) * 68 - 6
        w1, w2 = 330 + i * 64, 330 + (i + 1) * 64 - 8
        cx = 310
        s.append(f'<polygon points="{cx-w1/2},{top} {cx+w1/2},{top} {cx+w2/2},{bot} {cx-w2/2},{bot}" fill="{cols[i]}" stroke="#3b3a36" stroke-opacity=".25"/>')
        s.append(f'<text x="{cx}" y="{(top+bot)/2+5}" text-anchor="middle" font-size="14" font-weight="700" fill="#3b3a36">{t}</text>')
    s.append('</svg>'); return "".join(s)
def termini():
    s = [f'<svg xmlns="http://www.w3.org/2000/svg" width="620" height="260" viewBox="0 0 620 260" style="{F}"><rect width="620" height="260" rx="14" fill="#F7F5EF"/>']
    boxes = (("Sentenza", "di primo grado", "#FFF1A8"), ("Appello", "", "#CFE4FF"), ("Cassazione", "", "#FFDDB8"))
    for i, (t, sub, c) in enumerate(boxes):
        x = 24 + i * 204
        s.append(f'<rect x="{x}" y="50" width="160" height="70" rx="10" fill="{c}" stroke="#3b3a36" stroke-opacity=".25"/>')
        s.append(f'<text x="{x+80}" y="{80 if sub else 90}" text-anchor="middle" font-size="16" font-weight="700" fill="#3b3a36">{t}</text>')
        if sub: s.append(f'<text x="{x+80}" y="102" text-anchor="middle" font-size="13" fill="#3b3a36">{sub}</text>')
    for i, lab in enumerate(("30 giorni", "60 giorni")):
        x = 24 + i * 204 + 160
        s.append(f'<line x1="{x+6}" y1="85" x2="{x+38}" y2="85" stroke="#3b3a36" stroke-width="2.5"/><polygon points="{x+38},79 {x+44},85 {x+38},91" fill="#3b3a36"/>')
        s.append(f'<text x="{x+22}" y="148" text-anchor="middle" font-size="13" font-weight="700" fill="#3b3a36">{lab}</text>')
    s.append('<text x="310" y="180" text-anchor="middle" font-size="13" fill="#3b3a36">dalla notifica della sentenza (art. 325 c.p.c.)</text>')
    s.append('<text x="310" y="216" text-anchor="middle" font-size="13" fill="#3b3a36">Senza notifica: 6 mesi dalla pubblicazione (art. 327 c.p.c.)</text>')
    s.append('</svg>'); return "".join(s)
