"""Generate the README and inline its artwork into standalone SVGs. Python 3.9+."""
import base64
import hashlib
import json
import re
import sys
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets'
ART = ROOT / 'art'
USER = 'https://github.com/jstnjx'
SITE = 'https://unfolded.tools/'
GUTTER = 16  # SVG units at the shared 1280-unit profile width
CSS = """
:root{color-scheme:light dark}
.paper{fill:#f4f3ef}.ink{fill:#111210}.sub{fill:#494b46}
.rule{stroke:#c9cac2}.green{fill:#17734a}.wash{fill:#e2ede5}
@media(prefers-color-scheme:dark){
.paper{fill:#111210}.ink{fill:#f4f3ef}.sub{fill:#c0c2ba}
.rule{stroke:#393d38}.green{fill:#78dfa1}.wash{fill:#1e3528}}
text{font-family:Arial,Helvetica,'Liberation Sans',sans-serif}
"""
METRICS = [
    ('totalDownloads', 'Asset downloads', ''),
    ('uploadedCommunityIcons', 'Community icons', 'community-icons'),
    ('tvChannelLogos', 'TV channel logos', 'tv-channels'),
    ('totalAppIcons', 'App icons', 'app-icons')
]


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8'))


def write(path, data):
    if path.exists() and path.read_bytes() == data:
        return
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_bytes(data)
    temp.replace(path)


def txt(x, y, value, size, weight=400, color='ink', spacing=0, anchor='start'):
    return (f'<text class="{color}" x="{x}" y="{y}" font-size="{size}" '
            f'font-weight="{weight}" letter-spacing="{spacing}" text-anchor="{anchor}">'
            f'{escape(str(value))}</text>\n')


def label(x, y, value):
    return txt(x, y, value.upper(), 16, 700, 'sub', 1.65)


def line(x1, y1, x2, y2):
    return f'<path class="rule" d="M{x1} {y1}L{x2} {y2}"/>\n'


def artwork(path, x, y, w, h):
    src = ART / path
    mime = {'.svg': 'image/svg+xml', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg'}[src.suffix]
    data = base64.b64encode(src.read_bytes()).decode()
    return f'<image x="{x}" y="{y}" width="{w}" height="{h}" href="data:{mime};base64,{data}"/>\n'


def image(name, alt, width=100, url=None):
    img = f'<img src="./assets/{name}.svg" width="{width}%" align="top" alt="{escape(alt)}">'
    return f'<a href="{escape(url)}">{img}</a>' if url else img


def panel(name, w, h, alt, body, width=100, url=None, hashed=False, padding=(0, 0, 0, 0)):
    left, top, right, bottom = padding
    outer_w, outer_h = w + left + right, h + top + bottom
    data = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{outer_w}" height="{outer_h}" '
            f'viewBox="{-left} {-top} {outer_w} {outer_h}" role="img">\n<title>{escape(alt)}</title>\n'
            f'<style>{CSS}</style>\n<rect class="paper" width="{w}" height="{h}"/>\n'
            f'{body}</svg>\n').encode()
    if hashed:
        name += '-' + hashlib.sha256(data).hexdigest()[:16]
    write(OUT / (name + '.svg'), data)
    return image(name, alt, width, url)


def column_padding(right):
    # Each 632-unit card occupies a 640-unit half-row; all padding is inside.
    # The outer edges align with full-width panels, while the central gap is 16 units.
    half = GUTTER // 2
    return (half, 0, 0, GUTTER) if right else (0, 0, half, GUTTER)


