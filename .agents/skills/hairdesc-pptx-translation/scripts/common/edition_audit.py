"""Verify the small publication step separately from a full-deck translation."""

from copy import deepcopy
from pathlib import Path
from datetime import date
import argparse
import re

from office_package import Package, canonical, digest, first, new_json, q, require, xp
from edition_cover import GUIDE, LABEL, NOTICE, QR_PART, SERIES, URL, qr_png


def value(node):
    return "".join(xp(node, ".//a:t/text()"))


def direct_shape_name(node):
    return first(node, "./*/p:cNvPr/@name") or ""


def normalize_text(before, after, *, translated=False):
    src = xp(before, ".//a:r/a:t|.//a:fld/a:t")
    dst = xp(after, ".//a:r/a:t|.//a:fld/a:t")
    require(len(src) == len(dst), "Edition change added or removed text runs")
    for old, new in zip(src, dst):
        new.text = old.text
        if not translated:
            continue
        a = old.getparent().find(q("a:rPr"))
        b = new.getparent().find(q("a:rPr"))
        if b is None:
            continue
        if b.get("lang") != (a.get("lang") if a is not None else None):
            require(b.get("lang") == "en-US", "Unexpected language in an edition label")
            if a is not None and "lang" in a.attrib:
                b.set("lang", a.get("lang"))
            else:
                b.attrib.pop("lang", None)
        for tag in ("a:latin", "a:ea"):
            orig = a.find(q(tag)) if a is not None else None
            final = b.find(q(tag))
            if final is None:
                continue
            if orig is not None and orig.get("typeface") == final.get("typeface"):
                continue
            require(final.get("typeface") == "Segoe UI", "Unexpected edition typeface")
            if orig is None or "typeface" not in orig.attrib:
                final.attrib.pop("typeface")
                if orig is None and not final.attrib and len(final) == 0:
                    b.remove(final)
            else:
                final.set("typeface", orig.get("typeface"))
        if a is None and not b.attrib and len(b) == 0:
            new.getparent().remove(b)


def date_text(day, lang):
    if lang == "ja":
        return f"{day.year}年{day.month}月{day.day}日 改訂"
    months = "January February March April May June July August September October November December".split()
    return f"Revised {day.day:02d} {months[day.month - 1]} {day.year}"


def check_cover(pkg, lang, day):
    root = pkg.xml[pkg.slides[0]]
    tree = first(root, "p:cSld/p:spTree")
    named = [(direct_shape_name(s)[len(LABEL):], s)
             for s in tree if direct_shape_name(s).startswith(LABEL)]
    roles = dict(named)
    require(len(named) == len(roles), "Duplicate publication shape")
    expected = {"Series": SERIES[lang], "Date": date_text(
        day, lang), "Code guide": GUIDE[lang], "Code URL": URL}
    if lang == "en":
        expected["Translation"] = NOTICE
    require(set(roles) == set(expected) | {"Code QR"}, "Missing or extra publication shape")
    for role, text in expected.items():
        require(value(roles[role]) == text, "Incorrect " + role)
    clicks = []
    for role in ("Code URL", "Code QR"):
        rid = first(roles[role], "./*/p:cNvPr/a:hlinkClick/@r:id")
        item = pkg.rels[pkg.slides[0]].get(rid, {})
        require(item == {"target": URL, "external": True, "type": "hyperlink"}, "Incorrect cover link")
        clicks.append(rid)
    pic_id = first(roles["Code QR"], "p:blipFill/a:blip/@r:embed")
    item = pkg.rels[pkg.slides[0]].get(pic_id, {})
    require(item == {"target": QR_PART, "type": "image", "external": False}, "Wrong QR relationship")
    require(QR_PART in pkg.data and pkg.data[QR_PART].startswith(
        b"\x89PNG\r\n\x1a\n"), "Missing QR PNG")
    require(pkg.data[QR_PART] == qr_png(), "Unexpected publication QR payload")
    return set(clicks + [pic_id])


