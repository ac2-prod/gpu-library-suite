"""Revise HAIRDESC library covers and the corresponding edition placeholders.

Use on a local working copy. The input and any existing output are preserved.
"""
import argparse
from copy import copy
from datetime import date
from io import BytesIO
import re
from zipfile import ZIP_DEFLATED, ZipFile

from lxml import etree as ET
from office_package import Package, NS, digest, file_hash, first, local_path, new_json, q, require, xp

SERIES = {"ja": "HAIRDESC GPUプログラミング教材", "en": "HAIRDESC GPU Programming Material"}
NOTICE = "These slides were translated into English by Codex from the Japanese original."
GUIDE = {"ja": "サンプルコードは以下のURLから入手できます．", "en": "Sample code is available at the following URL."}
URL = "https://hairdesc.jp/gpumaterial/gpumaterial-code/"
QR_PART = "ppt/media/hairdesc-sample-code-qr.png"
LABEL = "HAIRDESC edition / "
ROLES = ("Series", "Date", "Translation", "Code guide", "Code URL", "Code QR")
REL = NS["r"] + "/"
EMU = 12700


def element(parent, tag, **attrs):
    return ET.SubElement(parent, q(tag), {k: str(v) for k, v in attrs.items()})


def qr_png():
    from reportlab.graphics.barcode.qrencoder import QRCode, QRErrorCorrectLevel
    from PIL import Image, ImageDraw
    qr = QRCode(None, QRErrorCorrectLevel.M)
    qr.addData(URL)
    qr.make()
    scale, quiet = 12, 4
    side = (qr.getModuleCount() + 2 * quiet) * scale
    image = Image.new("RGB", (side, side), "white")
    draw = ImageDraw.Draw(image)
    for y in range(qr.getModuleCount()):
        for x in range(qr.getModuleCount()):
            if qr.isDark(y, x):
                a, b = (x+quiet)*scale, (y+quiet)*scale
                draw.rectangle((a, b, a+scale-1, b+scale-1), fill="black")
    buf = BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def set_box(sp, rect):
    props = first(sp, "./p:spPr")
    tf = props.find(q("a:xfrm"))
    if tf is None:
        tf = ET.Element(q("a:xfrm"))
        props.insert(0, tf)
    offset = tf.find(q("a:off"))
    if offset is None:
        offset = element(tf, "a:off")
    extent = tf.find(q("a:ext"))
    if extent is None:
        extent = element(tf, "a:ext")
    x, y, w, h = rect
    offset.set("x", str(round(x*EMU)))
    offset.set("y", str(round(y*EMU)))
    extent.set("cx", str(round(w*EMU)))
    extent.set("cy", str(round(h*EMU)))


def text_shape(tree, ident, role):
    s = element(tree, "p:sp")
    nv = element(s, "p:nvSpPr")
    element(nv, "p:cNvPr", id=ident, name=LABEL+role)
    element(nv, "p:cNvSpPr", txBox="1")
    element(nv, "p:nvPr")
    prop = element(s, "p:spPr")
    geom = element(prop, "a:prstGeom", prst="rect")
    element(geom, "a:avLst")
    element(prop, "a:noFill")
    element(s, "p:txBody")
    return s


def write_lines(sp, lines, lang, *, pt, color="212121", align="ctr", link=None, bold=False):
    body = first(sp, "./p:txBody")
    for node in list(body):
        body.remove(node)
    bp = element(body, "a:bodyPr", wrap="none", lIns="0", rIns="0", tIns="0", bIns="0", anchor="ctr")
    element(bp, "a:noAutofit")
    element(body, "a:lstStyle")
    face = "Segoe UI" if lang == "en" else "BIZ UDPGothic"
    for text in lines:
        para = element(body, "a:p")
        element(para, "a:pPr", algn=align)
        run = element(para, "a:r")
        rp = element(run, "a:rPr", lang="en-US" if lang ==
                     "en" else "ja-JP", sz=round(pt*100), b=int(bold))
        if link:
            rp.set("u", "sng")
        element(element(rp, "a:solidFill"), "a:srgbClr", val=color)
        element(rp, "a:latin", typeface=face)
        element(rp, "a:ea", typeface=face)
        if link:
            meta = first(sp, "./p:nvSpPr/p:cNvPr")
            h = meta.find(q("a:hlinkClick"))
            if h is None:
                h = element(meta, "a:hlinkClick")
            h.set(q("r:id"), link)
        element(run, "a:t").text = text