def featured(project, app):
    name, slug = project['name'], project['slug']
    domain = project['url'].split('/')[2]
    c1, c2 = ('#9dccae', '#173329') if app else ('#b9b8fa', '#3b337c')
    body = f"""<defs>
<radialGradient id="glow" cx=".35" cy="1" r="1.15">
<stop stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></radialGradient>
<clipPath id="frame"><rect width="632" height="335"/></clipPath>
</defs>
<g clip-path="url(#frame)"><rect width="632" height="335" fill="url(#glow)"/>
"""
    if app:
        # Use a single precomposited JPEG so neither device can render independently.
        body += artwork('uc-remote-feature.jpg', 0, 0, 632, 335)
    else:
        body += '<rect x="37" y="44" width="510" height="310" rx="14" fill="#12172d"/>'
        body += artwork('icon-creator.webp', 44, 53, 496, 284)
        body += artwork('remote-three.webp', 444, 79, 146, 309)
    body += '</g>\n' + artwork(f'logos/{slug}.svg', 30, 365, 53, 53)
    body += txt(98, 405, name, 39, 700, spacing=-1.25)
    body += txt(596, 402, '↗', 32, 400, 'sub', 0, 'end')
    for i, t in enumerate(project['lines']):
        body += txt(32, 459 + i * 31, t, 24, 400, 'sub')
    body += line(32, 522, 600, 522) + label(32, 561, domain)
    body += txt(600, 561, 'iOS  ·  iPadOS  ·  Android coming soon' if app else 'Icon Creator  ·  Community library',
                17, 500, 'sub', 0, 'end')
    return panel(slug, 632, 590, name + ' — ' + ' '.join(project['lines']), body, 50, project['url'],
                 hashed=app, padding=column_padding(not app))


def card_metrics(project, stats):
    """Provide equivalent screen-reader text for the numbers drawn on each card."""
    body = line(27, 154, 605, 154)
    if project['slug'] == 'bundle-builder':
        body += txt(27, 193, 'Up to 5 integrations', 21, 600, 'sub')
        body += txt(606, 193, '1 package', 21, 700, 'green', 0, 'end')
        return body, 'Up to 5 integrations in 1 package'
    info = stats.get(project['slug'], {})
    labels = []
    if 'stars' in info:
        body += ('<path class="sub" transform="translate(39 185)" '
                 'd="M0-12 3.6-4 12-3 5.8 3 7.6 11 0 7-7.6 11-5.8 3-12-3-3.6-4Z"/>')
        value = f"{info['stars']:,}"
        body += txt(60, 193, value, 21, 600, 'sub')
        labels.append(value + (' star' if info['stars'] == 1 else ' stars'))
    if 'assets' in info:
        if info['assets'] or 'containerPulls' in info:
            icon = 'M0-10V4M-6-2 0 4 6-2M-10 4V10H10V4'
            value = f"{info['downloads']:,}"
            labels.append(value + (' download' if info['downloads'] == 1 else ' downloads'))
        else:
            icon = 'M-10-10H1L11 0 0 11-10 1Z M-4-4h.3'
            value = f"{info['releases']:,} " + ('release' if info['releases'] == 1 else 'releases')
            labels.append(value)
        body += (f'<path class="metric-icon" transform="translate(145 185)" d="{icon}" '
                 'fill="none" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>')
        body += txt(167, 193, value, 21, 600, 'sub')
    if 'version' in info:
        tag = info['version']
        body += txt(606, 193, tag, 21 if len(tag) < 11 else 16, 700, 'green', 0, 'end')
        labels.append(tag)
    return body, ', '.join(labels)


def project_tile(name, alt, body, url=None, right=False):
    # Match the featured row's width and keep equal horizontal and vertical gutters.
    return panel(name, 632, 214, alt, body, 50, url, hashed=True,
                 padding=column_padding(right))


def card(project, stats, right=False):
    slug = project['slug']
    body = artwork(f'logos/{slug}.svg', 26, 22, 48, 48)
    body += txt(90, 57, project['name'], 30, 700, spacing=-.8)
    body += txt(606, 54, '↗', 25, 400, 'sub', 0, 'end')
    for i, t in enumerate(project['lines']):
        body += txt(27, 105 + i * 29, t, 23, 400, 'sub')
    metrics, detail = card_metrics(project, stats)
    body += ('<style>.metric-icon{stroke:#494b46}@media(prefers-color-scheme:dark)'
             '{.metric-icon{stroke:#c0c2ba}}</style>') + metrics
    alt = project['name'] + ' — ' + ' '.join(project['lines']) + ' ' + detail
    return project_tile('card-' + slug, alt, body, project['url'], right=right)


