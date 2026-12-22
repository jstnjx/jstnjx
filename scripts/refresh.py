"""Refresh only public data. Never forward a token to the community website."""
import json
import os
from decimal import Decimal
from html.parser import HTMLParser
from http.client import HTTPException
import re
from datetime import datetime
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlsplit


def get(url):
    request = Request(url, headers={'User-Agent': 'jstnjx-profile', 'Accept': 'application/json'})
    parsed = urlsplit(url)
    if parsed.scheme == 'https' and parsed.netloc == 'api.github.com':
        token = os.environ.get('GITHUB_TOKEN')
        if token:
            # Unredirected headers never follow a redirect to another origin.
            request.add_unredirected_header('Authorization', 'Bearer ' + token)
    with urlopen(request, timeout=15) as response:
        return json.load(response)


class PackagePage(HTMLParser):
    """Read the package-wide counter, ignoring per-version counts and scripts."""
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('script', 'style', 'template', 'svg'):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'template', 'svg'):
            self.skip = max(0, self.skip - 1)

    def handle_data(self, text):
        if not self.skip and text.strip():
            self.parts.append(text.strip())


def parse_package(html):
    parser = PackagePage()
    parser.feed(html)
    parser.close()
    text = ' '.join(parser.parts)
    results = re.findall(
        r'\bTotal\s+downloads\s*:?\s+([0-9]{1,3}(?:,[0-9]{3})+|[0-9]+(?:\.[0-9]+)?)'
        r'\s*([KMB]?)(?=\s|$)', text, re.I)
    if len(results) != 1:
        raise ValueError('Missing or ambiguous package total')
    raw, unit = results[0]
    if len(raw) > 18 or ('.' in raw and not unit):
        raise ValueError('Invalid package total')
    factor = {'': 1, 'K': 1000, 'M': 1000000, 'B': 1000000000}[unit.upper()]
    value = Decimal(raw.replace(',', '')) * factor
    if value != int(value):
        raise ValueError('Non-integral pull count')
    return int(value), bool(unit)


def package_pulls(name):
    if not re.fullmatch(r'[a-z0-9][a-z0-9._-]*', name):
        raise ValueError('Invalid package name')
    url = 'https://github.com/users/jstnjx/packages/container/package/' + name
    request = Request(url, headers={'User-Agent': 'jstnjx-profile', 'Accept': 'text/html',
                                    'Accept-Language': 'en-US,en;q=0.9'})
    with urlopen(request, timeout=15) as response:
        if not response.geturl().startswith('https://github.com/'):
            raise ValueError('Unexpected package redirect')
        return parse_package(response.read(4_000_000).decode('utf-8', errors='replace'))


def counts(fetch):
    result = fetch('https://unfolded.tools/api/stats')
    keys = ('totalDownloads', 'uploadedCommunityIcons', 'tvChannelLogos', 'totalAppIcons')
    if not all(type(result[key]) is int and result[key] >= 0 for key in keys):
        raise ValueError('Invalid counter')
    return {key: result[key] for key in keys}