def rel_id(root, target, typ, *, external=False):
    matches = [e for e in root if e.get("Target") == target and e.get("Type") == REL+typ
               and (e.get("TargetMode") == "External") == external]
    require(len(matches) <= 1, "Duplicate edition relationship")
    if matches:
        return matches[0].get("Id")
    used = {e.get("Id") for e in root}
    i = 1
    while "rId"+str(i) in used:
        i += 1
    rid = "rId"+str(i)
    e = element(root, "rel:Relationship", Id=rid, Type=REL+typ, Target=target)
    if external:
        e.set("TargetMode", "External")
    return rid


def image_shape(tree, ident, image, link, rect):
    pic = element(tree, "p:pic")
    nv = element(pic, "p:nvPicPr")
    meta = element(nv, "p:cNvPr", id=ident, name=LABEL+"Code QR", descr=URL)
    element(meta, "a:hlinkClick").set(q("r:id"), link)
    element(element(nv, "p:cNvPicPr"), "a:picLocks", noChangeAspect="1")
    element(nv, "p:nvPr")
    fill = element(pic, "p:blipFill")
    element(fill, "a:blip").set(q("r:embed"), image)
    element(element(fill, "a:stretch"), "a:fillRect")
    prop = element(pic, "p:spPr")
    set_box(pic, rect)
    element(element(prop, "a:prstGeom", prst="rect"), "a:avLst")
    return pic


def set_english_face(node):
    run = node.getparent()
    rp = run.find(q("a:rPr"))
    if rp is None:
        rp = ET.Element(q("a:rPr"))
        run.insert(0, rp)
    rp.set("lang", "en-US")
    for name in ("a:latin", "a:ea"):
        face = rp.find(q(name))
        if face is None:
            face = ET.Element(q(name))
            after = next((el for el in rp if el.tag in
                          ([q("a:ea")] if name == "a:latin" else []) +
                          [q("a:cs"), q("a:sym"), q("a:hlinkClick"), q("a:hlinkMouseOver"), q("a:extLst")]), None)
            if after is None:
                rp.append(face)
            else:
                rp.insert(rp.index(after), face)
        face.set("typeface", "Segoe UI")


def set_cached_text(nodes, value):
    if "".join(n.text or "" for n in nodes) == value:
        return False
    for node in nodes:
        value_here = node.text or ""
        if "Programming Materials" in value_here and value == "".join(n.text or "" for n in nodes).replace("Programming Materials", "Programming Material", 1):
            node.text = value_here.replace("Programming Materials", "Programming Material", 1)
            return True
    nodes[0].text = value
    for n in nodes[1:]:
        n.text = ""
    return True


