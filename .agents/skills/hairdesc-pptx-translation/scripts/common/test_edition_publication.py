"""Regression checks for publication changes, independent of private teaching decks."""
from copy import deepcopy
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from lxml import etree as ET
from pptx import Presentation
from pptx.util import Inches
from edition_audit import check
from edition_cover import LABEL, NOTICE, QR_PART, make
from office_package import AuditError, Package, clone_zip, file_hash, first, q, xp


class EditionTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.src = self.root / "source.pptx"
        deck = Presentation()
        deck.slide_width, deck.slide_height = Inches(13 + 1/3), Inches(7.5)
        cover = deck.slides.add_slide(deck.slide_layouts[0])
        cover.shapes.title.text = "GPU Libraries\n(AMD GPU, Fortran)"
        cover.placeholders[1].text = "Test affiliation"
        body = deck.slides.add_slide(deck.slide_layouts[6])
        for typ, text in [
            (None, "Input dates such as 2025/01/02 and code foo(24) stay intact."),
            ("dt", "2025/01/02"),
            ("ftr", "HAIRDESC GPU Programming Materials: GPU Libraries (AMD GPU, Fortran)"),
        ]:
            box = body.shapes.add_textbox(Inches(1), Inches(1), Inches(5), Inches(.3))
            box.text = text
            if typ:
                par = box._element.xpath("p:nvSpPr/p:nvPr")[0]
                ET.SubElement(par, q("p:ph"), type=typ, idx="13" if typ == "dt" else "14")
        body.notes_slide.notes_text_frame.text = "Remember the original measurement date."
        deck.save(self.src)
        self.day = date(2026, 2, 14).isoformat()
        self.en = self.root / "edition.pptx"

    def publish(self, src=None, output=None, language="en"):
        return make(src or self.src, output or self.en, language, "AMD", "Fortran", self.day)

    def tamper(self, part, edit):
        pkg = Package(self.en)
        edit(pkg.xml[part])
        other = self.root / "changed.pptx"
        clone_zip(self.en, other, {part: ET.tostring(pkg.xml[part], encoding="utf-8")})
        return other

    def test_edition_does_not_change_existing_title_notes_or_technical_dates(self):
        before = file_hash(self.src)
        self.publish()
        report = check(self.src, self.en, "en", self.day)
        self.assertEqual([QR_PART], report["new_parts"])
        a, b = Package(self.src), Package(self.en)
        self.assertEqual(before, a.sha)
        self.assertEqual(a.targets(a.slides[1], "notesSlide"), b.targets(b.slides[1], "notesSlide"))
        for path in a.targets(a.slides[1], "notesSlide"):
            self.assertEqual(a.hashes[path], b.hashes[path])
        self.assertIn("Input dates such as 2025/01/02 and code foo(24) stay intact.",
                      xp(b.xml[b.slides[1]], ".//a:t/text()"))
        self.assertIn("2026/02/14", xp(b.xml[b.slides[1]], ".//a:t/text()"))
        self.assertIn(NOTICE, xp(b.xml[b.slides[0]], ".//a:t/text()"))

    def test_repeat_edition_reuses_qr_and_links(self):
        self.publish()
        newer = self.root/"later.pptx"
        make(self.en, newer, "en", "AMD", "Fortran", "2026-02-15")
        report = check(self.en, newer, "en", "2026-02-15")
        self.assertEqual([], report["new_parts"])
        a, b = Package(self.en), Package(newer)
        self.assertEqual(a.rels[a.slides[0]], b.rels[b.slides[0]])
        self.assertEqual(a.hashes[QR_PART], b.hashes[QR_PART])

    def test_japanese_edition_keeps_the_original_cover_frames(self):
        # Use a Japanese template, with the same natural text and code in its body.
        jp = self.root/"ja.pptx"
        p = Package(self.src)
        cover = p.slides[0]
        for t in xp(p.xml[cover], ".//a:r/a:t"):
            if t.text == "GPU Libraries":
                t.text = "ライブラリ編"
        clone_zip(self.src, jp, {cover: ET.tostring(p.xml[cover], encoding="utf-8")})
        self.publish(jp, self.en, "ja")
        check(jp, self.en, "ja", self.day)
        final = Package(self.en)
        self.assertNotIn(NOTICE, xp(final.xml[cover], ".//a:t/text()"))

    def test_ambiguous_duplicate_publication_role_is_rejected(self):
        self.publish()
        pkg = Package(self.en)
        part = pkg.slides[0]

        def duplicate(root):
            tree = first(root, "p:cSld/p:spTree")
            sp = None
            for candidate in tree:
                if first(candidate, "./*/p:cNvPr/@name") == LABEL+"Date":
                    sp = deepcopy(candidate)
                    break
            self.assertIsNotNone(sp)
            first(sp, "./*/p:cNvPr").set("id", "5000")
            tree.append(sp)
        other = self.tamper(part, duplicate)
        with self.assertRaises(AuditError):
            check(self.src, other, "en", self.day)

    def test_unrelated_body_and_media_are_rejected(self):
        self.publish()
        pkg = Package(self.en)
        other = self.tamper(pkg.slides[1], lambda r: setattr(
            first(r, ".//a:r/a:t"), "text", "Different code foo(42)"))
        with self.assertRaises((AuditError, ValueError)):
            check(self.src, other, "en", self.day)
        other.unlink()
        other = self.tamper(pkg.slides[0], lambda r: first(
            r, ".//p:sp[p:nvSpPr/p:nvPr/p:ph[@type='ctrTitle']]/p:txBody/a:p/a:r/a:t").set("test-only", "99"))
        with self.assertRaises((AuditError, ValueError)):
            check(self.src, other, "en", self.day)
        changed = self.root/"qr-collision.pptx"
        clone_zip(self.en, changed, {QR_PART: b"another image"})
        with self.assertRaises(AuditError):
            self.publish(changed, self.root/"new.pptx")

    def test_publish_requires_new_separate_output_and_matching_identity(self):
        self.publish()
        with self.assertRaises(AuditError):
            self.publish()
        with self.assertRaises(AuditError):
            self.publish(self.src, self.src)
        with self.assertRaises(AuditError):
            make(self.src, self.root/"wrong.pptx", "en", "NVIDIA", "C/C++", self.day)


if __name__ == "__main__":
    unittest.main()