def github_counts(fetch):
    """Count followers and stars received across all public, owned repositories."""
    url = 'https://api.github.com/users/jstnjx'
    user = fetch(url)
    followers = user['followers']
    expected = user['public_repos']
    if any(type(n) is not int or n < 0 for n in (followers, expected)):
        raise ValueError('Invalid GitHub profile counters')
    seen = set()
    stars = 0
    per_repo = {}
    for page in range(1, (expected + 99) // 100 + 1):
        repos = fetch(f'{url}/repos?type=owner&per_page=100&page={page}')
        if not isinstance(repos, list):
            raise ValueError('Invalid GitHub repository page')
        for repo in repos:
            if repo['private'] is not False or repo.get('visibility', 'public') != 'public':
                continue
            count = repo['stargazers_count']
            if type(count) is not int or count < 0 or repo['id'] in seen:
                raise ValueError('Invalid GitHub repository data')
            seen.add(repo['id'])
            stars += count
            per_repo[repo['full_name'].casefold()] = count
    if len(seen) != expected:
        raise ValueError('Incomplete public repository list')
    return {'followers': followers, 'stars': stars}, per_repo


def latest(projects, fetch):
    """Rank distinct repositories by publication time of their latest stable release."""
    releases = {}
    for project in projects:
        match = re.fullmatch(r'https://github.com/(jstnjx/[A-Za-z0-9._-]+)/?', project['url'], re.I)
        if not match:
            continue
        repo = match[1]
        key = repo.casefold()
        if key in releases:
            continue
        try:
            item = fetch(f'https://api.github.com/repos/{repo}/releases/latest')
        except HTTPError as exc:
            if exc.code == 404:
                continue
            raise
        if not isinstance(item, dict):
            raise ValueError('Missing release data')
        if item.get('draft') or item.get('prerelease'):
            continue
        published = datetime.fromisoformat(item['published_at'].replace('Z', '+00:00'))
        releases[key] = (published, project['slug'], item['tag_name'])
    newest = sorted(releases.values(), reverse=True)[:5]
    if len(newest) < 5 or any(not re.fullmatch(r'[A-Za-z0-9_.+-]{1,18}', t) for _, _, t in newest):
        raise ValueError('Keep the last complete release list')
    versions = {slug: tag for _, slug, tag in releases.values()}
    return {'versions': versions, 'releases': [{'slug': slug, 'tag': tag, 'date': when.date().isoformat()}
                         for when, slug, tag in newest]}


def release_totals(repo, fetch):
    """Sum downloads of attached assets on all published releases, including previews."""
    seen, assets = set(), set()
    downloads = 0
    for page in range(1, 101):
        url = f'https://api.github.com/repos/{repo}/releases?per_page=100&page={page}'
        rows = fetch(url)
        if not isinstance(rows, list):
            raise ValueError('Missing release list')
        for row in rows:
            if row['draft']:
                continue
            if row['id'] in seen or not isinstance(row['assets'], list):
                raise ValueError('Incomplete release data')
            seen.add(row['id'])
            for asset in row['assets']:
                n = asset['download_count']
                if asset['id'] in assets or type(n) is not int or n < 0:
                    raise ValueError('Invalid asset counter')
                downloads += n
                assets.add(asset['id'])
        if len(rows) < 100:
            if not seen:
                raise ValueError('Missing published releases')
            return {'downloads': downloads, 'assets': len(assets), 'releases': len(seen)}
    raise ValueError('Release pagination limit reached')


def refresh(previous, projects, fetch=get, pulls=package_pulls):
    data = previous.copy()
    cards = {key: value.copy() for key, value in previous['projectStats'].items()}
    data['projectStats'] = cards
    ok = 0
    errors = (ValueError, KeyError, TypeError, OSError, AttributeError, HTTPException)

    def warn(name, err):
        print(f'::warning::{name} unavailable ({type(err).__name__}). Keeping saved values.')

    try:
        data.update(counts(fetch))
        ok += 1
    except errors as err:
        warn('Statistics', err)
    stars = {}
    try:
        totals, stars = github_counts(fetch)
        data.update(totals)
        ok += 1
    except errors as err:
        warn('GitHub counters', err)
    versions = {}
    try:
        summary = latest(projects, fetch)
        versions = summary['versions']
        data['releases'] = summary['releases']
        ok += 1
    except errors as err:
        warn('Latest releases', err)
    for project in projects:
        match = re.fullmatch(r'https://github.com/(jstnjx/[A-Za-z0-9._-]+)/?', project['url'], re.I)
        if not match:
            continue
        slug, repo = project['slug'], match[1]
        card = cards.setdefault(slug, {})
        if repo.casefold() in stars:
            card['stars'] = stars[repo.casefold()]
        if slug in versions:
            card['version'] = versions[slug]
        try:
            totals = release_totals(repo, fetch)
            if project.get('container'):
                totals['releaseDownloads'] = totals.pop('downloads')
            card.update(totals)
            ok += 1
        except errors as err:
            warn(slug + ' download counts', err)
        if project.get('container'):
            # Both inputs are cumulative snapshots. Never add to last run's combined total.
            try:
                value, rounded = pulls(project['container'])
                if type(value) is not int or value < 0 or type(rounded) is not bool:
                    raise ValueError('Invalid package data')
                card.update(containerPulls=value, approximate=rounded)
                ok += 1
            except errors as err:
                warn(slug + ' package total', err)
            if 'releaseDownloads' in card and 'containerPulls' in card:
                card['downloads'] = card['releaseDownloads'] + card['containerPulls']
            else:
                raise ValueError('Missing initial download data for ' + slug)
        else:
            for field in ('containerPulls', 'releaseDownloads', 'approximate'):
                card.pop(field, None)
    if not ok:
        raise SystemExit('All sources failed. The saved snapshot is unchanged.')
    return data