def make(source, output, lang, vendor, code, day):
    source, output = local_path(source), local_path(output)
    require(source != output and not output.exists(), "Use a fresh output")
    day = date.fromisoformat(day)
    require(lang in SERIES and vendor in ("AMD", "NVIDIA")
            and code in ("C/C++", "Fortran"), "Unknown edition identity")
    pkg = Package(source)
    require(not pkg.errors, "Invalid edition source: "+str(pkg.errors))
    require(bool(pkg.slides), "Empty presentation")
    cover = pkg.slides[0]
    tree = first(pkg.xml[cover], "./p:cSld/p:spTree")
    require(tree is not None, "Missing cover shape tree")
    title = first(tree, 'p:sp[p:nvSpPr/p:nvPr/p:ph[@type="ctrTitle"]]')
    author = first(tree, 'p:sp[p:nvSpPr/p:nvPr/p:ph[@type="subTitle"]]')
    require(title is not None and author is not None,
            "Inspect and identify the cover title and affiliation")

    def content(s): return "".join(xp(s, ".//a:t/text()"))
    title_before = content(title)
    require((vendor+" GPU" in title_before) and code in title_before
            and any(x in title_before for x in ("ライブラリ編", "GPU Libraries")), "Cover identity mismatch")
    author_before = content(author)
    require(bool(author_before.strip()), "Missing cover author or affiliation")
    xsize = first(pkg.xml[pkg.main], "p:sldSz")
    width, height = [int(xsize.get(k))/EMU for k in ("cx", "cy")]
    require(abs(width/height-16/9) < 0.002, "Inspect the cover and choose a layout for this aspect ratio")

    def rect(x, y, w, h):
        return (x*width/960, y*height/540, w*width/960, h*height/540)
    cover_rels = cover.rsplit("/", 1)[0]+"/_rels/"+cover.rsplit("/", 1)[1]+".rels"
    links = pkg.xml[cover_rels]
    url_id = rel_id(links, URL, "hyperlink", external=True)
    image_id = rel_id(links, "../media/"+QR_PART.rsplit("/", 1)[1], "image")
    png = qr_png()
    if QR_PART in pkg.data:
        require(pkg.data[QR_PART] == png, "Reserved QR part already has different content")
    types = pkg.xml["[Content_Types].xml"]
    png_types = [e.get("ContentType") for e in types if e.get("Extension", "").lower() == "png"]
    require(png_types in ([], ["image/png"]), "Unexpected PNG content type")
    touched = {cover, cover_rels}
    if not png_types:
        element(types, "ct:Default", Extension="png", ContentType="image/png")
        touched.add("[Content_Types].xml")
    dates = []
    footers = []
    for part in [*pkg.slides, *[n for n in pkg.xml if re.fullmatch(r"ppt/(slideMasters|slideLayouts)/[^/]+\.xml", n)]]:
        for sp in xp(pkg.xml[part], ".//p:sp[p:nvSpPr/p:nvPr/p:ph]"):
            typ = first(sp, "p:nvSpPr/p:nvPr/p:ph").get("type")
            if typ not in ("dt", "ftr"):
                continue
            nodes = xp(sp, "p:txBody/a:p/a:r/a:t|p:txBody/a:p/a:fld/a:t")
            if not nodes:
                continue
            old = "".join(n.text or "" for n in nodes)
            if typ == "dt" and re.fullmatch(r"\s*\d{4}[-/]\d{1,2}[-/]\d{1,2}\s*", old):
                value = day.strftime("%Y/%m/%d")
                dates.append(part)
            elif typ == "ftr" and re.match(r"^HAIRDESC\s*GPU(?:プログラミング教材| Programming Materials?\b)", old):
                require(vendor+" GPU" in old and code in old, "Footer identity differs from cover")
                if lang == "ja":
                    value = SERIES[lang]+"「ライブラリ編（"+vendor+" GPU，"+code+"）」"
                elif old.startswith("HAIRDESC GPU Programming Material"):
                    value = old.replace("GPU Programming Materials", "GPU Programming Material", 1)
                else:
                    value = SERIES[lang]+": GPU Libraries ("+vendor+" GPU, "+code+")"
                footers.append(part)
            else:
                continue
            if set_cached_text(nodes, value):
                touched.add(part)
                if lang == "en" and typ == "ftr" and "プログラミング教材" in old:
                    for r in xp(sp, "p:txBody/a:p/a:r[a:t]"):
                        rp = r.find(q("a:rPr"))
                        if rp is None:
                            rp = ET.Element(q("a:rPr"))
                            r.insert(0, rp)
                        rp.set("lang", "en-US")
                        for k in ["a:latin", "a:ea"]:
                            f = rp.find(q(k))
                            if f is not None:
                                f.set("typeface", "Segoe UI")
    # A publisher date on an authors/contributors page is an edition label.
    # Historical and technical dates in prose, code, notes and citations stay intact.
    credits = {"資料提供者一覧", "資料作成者一覧", "Material Contributors", "Material Authors"}
    for part in pkg.slides:
        titles = xp(
            pkg.xml[part], ".//p:sp[p:nvSpPr/p:nvPr/p:ph[@type='title'] or p:nvSpPr/p:nvPr/p:ph[@type='ctrTitle']]")
        if not any(content(s) in credits for s in titles):
            continue
        for paragraph in xp(pkg.xml[part], ".//p:sp/p:txBody/a:p"):
            nodes = xp(paragraph, "a:r/a:t")
            if nodes and re.fullmatch(r"\d{4}/\d{1,2}/\d{1,2}(?:版| edition)", "".join(n.text or "" for n in nodes)):
                value = day.strftime("%Y/%m/%d")+("版" if lang == "ja" else " edition")
                if set_cached_text(nodes, value):
                    touched.add(part)
                dates.append(part+"#credits")
    # Reuse only the uniquely named elements produced by this editor.
    existing = {}
    for s in list(tree):
        meta = first(s, "./*/p:cNvPr")
        if meta is not None and meta.get("name", "").startswith(LABEL):
            role = meta.get("name")[len(LABEL):]
            require(role in ROLES and role not in existing, "Unrecognized or repeated edition element")
            existing[role] = s
    ids = [int(x) for x in xp(pkg.xml[cover], ".//p:cNvPr/@id")]
    next_id = max(ids)+1

    def shape(role):
        nonlocal next_id
        if role in existing:
            return existing[role]
        s = text_shape(tree, next_id, role)
        next_id += 1
        return s

    def wordbox(role, text, box, **kw):
        s = shape(role)
        set_box(s, rect(*box))
        write_lines(s, [text], lang, **kw)
    # Existing cover titles and affiliations retain their original frames,
    # theme, line breaks, run sizes, formatting and inheritance.
    if lang == "en" and "ライブラリ編" in title_before:
        for n in xp(title, "./p:txBody/a:p/a:r/a:t"):
            n.text = (n.text or "").replace(
                "ライブラリ編", "GPU Libraries").replace("（", "(").replace("）", ")")
            set_english_face(n)
    if lang == "en" and "次世代" in author_before:
        require(author_before == "次世代HPC・AI研究開発支援センター（HAIRDESC）",
                "Translate the actual author or affiliation explicitly")
        nodes = xp(author, "./p:txBody/a:p/a:r/a:t")
        pieces = ["Advanced ", "HPC", "-", "AI", " R&D Support Center (", "HAIRDESC", ")"]
        require(len(nodes) == len(pieces), "Inspect the cover affiliation runs")
        for n, t in zip(nodes, pieces):
            n.text = t
            set_english_face(n)
    wordbox("Series", SERIES[lang], (65, 122, 830, 30), pt=19, color="334F68")
    months = "January February March April May June July August September October November December".split()
    label = (f"{day.year}年{day.month}月{day.day}日 改訂" if lang ==
             "ja" else f"Revised {day.day:02d} {months[day.month-1]} {day.year}")
    wordbox("Date", label, (120, 400, 720, 22), pt=15, color="374654")
    if lang == "en":
        wordbox("Translation", NOTICE, (64, 425, 832, 20), pt=14, color="374654")
    else:
        require("Translation" not in existing, "Japanese cover includes an English-only translation notice")
    wordbox("Code guide", GUIDE[lang], (139, 462, 580, 23), pt=16, align="l")
    wordbox("Code URL", URL, (139, 489, 580, 24), pt=17, color="145F83", align="l", link=url_id)
    if "Code QR" not in existing:
        image_shape(tree, next_id, image_id, url_id, rect(765, 447, 78, 78))
    else:
        prev = existing["Code QR"]
        require(first(prev, "p:blipFill/a:blip").get(q("r:embed"))
                == image_id, "Unexpected existing QR")
    extension = tree.find(q("p:extLst"))
    if extension is not None:
        tree.remove(extension)
        tree.append(extension)
    with ZipFile(source) as zin, ZipFile(output, "x") as zout:
        zout.comment = zin.comment
        for info in zin.infolist():
            p = info.filename
            zout.writestr(copy(info), ET.tostring(
                pkg.xml[p], encoding="UTF-8", xml_declaration=True, standalone=True) if p in touched else pkg.data[p])
        if QR_PART not in pkg.data:
            zout.writestr(QR_PART, png, compress_type=ZIP_DEFLATED)
    return dict(source_sha256=pkg.sha, output_sha256=file_hash(output), date=day.isoformat(), language=lang,
                title=content(title), series=SERIES[lang], url=URL, qr_sha256=digest(png), cover=cover,
                footer_parts=footers, date_parts=dates, edition_parts=sorted(touched | {QR_PART}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("output")
    parser.add_argument("--language", choices=SERIES, required=True)
    parser.add_argument("--vendor", choices=["NVIDIA", "AMD"], required=True)
    parser.add_argument("--code", choices=["C/C++", "Fortran"], required=True)
    parser.add_argument("--date", required=True)
    parser.add_argument("--report", required=True)
    a = parser.parse_args()
    report = local_path(a.report)
    require(not report.exists() and report not in (local_path(a.source),
            local_path(a.output)), "Choose a fresh report path")
    new_json(report, make(a.source, a.output, a.language, a.vendor, a.code, a.date))