def upcoming_card():
    """Fill the empty grid cell without creating a project or a link."""
    title = 'More projects in the works'
    body = """
<rect class="wash" width="632" height="214"/>
<defs>
  <pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse" x="1" y="8">
    <circle class="green" cx="9" cy="9" r="1.25"/>
  </pattern>
  <linearGradient id="fade">
    <stop stop-color="white"/>
    <stop offset=".32" stop-color="white" stop-opacity="0"/>
    <stop offset=".68" stop-color="white" stop-opacity="0"/>
    <stop offset="1" stop-color="white"/>
  </linearGradient>
  <mask id="sides"><rect width="632" height="214" fill="url(#fade)"/></mask>
</defs>
<rect x="14" y="14" width="604" height="186" opacity=".22" fill="url(#dots)" mask="url(#sides)"/>
<g stroke-linejoin="round" stroke-linecap="round">
  <style>.outline{color:#17734a}@media(prefers-color-scheme:dark){.outline{color:#78dfa1}}</style>
  <g class="outline" stroke="currentColor" stroke-width="3" fill="none">
    <path d="M284 87 316 103 348 87" opacity=".45"/>
    <path d="M284 75 316 91 348 75" opacity=".75"/>
    <path d="M284 63 316 47 348 63 316 79Z" stroke-dasharray="5 5"/>
  </g>
</g>
"""
    body += txt(316, 156, title, 30, 700, 'ink', -.8, 'middle')
    return project_tile('upcoming', title, body, right=True)


def project_grid(projects, stats):
    tiles = [card(project, stats, right=bool(i % 2)) for i, project in enumerate(projects)]
    if len(tiles) % 2:
        tiles.append(upcoming_card())
    return '<br>\n'.join(''.join(tiles[i:i + 2]) for i in range(0, len(tiles), 2))


def statistics(data):
    body = label(48, 44, '[ Unfolded.Tools  /  Community activity ]')
    body += line(48, 69, 1232, 69)
    labels = []
    for i, (key, caption, _) in enumerate(METRICS):
        x = 48 + (2 * i + 1) * (1232 - 48) // (2 * len(METRICS))
        value = f'{data[key]:,}'
        body += txt(x, 137, value, 54, 700, spacing=-2, anchor='middle')
        body += txt(x, 178, caption, 23, 500, 'sub', anchor='middle')
        labels.append(f'{value} {caption.lower()}')
    return panel('community', 1280, 217, 'Unfolded.Tools — ' + ', '.join(labels),
                 body, url=SITE, hashed=True, padding=(0, 0, 0, GUTTER))


def release_rows(projects, releases):
    by_slug = {p['slug']: p for p in projects}
    repos = {by_slug[r['slug']]['url'].rstrip('/').casefold() for r in releases}
    if len(releases) != 5 or len(repos) != 5:
        raise ValueError('Expected one release from each of five different repositories')
    return [(by_slug[r['slug']], r) for r in sorted(releases, key=lambda row: row['date'], reverse=True)]


