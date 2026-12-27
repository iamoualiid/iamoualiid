"""Draws the graphics on this profile and writes README.md.

    pip install fonttools
    python build.py

Contribution and language figures come from GitHub's public pages, so they only
include private work if "Private contributions" is switched on for the profile.

To show another project, add the topic "featured" to its repository on GitHub.
Its name, description and year are picked up on the next daily update. To word
one differently, give it an entry in PROJECTS below. The list holds the
MOST_PROJECTS most recently worked on.
"""
import json
import math
import os
import re
import urllib.request
from datetime import date
from html import escape
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

USER = "iamoualiid"
NAME = ("Oualid", "Benhamou")
TAGLINE = ("Machine learning,", "desktop and web.")
TOPIC = "featured"
MOST_PROJECTS = 8
PROJECTS = {  # shown without needing the topic. repo: (title, description, shorter description for phones)
    "dailycheck-app": ("DailyCheck", "Daily check-in for habits, projects, meals and clothes",
                       "Habits, projects, meals and clothes"),
    "ai-writing-assistant": ("AI writing assistant", "Summarises an article and links it to passages in a PDF",
                             "Links articles to passages in a PDF"),
    "churn-cml": ("Churn prediction", "Three ways to handle imbalanced data, scored on every push",
                  "Imbalanced data, scored on every push"),
    "JavaFX-Chat-Application": ("JavaFX chat", "Socket server that relays messages to every client",
                                "Socket server and desktop client"),
    "tetris-game-js": ("Tetris", "The classic game in the browser, no framework", "Browser game, no framework"),
}
TOOLS = [
    ("Machine learning", "Python, scikit-learn, pandas, Hugging Face Transformers, GitHub Actions"),
    ("Desktop", "Java, JavaFX"),
    ("Web", "TypeScript, Next.js, React, Tailwind CSS, Supabase"),
]
MARKUP = {"HTML", "CSS", "SCSS"}  # left out of the language chart

THEMES = {
    "dark": dict(
        page="#0d1117", hero="#07090b", edge="#23282e", ink="#ffffff", soft="#a3adb8", rule="#3a424c", grid="#21272e",
        wave=("#1c6d8c", "#8ff3ff", "#ffffff", "#ff9a62"), floor="#161c23", floor_edge="#2a323b",
        ramp=("#17687a", "#5fdcec"), line="#1fa3b8", inside="#0a0a0a",
        lang={"Python": "#1fa3b8", "JavaScript": "#e8743b", "Java": "#5b7fe8", "TypeScript": "#c98a12"},
        extra="#d4568c", other="#7d8793"),
    "light": dict(
        page="#ffffff", hero="#f4f4f1", edge="#deded8", ink="#0a0a0a", soft="#55595e", rule="#0a0a0a", grid="#e4e6e8",
        wave=("#7fb9c6", "#0b8fa3", "#0a3a47", "#d95a1e"), floor="#eef0f1", floor_edge="#d3d7da",
        ramp=("#7cc7d3", "#0a6b7b"), line="#0b8fa3", inside="#ffffff",
        lang={"Python": "#0b8fa3", "JavaScript": "#d95a1e", "Java": "#3f63d6", "TypeScript": "#b57a00"},
        extra="#c23f78", other="#6b737c"),
}

ROOT = Path(__file__).parent
OUT = ROOT / "assets"


