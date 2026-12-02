"""Exercise public theme aliases with deliberately stale cached directory SVGs."""
import contextlib
import csv
import hashlib
import io
import json
from pathlib import Path
import posixpath
import re
import shutil
import stat
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import build_icon_theme as builder


class ThemePackagingTest(unittest.TestCase):
    color = '#c77b66'
    source_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 30"><rect x="1" y="1" width="38" height="28" fill="{}"/></svg>'
    old_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128"><title>stale-line-drawing</title><path fill="none" stroke="#123abc" d="M10 10L100 100"/></svg>'
    roles = {
        'home': ['directory-home', 'folder-home', 'user-home'],
        'music': ['directory-music', 'folder-music'],
        'downloads': ['directory-downloads', 'folder-downloads', 'folder-download'],
        'shared': ['directory-shared', 'folder-shared'],
    }

    def fixture(self, root, missing_cached=False):
        theme, artwork = root / 'theme', root / 'artwork'
        theme.mkdir()
        shutil.copy2(builder.SOURCE / 'metadata.csv', theme / 'metadata.csv')
        shutil.copytree(builder.SOURCE / 'svg', theme / 'svg')
        artwork.mkdir()
        with (artwork / 'icon_directory_aliases_regional.csv').open('w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(['filename', 'description', 'canonical', 'aliases'])
            for role in self.roles:
                writer.writerow([role + '.svg', 'Illustrated source', role])
                (artwork / (role + '.svg')).write_text(self.source_svg.format(self.color))
                cached = theme / 'svg' / ('directory-' + role + '.svg')
                if missing_cached:
                    cached.unlink()
                else:
                    cached.write_text(self.old_svg)
        overrides = root / 'overrides.csv'
        overrides.write_text('match_type,match_value,base_icon,overlay_image,label,description\n')
        return theme, artwork, overrides

    def package(self, root, fixture, compact=False):
        theme, artwork, overrides = fixture
        args = ['--no-layout', '--theme-source', str(theme), '--artwork-dir', str(artwork),
                '--assets-dir', str(root / 'assets'), '--kotlin-dir', str(root / 'kotlin'),
                '--overlays-dir', str(root / 'overlays')]
        if compact:
            args.append('--compact-aliases')
        with patch.object(builder, 'FILE_ICON_OVERRIDES', overrides), contextlib.redirect_stdout(io.StringIO()):
            builder.main(args)
        kotlin = (root / 'kotlin/com/infinifolder/theme/BundledDefaultThemeInfo.kt').read_text()
        revision = re.search(r'CONTENT_REVISION(?:: String)?(?: get\(\))? = "([a-f0-9]+)"', kotlin).group(1)
        return root / 'assets/icon-themes/infinifolder-default.zip', revision

    def read_icon(self, archive, alias):
        name = 'infinifolder-default/scalable/' + alias + '.svg'
        seen = set()
        while stat.S_ISLNK(archive.getinfo(name).external_attr >> 16):
            self.assertNotIn(name, seen)
            seen.add(name)
            name = posixpath.normpath(posixpath.join(posixpath.dirname(name), archive.read(name).decode()))
        return archive.read(name)

    def assert_current_aliases(self, archive, color):
        for aliases in self.roles.values():
            for alias in aliases:
                with self.subTest(alias=alias):
                    data = self.read_icon(archive, alias)
                    self.assertIn(color.encode(), data)
                    self.assertNotIn(b'stale-line-drawing', data)
                    self.assertNotIn(b'#123abc', data)

    def test_stale_directory_files_do_not_reach_any_legacy_or_standard_alias(self):
        for compact in [False, True]:
            with self.subTest(compact=compact), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                fixture = self.fixture(root)
                original_metadata = (fixture[0] / 'metadata.csv').read_bytes()
                path, _ = self.package(root, fixture, compact)
                with zipfile.ZipFile(path) as archive:
                    self.assert_current_aliases(archive, self.color)
                    self.assertEqual(original_metadata, archive.read('infinifolder-default/metadata.csv'))
                # Packaging must not mutate a consuming checkout's source layout.
                self.assertEqual(self.old_svg, (fixture[0] / 'svg/directory-music.svg').read_text())

    def test_content_revision_is_read_at_runtime_instead_of_inlined_in_consumers(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            _, revision = self.package(root, self.fixture(root), compact=True)
            kotlin = (root / 'kotlin/com/infinifolder/theme/BundledDefaultThemeInfo.kt').read_text()
            # An inlined const retained the old extraction root in an incrementally
            # compiled IconThemeManager even though the asset/registry were fresh.
            self.assertNotIn('const val CONTENT_REVISION', kotlin)
            self.assertIn('val CONTENT_REVISION: String get() = "' + revision + '"', kotlin)

    def test_directory_art_can_be_packaged_without_cached_directory_svgs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fixture = self.fixture(root, missing_cached=True)
            path, _ = self.package(root, fixture, compact=True)
            with zipfile.ZipFile(path) as archive:
                self.assert_current_aliases(archive, self.color)

    def test_source_edits_refresh_legacy_icons_provenance_and_bundled_revision(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            fixture = self.fixture(root)
            metadata = (fixture[0] / 'metadata.csv').read_bytes()
            _, first_revision = self.package(root, fixture, compact=True)
            for role in self.roles:
                (fixture[1] / (role + '.svg')).write_text(self.source_svg.format('#759eb2'))
            path, second_revision = self.package(root, fixture, compact=True)
            self.assertNotEqual(first_revision, second_revision)
            with zipfile.ZipFile(path) as archive:
                self.assert_current_aliases(archive, '#759eb2')
                manifest = json.loads(archive.read('infinifolder-default/directory-artwork.json'))
                for role in self.roles:
                    record = manifest['directories']['directory:' + role]
                    self.assertEqual(role + '.svg', record['source'])
                    expected = hashlib.sha256((fixture[1] / (role + '.svg')).read_bytes()).hexdigest()
                    self.assertEqual(expected, record['source_sha256'])
                self.assertEqual(metadata, archive.read('infinifolder-default/metadata.csv'))


if __name__ == '__main__':
    unittest.main()