def release_row(project, release, rank):
    # Rank by publication date. Keep the original green for the newest release.
    # Lighter steps are deliberately smaller in dark mode to preserve contrast.
    shades = [
        ('#e2ede5', '#1e3528'),
        ('#e8f1eb', '#243b2e'),
        ('#edf4ef', '#2a4134'),
        ('#f3f8f4', '#30473a'),
        ('#f8fbf9', '#364d40'),
    ]
    light, dark = shades[rank]
    when = date.fromisoformat(release['date']).strftime('%d %b %Y')
    tag = release['tag']
    body = (f'<style>.release-bg{{fill:{light}}}'
            f'@media(prefers-color-scheme:dark){{.release-bg{{fill:{dark}}}}}</style>'
            '<rect class="release-bg" width="1280" height="74"/>')
    body += artwork('logos/' + project['slug'] + '.svg', 48, 15, 44, 44)
    body += txt(113, 47, project['name'], 28, 700, spacing=-.55)
    body += txt(710, 46, tag, 25, 700, 'green')
    body += txt(1174, 46, when, 23, 400, 'sub', 0, 'end')
    body += txt(1232, 46, '↗', 25, 400, 'sub', 0, 'end')
    url = project['url'] + '/releases/tag/' + quote(tag, safe='')
    return panel('release', 1280, 74, f"{project['name']} {tag} — {when}",
                 body, url=url, hashed=True, padding=(0, 0, 0, GUTTER if rank == 4 else 0))


def release_list(projects, releases):
    header = label(48, 44, '[ Latest releases ]')
    parts = [panel('releases-heading', 1280, 68, 'Latest releases', header)]
    parts.extend(release_row(p, r, rank) for rank, (p, r) in enumerate(release_rows(projects, releases)))
    return '<br>\n'.join(parts)


def diagram():
    body = label(48, 46, '[ Tools and integrations ]')
    body += txt(640, 105, 'Remote Two and Remote 3', 44, 700, 'ink', -1.5, 'middle')
    body += line(640, 122, 640, 145) + line(184, 145, 1096, 145)
    items = [('Customize', 'Unfolded.Tools'), ('Control', 'UC Remote'),
             ('Automate', 'Advanced Automations'), ('Expand', 'Community integrations')]
    for i, (action, tool) in enumerate(items):
        x = 184 + 304 * i
        body += line(x, 145, x, 168) + f'<circle class="green" cx="{x}" cy="168" r="5"/>'
        body += txt(x, 213, action, 29, 700, 'ink', -.6, 'middle')
        body += txt(x, 249, tool, 22, 400, 'sub', 0, 'middle')
    return panel('ecosystem', 1280, 283, 'Remote Two and Remote 3 — ' + ', '.join(
        f'{a} with {b}' for a, b in items), body, padding=(0, 0, 0, GUTTER))


def stack():
    groups = [('Languages', ['Swift', 'Kotlin', 'Rust', 'Python', 'TypeScript', 'JavaScript']),
              ('Web development', ['HTML', 'CSS', 'Sass', 'TailwindCSS', 'NodeJS', 'ExpressJS']),
              ('Services and tools', ['PostgreSQL', 'Redis', 'Docker', 'Cloudflare', 'Git', 'Github'])]
    body = label(48, 47, '[ Tech stack ]')
    names = []
    for i, (title, items) in enumerate(groups):
        y = 76 + 128 * i
        body += line(48, y, 1232, y)
        body += txt(48, y+68, title, 28, 700, spacing=-.75)
        for j, tool in enumerate(items):
            x = 405 + 148 * j
            path = ART / 'stack' / (tool + '.svg')
            if not path.exists():
                path = ART / 'stack' / (tool + '-Light.svg')
            body += artwork(path.relative_to(ART), x-28, y+19, 56, 56)
            name = {'NodeJS': 'Node.js', 'TailwindCSS': 'Tailwind', 'ExpressJS': 'Express', 'Github': 'GitHub'}.get(tool, tool)
            names.append(name)
            body += txt(x, y+104, name, 19, 600, 'ink', 0, 'middle')
    return panel('stack', 1280, 470, 'Tech stack — ' + ', '.join(names), body, padding=(0, 0, 0, GUTTER))


