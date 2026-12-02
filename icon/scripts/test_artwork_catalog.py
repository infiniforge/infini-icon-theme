import contextlib
import csv
import io
from pathlib import Path
import tempfile
import unittest
from artwork_catalog import load_artwork_catalog, preferred_sources, normalized_alias, ARTWORK_DIR, ALIAS_FILENAME


class ArtworkCatalogTest(unittest.TestCase):
    red = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10" fill="red"/></svg>'
    blue = red.replace(b'red', b'blue')

    def catalog(self, root, rows):
        with (root / ALIAS_FILENAME).open('w', newline='') as f:
            csv.writer(f).writerows([['filename', 'description', 'canonical', 'aliases'], *rows])
        with contextlib.redirect_stdout(io.StringIO()):
            return load_artwork_catalog(root)

    def test_first_available_csv_row_wins_in_both_presentations(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'new.svg').write_bytes(self.red)
            (root / 'outline.svg').write_bytes(self.blue)
            rows = self.catalog(root, [['new.svg', 'New', 'music'], ['outline.svg', 'Old', 'music-outline', 'music']])
            for kind in ['place_data', 'category_data']:
                sources = preferred_sources(rows, kind)
                self.assertEqual(self.red, sources['music'][kind])
                self.assertEqual(self.blue, sources['musicoutline'][kind])

    def test_missing_preferred_art_uses_available_later_csv_source(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'outline.svg').write_bytes(self.blue)
            rows = self.catalog(root, [['new.svg', 'Pending', 'home'], ['outline.svg', 'Old', 'home-outline', 'home']])
            self.assertEqual('outline.svg', preferred_sources(rows)['home']['filename'])

    def test_drafts_are_never_promoted_implicitly(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'drafts').mkdir()
            (root / 'drafts/new.svg').write_bytes(self.red)
            rows = self.catalog(root, [['new.svg', 'Proposal', 'new']])
            self.assertIsNone(rows[0]['place_data'])
            self.assertIsNone(rows[0]['category_data'])
            self.assertEqual({}, preferred_sources(rows))

    def test_corporate_sources_retain_the_explicit_alternate_rule(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for directory, data in [('corporate', self.red), ('corporate alternates', self.blue)]:
                (root / directory).mkdir()
                (root / directory / 'company.svg').write_bytes(data)
            row = self.catalog(root, [['company.svg', 'Company', 'company']])[0]
            self.assertEqual(self.red, row['place_data'])
            self.assertEqual(self.blue, row['category_data'])

    def test_every_active_source_is_listed_and_android_categories_are_covered(self):
        with contextlib.redirect_stdout(io.StringIO()):
            rows = load_artwork_catalog()
        names = [r['filename'] for r in rows]
        self.assertEqual(len(names), len(set(names)))
        for directory in [ARTWORK_DIR, ARTWORK_DIR / 'corporate', ARTWORK_DIR / 'corporate alternates']:
            self.assertTrue({p.name for p in directory.glob('*.svg')} <= set(names))
        aliases = {alias for row in rows for alias in row['aliases']}
        for category in ['game', 'games', 'audio', 'video', 'image', 'images', 'photography', 'social', 'news', 'maps', 'productivity', 'accessibility', 'system', 'other']:
            self.assertIn(normalized_alias(category), aliases)


if __name__ == '__main__':
    unittest.main()