# ------------------------------------------------------------------ data
def fetch(url):
    headers = {"User-Agent": "profile-readme"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read().decode("utf-8")


def load_months():
    """{(year, month): contributions} from the month the account was opened."""
    joined = json.loads(fetch(f"https://api.github.com/users/{USER}"))["created_at"]
    start, today = (int(joined[:4]), int(joined[5:7])), date.today()
    months = {(y, m): 0 for y in range(start[0], today.year + 1) for m in range(1, 13)
              if start <= (y, m) <= (today.year, today.month)}
    for year in range(start[0], today.year + 1):
        page = fetch(f"https://github.com/users/{USER}/contributions?from={year}-01-01&to={year}-12-31")
        days = {}
        for cell in re.findall(r"<td[^>]*data-date[^>]*>", page):
            days[re.search(r'\bid="([^"]+)"', cell)[1]] = re.search(r'data-date="([^"]+)"', cell)[1]
        tips = re.findall(r'<tool-tip[^>]*\bfor="([^"]+)"[^>]*>\s*(No|[\d,]+) contribution', page)
        if len(days) < 300 or len(tips) < 300:  # page layout changed: keep the old charts
            raise SystemExit(f"Could not read the {year} contribution calendar")
        for ref, count in tips:
            key = tuple(map(int, days[ref].split("-")[:2]))
            if count != "No" and key in months:
                months[key] += int(count.replace(",", ""))
    return months


def load_repos():
    repos, page = [], 1
    while True:
        batch = json.loads(fetch(f"https://api.github.com/users/{USER}/repos?per_page=100&page={page}"))
        repos += batch
        if len(batch) < 100:
            return repos
        page += 1


def pick_projects(repos):
    """Repos in PROJECTS plus any tagged with TOPIC, most recently worked on first."""
    chosen = []
    for repo in sorted(repos, key=lambda r: r["pushed_at"] or r["created_at"], reverse=True):
        name = repo["name"]
        if name in PROJECTS:
            title, desc, short = PROJECTS[name]
        elif TOPIC in repo.get("topics", []) and name.lower() != USER.lower():
            words = re.sub(r"[-_.]+", " ", name).strip()
            title = words[:1].upper() + words[1:]
            desc = short = (repo["description"] or "").strip().rstrip(".")
        else:
            continue
        chosen.append((name, title, desc, short, (repo["pushed_at"] or repo["created_at"])[:4]))
    return chosen[:MOST_PROJECTS]


def load_languages(repos):
    """Average language mix of the projects, so one large project can't drown out the rest."""
    totals = {}
    for repo in repos:
        if repo["fork"] or repo["name"].lower() == USER.lower():
            continue
        sizes = json.loads(fetch(repo["languages_url"]))
        for lang, size in sizes.items():
            if lang not in MARKUP:
                totals[lang] = totals.get(lang, 0) + size / sum(sizes.values())
    if not totals:
        raise SystemExit("Could not read any repository languages")
    ranked = sorted(totals.items(), key=lambda kv: -kv[1])
    if len(ranked) > 5:
        ranked = ranked[:4] + [("Other", sum(v for _, v in ranked[4:]))]
    whole = sum(v for _, v in ranked)
    return [(k, v / whole) for k, v in ranked]


# ------------------------------------------------------------------ drawing
FONT = TTFont(ROOT / "fonts" / "Geist-Regular.ttf")
GLYPHS, CMAP, UPM = FONT.getGlyphSet(), FONT.getBestCmap(), FONT["head"].unitsPerEm


def width(s, size, track=0.0):
    return sum(GLYPHS[CMAP[ord(c)]].width + track * UPM for c in s) * size / UPM


def fit(s, size, room, track=0.0):
    """Drop characters the font lacks (emoji, for example) and shorten to fit."""
    s = " ".join("".join(c for c in s if ord(c) in CMAP).split())
    if width(s, size, track) <= room:
        return s
    while s and width(s + "...", size, track) > room:
        s = s[:-1]
    return s.rstrip(" ,.;:-") + "..."


class Canvas:
    """An SVG whose text is drawn as outlines, so it looks the same everywhere."""

    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.defs, self.used, self.css, self.body = [], set(), "", []

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, size, fill, weight=0.0, track=0.0, anchor="start"):
        s, k, pen_x, uses = str(s), size / UPM, 0, []
        x -= {"start": 0, "middle": .5, "end": 1}[anchor] * width(s, size, track)
        for ch in s:
            name = CMAP[ord(ch)]
            if name not in self.used:
                self.used.add(name)
                pen = SVGPathPen(GLYPHS, ntos=lambda v: f"{v:.0f}")
                GLYPHS[name].draw(pen)
                self.defs.append(f'<path id="g-{name}" d="{pen.getCommands()}"/>')
            uses.append(f'<use href="#g-{name}" x="{pen_x:.0f}"/>')
            pen_x += GLYPHS[name].width + track * UPM
        stroke = f' stroke="{fill}" stroke-width="{weight / k:.0f}"' if weight else ""
        self.add(f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})" fill="{fill}"{stroke}>{"".join(uses)}</g>')

    def rule(self, x1, x2, y, color, w=1.0):
        self.add(f'<path d="M{x1} {y}H{x2}" stroke="{color}" stroke-width="{w}"/>')

    def save(self, name):
        css = f"<style>{self.css}</style>" if self.css else ""
        (OUT / name).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" '
            f'role="img" aria-label="{escape(self.label)}">{css}<defs>{"".join(self.defs)}</defs>{"".join(self.body)}</svg>\n',
            encoding="utf-8")


