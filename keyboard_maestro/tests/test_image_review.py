import importlib.util
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('image_review',ROOT/'image_review.py')
review=importlib.util.module_from_spec(spec);spec.loader.exec_module(review)

class ImageReviewTests(unittest.TestCase):
    def test_svg_viewbox(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'sample.svg';p.write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 131.03 147.98"/>')
            self.assertEqual(review.svg_dimensions(p),(131.03,147.98))

    def test_svg_physical_units(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'sample.svg';p.write_text('<svg width="1in" height="72pt"/>')
            self.assertEqual(review.svg_dimensions(p),(96,96))

    def test_svg_aspect_ratio(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'sample.svg';p.write_text('<svg width="200" viewBox="0 0 100 50"/>')
            self.assertEqual(review.svg_dimensions(p),(200,100))

    def test_png_dimensions_without_pillow(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'sample.png';p.write_bytes(b'\x89PNG\r\n\x1a\n'+b'\x00\x00\x00\rIHDR'+struct.pack('>II',80,120)+b'\x08\x06\x00\x00\x00')
            with patch.dict('sys.modules',{'PIL':None}):self.assertEqual(review.dimensions(p),(80,120))

    def test_manifest_dedup_filter_and_order_independent_fingerprint(self):
        with tempfile.TemporaryDirectory() as folder:
            a=Path(folder)/'MC_001.svg';a.write_text('<svg viewBox="0 0 10 20"/>')
            b=Path(folder)/'UUID.svg';b.write_text('<svg viewBox="0 0 30 40"/>')
            ignored=Path(folder)/'data.json';ignored.write_text('{}')
            first=review.build_manifest([a,a,b,ignored]);second=review.build_manifest([b,a])
            self.assertEqual(len(first['items']),2);self.assertEqual(len(first['skipped']),1)
            self.assertEqual(first['fingerprint'],second['fingerprint'])
            self.assertEqual(first['items'][0]['width'],10)

    def test_source_files_are_never_changed(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/'transparent.svg';content=b'<svg viewBox="0 0 2 3"><rect width="1" height="2"/></svg>';p.write_bytes(content)
            review.build_manifest([p]);self.assertEqual(p.read_bytes(),content)

    def test_empty_selection_has_clear_error(self):
        with self.assertRaisesRegex(RuntimeError,'선택한 이미지가 없습니다'):review.build_manifest([])

if __name__=='__main__':unittest.main()
