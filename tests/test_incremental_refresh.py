"""Offline regression tests for the scheduled profile refresh."""
import copy
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build


class IncrementalRefreshTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.assets = self.root / 'assets'
        self.assets.mkdir()
        self.readme = self.root / 'README.md'
        self.original = (ROOT / 'README.md').read_text(encoding='utf-8')
        self.readme.write_text(self.original, encoding='utf-8')
        self.before = build.load('snapshot.json')
        self.projects = build.load('projects.json')
        self.after = copy.deepcopy(self.before)
        # Sentinels for every referenced asset; only the replaced ones may disappear.
        for name in re.findall(r'\./assets/([^"]+\.svg)', self.original):
            (self.assets / name).write_bytes(b'unchanged')
        self.old_files = {p.name: p.stat().st_mtime_ns for p in self.assets.iterdir()}
        self.old_readme_mtime = self.readme.stat().st_mtime_ns
        for key, value in (('ROOT', self.root), ('OUT', self.assets)):
            patcher = patch.object(build, key, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def run_refresh(self):
        build.refresh_dynamic(self.before, self.after, self.projects)
        return self.readme.read_text(encoding='utf-8')

    def assert_single_tile(self, family):
        updated = self.run_refresh()
        pattern = (r'<a\b[^>]*><img\b[^>]*src="\./assets/(' + re.escape(family)
                   + r'-[a-f0-9]{16}\.svg)"[^>]*></a>')
        old = set(re.findall(pattern, self.original))
        new = set(re.findall(pattern, updated))
        removed, added = old - new, new - old
        self.assertEqual(len(removed), 1)
        self.assertEqual(len(added), 1)
        old_name, new_name = removed.pop(), added.pop()
        self.assertEqual(re.sub(pattern, lambda m: '<changed>' if m[1] == old_name else m[0], self.original),
                         re.sub(pattern, lambda m: '<changed>' if m[1] == new_name else m[0], updated))
        self.assertFalse((self.assets / old_name).exists())
        self.assertTrue((self.assets / new_name).read_bytes().startswith(b'<svg'))
        self.assertEqual(set(p.name for p in self.assets.iterdir()), (set(self.old_files) - {old_name}) | {new_name})
        for name, mtime in self.old_files.items():
            if name != old_name:
                self.assertEqual((self.assets / name).stat().st_mtime_ns, mtime)

    def test_no_change_leaves_files_untouched(self):
        self.assertEqual(self.run_refresh(), self.original)
        self.assertEqual(self.readme.stat().st_mtime_ns, self.old_readme_mtime)
        self.assertEqual({p.name: p.stat().st_mtime_ns for p in self.assets.iterdir()}, self.old_files)

    def test_community_counter_only(self):
        self.after['totalDownloads'] += 1
        self.assert_single_tile('community')

    def test_followers_only(self):
        self.after['followers'] += 1
        self.assert_single_tile('hero-followers')

    def test_project_counter_only(self):
        slug = next(p['slug'] for p in self.projects[2:] if p['slug'] in self.after['projectStats'])
        self.after['projectStats'][slug]['stars'] += 1
        self.assert_single_tile('card-' + slug)

    def test_one_release_row_only(self):
        self.after['releases'][0]['tag'] += '-test'
        self.assert_single_tile('release')

    def test_hidden_metadata_only(self):
        slug = next(iter(self.after['projectStats']))
        self.after['projectStats'][slug]['internalTestMetadata'] = 1
        self.test_no_change_leaves_files_untouched()


if __name__ == '__main__':
    unittest.main()