def mix(a, b, t):
    pa, pb = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(pa, pb))


# Movement stops for visitors who ask their device for less of it.
MOTION = ".still{display:none}@media(prefers-reduced-motion:reduce){.move{display:none}.still{display:inline}}"


def hero(theme, t, narrow):
    W, H, pad = (412, 430, 18) if narrow else (828, 500, 20)
    cv = Canvas(W, H, f"{' '.join(NAME)}. {' '.join(TAGLINE)}")
    cv.css = MOTION
    cv.defs.append(f'<clipPath id="panel"><rect width="{W}" height="{H}" rx="14"/></clipPath>'
                   f'<linearGradient id="wave" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="{W}" y2="0">'
                   + "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in zip((0, .45, .75, 1), t["wave"]))
                   + "</linearGradient>")
    track = -.065
    size = (W - 2 * pad - 4) / (width(NAME[1], 1, track) - track)
    y1 = pad + size * .74
    y2 = y1 + size * .83

    rows, frames, cols = (20, 6, 26) if narrow else (28, 6, 44)
    top = y2 - size * .12

    def surface(r, f):
        z, phase = r / (rows - 1), 2 * math.pi * f / frames
        base, amp, pts = top + z ** 1.5 * (H - top + 20), (14 + z * 52) * (H - top) / 260, []
        for c in range(cols):
            u = c / (cols - 1) * 2 - 1
            wx = u * (1.2 + z * .55)
            h = (math.sin(wx * 3.1 + z * 3.4 + phase) * .55 + math.sin(wx * 5.3 - z * 5 + phase) * .28
                 + math.sin(wx * 1.7 + z * 7 - phase) * .35)
            pts.append(f"{W / 2 + u * W * (.51 + z * .39):.0f},{base - amp * h * (.45 + .55 * math.exp(-1.6 * (u - .25) ** 2)):.0f}")
        return "M" + " ".join(pts)

    move, still = [], []
    for r in range(rows):
        z = r / (rows - 1)
        style = f'stroke-width="{.6 + z * .8:.2f}" opacity="{.16 + .74 * z ** .8:.2f}"'
        shape = [surface(r, f) for f in range(frames)]
        still.append(f'<path d="{shape[0]}" {style}/>')
        move.append(f'<path d="{shape[0]}" {style}><animate attributeName="d" dur="16s" repeatCount="indefinite" '
                    f'values="{";".join(shape + shape[:1])}"/></path>')
    cv.add(f'<g clip-path="url(#panel)"><rect width="{W}" height="{H}" fill="{t["hero"]}"/><g fill="none" stroke="url(#wave)">'
           f'<g class="move">{"".join(move)}</g><g class="still">{"".join(still)}</g></g></g>'
           f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="14" fill="none" stroke="{t["edge"]}"/>')
    left = pad - size * .035
    cv.text(left, y1, NAME[0], size, t["ink"], size * .009, track)
    cv.text(left, y2, NAME[1], size, t["ink"], size * .009, track)
    tx, ts = left + width(NAME[0], size, track) + size * .2, 14 if narrow else 20
    for i, line in enumerate(TAGLINE):
        cv.text(tx, y1 - (1 - i) * ts * 1.35, line, ts, t["ink"])
    cv.save(f"hero{'-narrow' if narrow else ''}-{theme}.svg")


def project_alt(spec):
    return ". ".join(str(p) for p in (spec[1], spec[2], spec[4]) if p)


def project(theme, t, spec, narrow):
    repo, title, desc, short, year = spec
    W, H = (412, 78) if narrow else (828, 58)
    cv = Canvas(W, H, project_alt(spec))
    cv.rule(0, W, .75, t["rule"], 1.5)
    if narrow:
        cv.text(0, 34, fit(title, 23, W - 60, -.025), 23, t["ink"], .4, -.025)
        cv.text(0, 59, fit(short, 16, W), 16, t["soft"])
        cv.text(W, 34, year, 16, t["soft"], anchor="end")
    else:
        cv.text(0, 38, fit(title, 24, 256, -.025), 24, t["ink"], .4, -.025)
        cv.text(276, 37, fit(desc, 15.5, W - 276 - 60), 15.5, t["soft"])
        cv.text(W, 37, year, 15.5, t["soft"], anchor="end")
    cv.save(f"project-{repo}{'-narrow' if narrow else ''}-{theme}.svg".lower())


def isometric(theme, t, months, narrow):
    """One tower per month, one row per year, newest year at the front."""
    years = sorted({y for y, _ in months})[-6:]
    shown = {k: v for k, v in months.items() if k[0] in years}
    total, top = sum(months.values()), max(max(shown.values()), 1)
    since = min(months)
    W = 412 if narrow else 828
    a, tall = (21, 74) if narrow else (32, 120)      # half tile width, tallest tower
    b, n = a / 2, len(years)
    ox = n * a if narrow else W - 12 * a - 30           # x of the back corner
    oy = (176 if narrow else 44) + tall
    H = round(oy + (12 + n) * b + (30 if narrow else 34))
    names = "January February March April May June July August September October November December".split()
    best = max(months, key=lambda k: months[k])
    cv = Canvas(W, H, f"{total} contributions since {names[since[1] - 1]} {since[0]}. "
                      f"Busiest month: {names[best[1] - 1]} {best[0]}, with {months[best]}.")
    cv.css = MOTION
    pt = lambda m, y, h=0: (ox + (m - y) * a, oy + (m + y) * b - h)
    path = lambda pts: "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"
    g, move, still, labels = .07, [], [], []

    for (year, month), v in sorted(shown.items(), key=lambda kv: (kv[0][1] + years.index(kv[0][0]), kv[0])):
        m, y = month - 1, years.index(year)
        c = [(m + g, y + g), (m + 1 - g, y + g), (m + 1 - g, y + 1 - g), (m + g, y + 1 - g)]
        if not v:
            tile = f'<path d="{path([pt(*p) for p in c])}" fill="{t["floor"]}" stroke="{t["floor_edge"]}" stroke-width=".75"/>'
            move.append(tile)
            still.append(tile)
            continue
        h, color = 8 + (tall - 8) * v / top, mix(*t["ramp"], v / top)

        def faces(z):
            up, down = [pt(*p, z) for p in c], [pt(*p) for p in c]
            return [path([up[3], up[2], down[2], down[3]]), path([up[2], up[1], down[1], down[2]]), path(up)]

        delay = .15 + .05 * (m + y)
        for flat, full, shade in zip(faces(0), faces(h), (.28, .5, 0)):
            fill = mix(color, "#04141a", shade)
            still.append(f'<path d="{full}" fill="{fill}"/>')
            move.append(f'<path d="{full}" fill="{fill}"><animate attributeName="d" dur="{delay + .9:.2f}s" calcMode="spline" '
                        f'keyTimes="0;{delay / (delay + .9):.3f};1" keySplines="0 0 1 1;.2 .8 .2 1" values="{flat};{flat};{full}"/></path>')
        labels.append((v, m, y, h))
    cv.add(f'<g class="move">{"".join(move)}</g><g class="still">{"".join(still)}</g>')

    # every value while there are few towers, then only the tallest three
    for v, m, y, h in sorted(labels, reverse=True)[:10 if len(labels) <= 10 else 3]:
        x, yy = pt(m + .5, y + .5, h)
        # a tower in front may cover half of this one: centre the value on the half still in view
        for _, m2, y2, h2 in labels:
            x2, front = pt(m2 + .5, y2 + .5, h2)
            if m2 + y2 > m + y and abs(abs(x2 - x) - a) < 1 and front - b < yy - b:
                x += a / 2 if x2 < x else -a / 2
        cv.text(x, yy - b - 5, v, 13 if narrow else 15, t["ink"], .3, anchor="middle")
    small = 11.5 if narrow else 13
    for i, year in enumerate(years):
        x, yy = pt(12, i + .5)
        cv.text(x + 8, yy + 9, year, small, t["soft"])
    for m in (0, 3, 6, 9):
        x, yy = pt(m + .5, n)
        cv.text(max(x - 5, 12), yy + 17, names[m][:3], small, t["soft"], anchor="middle")

    cv.rule(0, W, .75, t["rule"], 1.5)
    cv.text(0, 38, "Contributions", 24, t["ink"], .4, -.025)
    big = 92 if narrow else 132
    base = 38 + big * .98
    big = min(big, 180 / width(f"{total:,}", 1, -.06)) if not narrow else big   # stay clear of the towers
    cv.text(-big * .04, base, f"{total:,}", big, t["ink"], big * .008, -.06)
    cv.text(0, base + 30, f"since {names[since[1] - 1]} {since[0]}", 15.5, t["soft"])
    cv.save(f"contributions{'-narrow' if narrow else ''}-{theme}.svg")
    return cv.label


def nice(top):
    step = next(s * 10 ** e for e in range(7) for s in (1, 2, 5) if s * 10 ** e * 4 >= top)
    return step, step * math.ceil(top / step)


def charts(theme, t, months, langs, narrow):
    W, H = (412, 470) if narrow else (828, 270)
    share = "  ".join(f"{k} {v:.0%}," for k, v in langs).rstrip(",")
    cv = Canvas(W, H, f"Languages, with every project counted equally and without HTML and CSS: {share}. Running total of contributions: {sum(months.values())}.")
    cw = 412 if narrow else 390

    # --- languages: one bar split into parts
    cv.rule(0, cw, .75, t["rule"], 1.5)
    cv.text(0, 38, "Languages", 24, t["ink"], .4, -.025)
    cv.text(0, 62, "Every project counts equally, without HTML and CSS", 14.5, t["soft"])
    x, avail, spare = 0.0, cw - 2 * (len(langs) - 1), [t["extra"]]
    for i, (lang, v) in enumerate(langs):
        color = t["other"] if lang == "Other" else t["lang"].get(lang) or (spare.pop() if spare else t["other"])
        w = v * avail
        cv.add(f'<rect x="{x:.1f}" y="84" width="{w:.1f}" height="28" rx="4" fill="{color}"/>')
        y = 146 + i * 26
        cv.add(f'<rect x="0" y="{y - 11}" width="12" height="12" rx="3" fill="{color}"/>')
        cv.text(22, y, lang, 15.5, t["ink"])
        cv.text(150, y, f"{v:.0%}", 15.5, t["soft"], anchor="end")
        x += w + 2

    # --- activity: running total by month
    X, Y = (0, 240) if narrow else (828 - cw, 0)
    if narrow:
        Y = 146 + len(langs) * 26 + 14
        cv.h = H = Y + 232
    cv.rule(X, X + cw, Y + .75, t["rule"], 1.5)
    cv.text(X, Y + 38, "Activity", 24, t["ink"], .4, -.025)
    cv.text(X, Y + 62, "Running total of contributions", 14.5, t["soft"])
    keys, total, series = sorted(months), 0, []
    for k in keys:
        total += months[k]
        series.append(total)
    step, top = nice(max(total, 1))
    gutter = width(f"{top:,}", 13) + 10
    x0, x1, y0, y1 = X + gutter, X + cw - 14, Y + 198, Y + 92
    px = lambda i: x0 + (x1 - x0) * i / max(len(keys) - 1, 1)
    py = lambda v: y0 - (y0 - y1) * v / top
    for v in range(0, top + 1, step):
        cv.rule(f"{x0:.1f}", X + cw, f"{py(v):.1f}", t["grid"])
        cv.text(x0 - 10, py(v) + 4.5, f"{v:,}", 13, t["soft"], anchor="end")
    d = f"M{px(0):.1f} {py(series[0]):.1f}" + "".join(f"H{px(i):.1f}V{py(v):.1f}" for i, v in enumerate(series) if i)
    cv.add(f'<path d="{d}V{y0}H{x0:.1f}Z" fill="{t["line"]}" opacity=".12"/>'
           f'<path d="{d}" fill="none" stroke="{t["line"]}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
           f'<circle cx="{px(len(keys) - 1):.1f}" cy="{py(total):.1f}" r="5" fill="{t["line"]}" stroke="{t["page"]}" stroke-width="2"/>')
    cv.text(x1 + 5, py(total) - 12, f"{total:,}", 15, t["ink"], .3, anchor="end")
    for i, (yr, mo) in enumerate(keys):
        if mo == 1 and px(i) < x1 - 16:
            cv.text(px(i), y0 + 20, yr, 13, t["soft"], anchor="middle")
    cv.save(f"charts{'-narrow' if narrow else ''}-{theme}.svg")
    return cv.label


def picture(name, alt):
    f = "assets/" + name.lower()
    return (f'<picture><source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="{f}-narrow-dark.svg">'
            f'<source media="(max-width: 600px)" srcset="{f}-narrow-light.svg">'
            f'<source media="(prefers-color-scheme: dark)" srcset="{f}-dark.svg">'
            f'<img src="{f}-light.svg" width="828" alt="{escape(alt)}"></picture>')


def main():
    repos = load_repos()
    months, langs, projects = load_months(), load_languages(repos), pick_projects(repos)
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("project-*.svg"):  # projects that are no longer shown
        old.unlink()
    for theme, t in THEMES.items():
        for narrow in (False, True):
            hero(theme, t, narrow)
            for spec in projects:
                project(theme, t, spec, narrow)
            iso_alt = isometric(theme, t, months, narrow)
            charts_alt = charts(theme, t, months, langs, narrow)
    parts = [picture("hero", f"{' '.join(NAME)}. {' '.join(TAGLINE)}"), "<br><br>"]
    parts += [f'<a href="https://github.com/{USER}/{p[0]}">{picture("project-" + p[0], project_alt(p))}</a>' for p in projects]
    parts += ["<br><br>", picture("contributions", iso_alt), "<br><br>", picture("charts", charts_alt)]
    tools = "<br>\n".join(f"**{k}:** {v}" for k, v in TOOLS)
    (ROOT / "README.md").write_text("<p>\n" + "\n".join(parts) + f"\n</p>\n\n### Tools\n\n{tools}\n", encoding="utf-8", newline="\n")
    print("months with activity:", {k: v for k, v in months.items() if v})
    print("projects:", [p[0] for p in projects])
    print("languages:", [(k, f"{v:.1%}") for k, v in langs])


if __name__ == "__main__":
    main()