def github_button(key, count, destination):
    """Render a separately linked, cache-safe slice of the hero."""
    title = f'{count:,} GitHub {key}'
    template = (ART / f'hero-{key}.svg').read_text(encoding='utf-8')
    value = str(count)
    if count >= 10000:
        for unit, suffix in [(10**9, 'B'), (10**6, 'M'), (1000, 'K')]:
            if count >= unit:
                value = f'{count // unit}{suffix}'
                break
    size = 20 if len(value) <= 2 else 17 if len(value) == 3 else 14
    content = (template.replace('__ALT__', title).replace('__VALUE__', value)
               .replace('__SIZE__', str(size))).encode()
    name = f'hero-{key}-' + hashlib.sha256(content).hexdigest()[:16]
    write(OUT / (name + '.svg'), content)
    return (f'<a href="{escape(USER + destination)}" title="{escape(title)}">'
            + image(name, title, 8 if key == 'followers' else 14) + '</a>')


def footer():
    """Split one wireframe across adjacent links. GitHub handles the anchors."""
    source = (ART / 'footer.svg').read_text(encoding='utf-8')
    parts = []
    sections = [
        ('contact', 'Get in touch', 'https://innovis-websolutions.de/#contact'),
        ('tools', 'Unfolded.Tools', SITE),
        ('innovis', 'innoVis Web Solutions', 'https://innovis-websolutions.de/'),
        ('app', 'UC Remote', 'https://ucremote.app/'),
        ('signature', 'jstnjx.', None),
    ]
    width = 1280 // len(sections)
    for index, (key, title, url) in enumerate(sections):
        start = index * width
        x = start + width // 2
        svg = source.replace('width="1280" height="166" viewBox="0 0 1280 166"',
                             f'width="{width}" height="166" viewBox="{start} 0 {width} 166"', 1)
        svg = svg.replace('<title id="footer-title">jstnjx.</title>',
                          f'<title id="footer-title">{escape(title)}</title>')
        if key == 'innovis':
            # Leave a clear margin around the two rings, as in the header.
            content = (f'<circle class="bg" cx="{x}" cy="83" r="68"/>'
                       f'<circle class="avatar-ring" cx="{x}" cy="83" r="64"/>'
                       f'<circle class="avatar-edge" cx="{x}" cy="83" r="59"/>'
                       + artwork('innovis.png', x - 57, 26, 114, 114))
        else:
            text = escape(title) + ('  ↗' if url else '')
            content = f'<text class="signature" x="{x}" y="144" text-anchor="middle">{text}</text>'
        svg = svg.replace('<!--LINK-->', content)
        name = 'footer-' + key
        write(OUT / (name + '.svg'), svg.encode())
        parts.append(image(name, title, 100 // len(sections), url))
    return ''.join(parts)


def build(data):
    projects = load('projects.json')
    calendar = (OUT / 'contributions-3d.svg').read_bytes()
    name = 'contributions-3d-' + hashlib.sha256(calendar).hexdigest()[:16]
    write(OUT / (name + '.svg'), calendar)
    hero = image('hero', "Hey there, I'm Justin. I build software for smart homes, connected devices and home entertainment.", url=USER)
    links = (image('hero-link-unfolded', 'Unfolded.Tools', 20, SITE)
             + image('hero-link-ucremote', 'UC Remote', 16, 'https://ucremote.app/')
             + image('hero-space', '', 42)
             + github_button('followers', data['followers'], '?tab=followers')
             + github_button('stars', data['stars'], '?tab=repositories&sort=stargazers'))
    panels = [hero + '<br>' + links, featured(projects[0], True) + featured(projects[1], False),
              statistics(data), release_list(projects, data['releases']), diagram()]
    if projects[2:]:
        panels.append(project_grid(projects[2:], data['projectStats']))
    panels += [image(name, 'Public GitHub contributions over the past year, by day', 100, USER),
               stack(), footer()]
    # One paragraph avoids GitHub's fixed bottom margin between sections.
    # Transparent SVG gutters scale with the width, just like the card columns.
    readme = ('<!-- Generated by scripts/build.py -->\n\n<p align="center">'
              + '<br>\n'.join(panels) + '</p>\n')
    write(ROOT / 'README.md', readme.encode())
    # Remove obsolete generated tiles when projects are added or removed.
    generated = r'(?:community|release|hero-followers|hero-stars|upcoming|uc-remote-app|card-[\w-]+)-[a-f0-9]{16}\.svg'
    for old in OUT.glob('*.svg'):
        if re.fullmatch(generated, old.name) and old.name not in readme:
            old.unlink()


def refresh_dynamic(previous, data, projects):
    """Update only changed live tiles, without rebuilding the static profile."""
    readme_path = ROOT / 'README.md'
    original = readme_path.read_text(encoding='utf-8')
    updated = original

    def anchor_pattern(name):
        return (r'<a\b[^>]*><img\b[^>]*src="\./assets/' + re.escape(name)
                + r'-[a-f0-9]{16}\.svg"[^>]*></a>')

    def replace_one(pattern, render):
        nonlocal updated
        matches = list(re.finditer(pattern, updated))
        if len(matches) != 1:
            raise RuntimeError(f'Expected one live README tile, found {len(matches)}: {pattern}')
        match = matches[0]
        updated = updated[:match.start()] + render() + updated[match.end():]

    for key, destination in (('followers', '?tab=followers'),
                             ('stars', '?tab=repositories&sort=stargazers')):
        if previous[key] != data[key]:
            replace_one(anchor_pattern('hero-' + key),
                        lambda: github_button(key, data[key], destination))

    if any(previous[key] != data[key] for key, _, _ in METRICS):
        replace_one(anchor_pattern('community'), lambda: statistics(data))

    if previous['releases'] != data['releases']:
        # Leave the heading untouched. Each row is content-addressed, including its rank.
        row = anchor_pattern('release')
        previous_rows = release_rows(projects, previous['releases'])
        new_rows = release_rows(projects, data['releases'])
        anchors = re.findall(row, updated)
        if len(anchors) != 5:
            raise RuntimeError(f'Expected five release links, found {len(anchors)}')
        replacement = '<br>\n'.join(
            anchors[rank] if new == old else release_row(*new, rank)
            for rank, (old, new) in enumerate(zip(previous_rows, new_rows)))
        replace_one(row + (r'<br>\n' + row) * 4, lambda: replacement)

    for i, project in enumerate(projects[2:]):
        # Compare displayed metrics rather than invisible snapshot metadata.
        if card_metrics(project, previous['projectStats']) != card_metrics(project, data['projectStats']):
            replace_one(anchor_pattern('card-' + project['slug']),
                        lambda: card(project, data['projectStats'], right=bool(i % 2)))

    if updated != original:
        write(readme_path, updated.encode())
        # Only retire superseded references, not unrelated or static assets.
        pattern = r'\./assets/((?:community|release|hero-followers|hero-stars|card-[\w-]+)-[a-f0-9]{16}\.svg)'
        for name in set(re.findall(pattern, original)) - set(re.findall(pattern, updated)):
            (OUT / name).unlink(missing_ok=True)


if __name__ == '__main__':
    data = load('snapshot.json')
    if '--refresh' in sys.argv:
        from refresh import refresh
        projects = load('projects.json')
        refreshed = refresh(data, projects)
        refresh_dynamic(data, refreshed, projects)
        if refreshed != data:
            write(ROOT / 'snapshot.json', (json.dumps(refreshed, indent=2) + '\n').encode())
    else:
        build(data)
    if '--preview' in sys.argv:
        html = """<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Justin · GitHub profile preview</title>
<style>
:root {color-scheme:light dark}
body {font:16px/1.5 system-ui,sans-serif;max-width:880px;margin:24px auto;padding:0 12px}
p {margin:0}
img {max-width:100%}
a {color:#0969da;text-decoration:none}
a:hover {text-decoration:underline}
@media (prefers-color-scheme:dark) {body{background:#0d1117}a{color:#58a6ff}}
</style><main>""" + (ROOT / 'README.md').read_text(encoding='utf-8') + '</main></html>'
        write(ROOT / 'preview.html', html.encode())