def check(source, published, lang, day):
    if isinstance(day, str):
        day = date.fromisoformat(day)
    a, b = Package(source), Package(published)
    require(not b.errors, str(b.errors))
    require(a.slides == b.slides and a.hidden == b.hidden, "Slide order or visibility changed")
    extra = b.data.keys() - a.data.keys()
    require(not a.data.keys() - b.data.keys() and extra <= {QR_PART}, "Unexpected package part change")
    if QR_PART in a.data:
        require(a.data[QR_PART] == b.data[QR_PART], "Existing QR changed")
    cover = a.slides[0]
    links = check_cover(b, lang, day)
    changed = sorted(p for p in a.data if a.hashes[p] != b.hashes[p])
    cover_rel = cover.rsplit("/", 1)[0] + "/_rels/" + cover.rsplit("/", 1)[1] + ".rels"
    labels = {"資料作成者一覧", "資料提供者一覧", "Material Authors", "Material Contributors"}
    allowed_footer = re.compile(r'^HAIRDESC GPU(?:プログラミング教材| Programming Materials?)')

    def expected_footer(previous):
        identity = re.search(r"(NVIDIA|AMD) GPU.*?(C/C\+\+|Fortran)", previous)
        require(identity is not None, "Could not identify the footer vendor and language")
        vendor, code = identity.groups()
        if lang == "ja":
            return f"{SERIES[lang]}「ライブラリ編（{vendor} GPU，{code}）」"
        if previous.startswith("HAIRDESC GPU Programming Material"):
            return previous.replace("GPU Programming Materials", "GPU Programming Material", 1)
        return f"{SERIES[lang]}: GPU Libraries ({vendor} GPU, {code})"
    for part in [*a.slides, *[p for p in a.xml if re.fullmatch(r"ppt/(slideLayouts|slideMasters)/[^/]+\.xml", p)]]:
        for original in xp(a.xml[part], ".//p:sp[p:nvSpPr/p:nvPr/p:ph[@type='dt' or @type='ftr']]"):
            old_text = value(original)
            typ = first(original, "p:nvSpPr/p:nvPr/p:ph/@type")
            if typ == "ftr" and allowed_footer.match(old_text):
                target = expected_footer(old_text)
            elif typ == "dt" and re.fullmatch(r"\s*\d{4}[-/]\d{1,2}[-/]\d{1,2}\s*", old_text):
                target = day.strftime("%Y/%m/%d")
            else:
                continue
            sid = first(original, "p:nvSpPr/p:cNvPr/@id")
            matching = xp(b.xml[part], f".//p:sp[p:nvSpPr/p:cNvPr[@id='{sid}']]")
            require(len(matching) == 1 and value(
                matching[0]) == target, "Missing or incorrect edition placeholder in "+part)
    for part in changed:
        require(part in a.xml, "Original binary part changed: " + part)
        left = deepcopy(a.xml[part])
        right = deepcopy(b.xml[part])
        if part == cover_rel:
            old_ids = {v.get("Id") for v in left}
            for rel in list(right):
                if rel.get("Id") not in old_ids:
                    require(rel.get("Id") in links, "Unexpected cover relationship")
                    right.remove(rel)
        elif part == "[Content_Types].xml":
            if not xp(left, "ct:Default[@Extension='png']"):
                added = xp(right, "ct:Default[@Extension='png'][@ContentType='image/png']")
                require(len(added) == 1, "Unexpected PNG content type")
                right.remove(added[0])
        else:
            require(part in a.slides or re.fullmatch(r"ppt/(slideLayouts|slideMasters)/[^/]+\.xml", part),
                    "Unexpected change outside slide/display placeholders: " + part)
            if part == cover:
                for root in (left, right):
                    tree = first(root, "p:cSld/p:spTree")
                    for node in list(tree):
                        if direct_shape_name(node).startswith(LABEL):
                            tree.remove(node)
            src, dst = xp(left, ".//p:sp"), xp(right, ".//p:sp")
            require(len(src) == len(dst), "Shape count changed outside of publication labels")
            credit = any(value(s) in labels for s in src if first(
                s, "./*/p:nvPr/p:ph[@type='title' or @type='ctrTitle']") is not None)
            for old, new in zip(src, dst):
                typ = first(old, "./*/p:nvPr/p:ph/@type")
                previous, current = value(old), value(new)
                if previous == current:
                    continue
                if typ == "dt" and re.fullmatch(r"\s*\d{4}[-/]\d{1,2}[-/]\d{1,2}\s*", previous):
                    require(current == day.strftime("%Y/%m/%d"), "Unexpected date")
                    normalize_text(old, new)
                elif typ == "ftr" and allowed_footer.match(previous):
                    require(current.startswith(SERIES[lang]) and not current.startswith(SERIES[lang] + "s"),
                            "Wrong series in footer")
                    tokens = re.search(r"(NVIDIA|AMD) GPU.*?(C/C\+\+|Fortran)", previous)
                    require(tokens and all(x in current for x in tokens.groups()),
                            "Footer identity changed")
                    normalize_text(old, new, translated=lang == "en" and "教材" in previous)
                elif part == cover and lang == "en" and typ in ("ctrTitle", "subTitle"):
                    if typ == "ctrTitle":
                        expected = previous.replace("ライブラリ編", "GPU Libraries").replace(
                            "（", "(").replace("）", ")")
                    else:
                        require(previous == "次世代HPC・AI研究開発支援センター（HAIRDESC）", "Unknown cover affiliation")
                        expected = "Advanced HPC-AI R&D Support Center (HAIRDESC)"
                    require(current == expected, "Unexpected change to existing cover text")
                    normalize_text(old, new, translated=True)
                elif credit:
                    op, np = xp(old, "p:txBody/a:p"), xp(new, "p:txBody/a:p")
                    require(len(op) == len(np), "Credit paragraphs changed")
                    for p, r in zip(op, np):
                        if value(p) != value(r):
                            require(re.fullmatch(r"\d{4}/\d{1,2}/\d{1,2}(?:版| edition)", value(p))
                                    and value(r) == day.strftime("%Y/%m/%d") + ("版" if lang == "ja" else " edition"),
                                    "Non-edition text on a credits page changed")
                            normalize_text(p, r)
                else:
                    raise ValueError("Unlisted publication change at " +
                                     part + " / " + direct_shape_name(old))
        require(canonical(left) == canonical(right), "Unlisted publication XML change in " + part)
    return dict(source_sha256=a.sha, published_sha256=b.sha, changed_parts=changed,
                new_parts=sorted(extra), slides=len(a.slides), qr_sha256=digest(b.data[QR_PART]))


if __name__ == "__main__":
    cmd = argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("source", type=Path)
    cmd.add_argument("published", type=Path)
    cmd.add_argument("--language", choices=("ja", "en"), required=True)
    cmd.add_argument("--date", required=True)
    cmd.add_argument("--report", type=Path, required=True)
    args = cmd.parse_args()
    new_json(args.report, check(args.source, args.published, args.language, args.date))
