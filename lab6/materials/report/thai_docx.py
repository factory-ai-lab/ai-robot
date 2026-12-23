"""Small helpers for Thai .docx made from scratch (python-docx).

Word on the owner's machine does no Thai word breaking: a zero-width space goes between Thai words
(libthai's breaks), Thai runs carry <w:cs/>, non-Thai runs do not, paragraphs are left-aligned.
"""
import ctypes, re
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

FONT = "TH Sarabun New"
_lib = ctypes.CDLL("libthai.so.0")
_lib.th_brk_new.restype = ctypes.c_void_p
_lib.th_brk_find_breaks.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.POINTER(ctypes.c_int), ctypes.c_size_t]
_BRK = _lib.th_brk_new(None)
THAI = re.compile(r"[฀-๿]+")
ZW = "​"


def thai_breaks(s):
    """Thai text -> the same text with ZWSP at word breaks."""
    b = s.encode("tis-620")
    pos = (ctypes.c_int * (len(b) + 1))()
    n = _lib.th_brk_find_breaks(_BRK, b, pos, len(b) + 1)
    out, last = [], 0
    for i in range(n):
        out.append(s[last:pos[i]]); last = pos[i]
    out.append(s[last:])
    return ZW.join(p for p in out if p)


def _pieces(text):
    """text -> [(piece, is_thai)] with Thai and non-Thai apart (spaces go with the non-Thai side)."""
    out, i = [], 0
    for m in THAI.finditer(text):
        if m.start() > i:
            out.append((text[i:m.start()], False))
        out.append((thai_breaks(m.group()), True))
        i = m.end()
    if i < len(text):
        out.append((text[i:], False))
    return out


def _font(run, size, bold=False, italic=False, mono=False, color=None):
    rpr = run._r.get_or_add_rPr()
    f = rpr.find(qn("w:rFonts"))
    if f is None:
        f = OxmlElement("w:rFonts"); rpr.insert(0, f)
    name = "Consolas" if mono else FONT
    for a in ("w:ascii", "w:hAnsi", "w:cs"):
        f.set(qn(a), FONT if a == "w:cs" else name)
    run.font.size = Pt(size)
    szcs = OxmlElement("w:szCs"); szcs.set(qn("w:val"), str(int(size * 2))); rpr.append(szcs)
    if bold:
        run.bold = True
        rpr.append(OxmlElement("w:bCs"))
    if italic:
        run.italic = True
    if color:
        from docx.shared import RGBColor
        run.font.color.rgb = RGBColor.from_string(color)


def add_text(par, text, size=15, bold=False, italic=False, mono=False, color=None):
    for piece, thai in _pieces(text):
        r = par.add_run(piece)
        _font(r, size, bold, italic, mono and not thai, color)
        if thai:
            r._r.get_or_add_rPr().append(OxmlElement("w:cs"))
    return par


def rich(par, spec, size=15):
    """spec: [('text', {'bold':True}), 'plain', ...]"""
    for s in spec:
        if isinstance(s, str):
            add_text(par, s, size)
        else:
            add_text(par, s[0], s[1].get("size", size), **{k: v for k, v in s[1].items() if k != "size"})
    return par


def audit(doc_xml):
    """-> (thai runs without cs, non-Thai runs with cs, longest unbreakable chunk)"""
    import lxml.etree as ET
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    root = ET.fromstring(doc_xml)
    bad_thai = bad_latin = 0
    for r in root.iter(qn("w:r")):
        t = "".join(x.text or "" for x in r.iter(qn("w:t")))
        if not t:
            continue
        cs = r.find("w:rPr/w:cs", ns) is not None
        if THAI.search(t) and not cs: bad_thai += 1
        if not THAI.search(t) and cs: bad_latin += 1
    longest = 0
    for p in root.iter(qn("w:p")):
        t = "".join(x.text or "" for x in p.iter(qn("w:t")))
        for chunk in re.split(r"[ ​]", t):
            if THAI.search(chunk):
                longest = max(longest, len(chunk))
    return bad_thai, bad_latin, longest
