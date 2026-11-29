"""Add the Vietnamese letters a game font lacks, using that font's own shapes.

Many handwriting fonts in the game have plain Latin and Latin-1 (à, á, â, ã, ...) but not the
Vietnamese-only letters (ơ, ư, ạ, ả, ấ, ầ, ặ, ệ, ...). For each missing letter this builds a new
glyph from the font's own letter and accent outlines:
  - grave, acute, circumflex, tilde and breve are copied from the font's existing à, á, â, ã, ă
  - dot below, hook above and the horn (ơ, ư) are drawn from the font's period / accent size
The result keeps the font's style. Nothing is shipped from the game: it runs on the user's files.
"""
import io
import math
import unicodedata

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

TONES = {0x300: "grave", 0x301: "acute", 0x309: "hook", 0x303: "tilde", 0x323: "dot"}
SHAPES = {0x302: "circ", 0x306: "breve", 0x31B: "horn"}

# Every precomposed Vietnamese letter (plus the ones Latin-1 lacks)
VIET_RANGE = list(range(0xC0, 0x100)) + list(range(0x1EA0, 0x1EFA)) + [
    0x102, 0x103, 0x110, 0x111, 0x128, 0x129, 0x168, 0x169, 0x1A0, 0x1A1, 0x1AF, 0x1B0,
]

# (precomposed code point, its base) used to copy an accent shape out of the font
ACCENT_REFS = {
    False: {"grave": (0xE0, 0x61), "acute": (0xE1, 0x61), "circ": (0xE2, 0x61),
            "tilde": (0xE3, 0x61), "breve": (0x103, 0x61)},
    True: {"grave": (0xC0, 0x41), "acute": (0xC1, 0x41), "circ": (0xC2, 0x41),
           "tilde": (0xC3, 0x41), "breve": (0x102, 0x41)},
}


def _split_contours(ops):
    out, cur = [], []
    for op, args in ops:
        if op == "moveTo" and cur:
            out.append(cur)
            cur = []
        cur.append((op, args))
        if op in ("closePath", "endPath"):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def _bounds(contours):
    pen = BoundsPen(None)
    for c in contours:
        for op, args in c:
            getattr(pen, op)(*args)
    return pen.bounds  # (xmin, ymin, xmax, ymax) or None


def _replay(contours, pen, dx=0, dy=0):
    tp = TransformPen(pen, (1, 0, 0, 1, dx, dy))
    for c in contours:
        for op, args in c:
            getattr(tp, op)(*args)


def _area(points):
    return sum(points[i][0] * points[(i + 1) % len(points)][1] -
               points[(i + 1) % len(points)][0] * points[i][1] for i in range(len(points))) / 2


class _Fixer:
    def __init__(self, font):
        self.font = font
        self.cmap = font.getBestCmap()
        self.gs = font.getGlyphSet()
        self.upm = font["head"].unitsPerEm
        self.cache = {}

    # -- reading outlines -------------------------------------------------
    def contours(self, cp):
        if cp in self.cache:
            return self.cache[cp]
        name = self.cmap.get(cp)
        if name is None:
            return None
        pen = DecomposingRecordingPen(self.gs)
        self.gs[name].draw(pen)
        res = _split_contours(pen.value)
        self.cache[cp] = res
        return res

    def advance(self, cp):
        return self.font["hmtx"][self.cmap[cp]][0]

    def letter(self, cp):
        """Outlines of a plain letter. 'i' loses its dot so accents can replace it."""
        c = self.contours(cp)
        if c is None:
            return None
        if cp in (0x69, 0x131) and len(c) > 1:
            c = sorted(c, key=lambda k: _bounds([k])[1])[:-1]  # drop the topmost contour (the dot)
        return c

    def harvest(self, composed_cp, base_cp):
        """Split a precomposed glyph into its base-letter contours and its accent contours.

        Contours are matched to the plain letter by size (the composite may shift the base by
        a few units). Returns (accent contours, bounds of the base as drawn in the composed glyph).
        """
        comp, base = self.contours(composed_cp), self.contours(base_cp)
        if comp is None or base is None:
            return None
        tol = self.upm * 0.01
        left = list(base)
        matched, mark = [], []
        for c in comp:
            b = _bounds([c])
            hit = None
            for cand in left:
                cb = _bounds([cand])
                if (abs((cb[2] - cb[0]) - (b[2] - b[0])) <= tol and abs((cb[3] - cb[1]) - (b[3] - b[1])) <= tol
                        and abs(cb[1] - b[1]) <= tol):
                    hit = cand
                    break
            if hit is not None:
                left.remove(hit)
                matched.append(c)
            else:
                mark.append(c)
        if not mark or not matched:
            return None
        return mark, _bounds(matched)

    def accent(self, kind, upper):
        """(contours, base bbox, accent bbox): an accent as it sits over its reference letter."""
        for up in ([upper, False] if upper else [False]):
            ref = ACCENT_REFS[up].get(kind)
            if not ref:
                continue
            res = self.harvest(*ref)
            if res:
                mark, base_bb = res
                return mark, base_bb, _bounds(mark)
        return self._spacing_accent(kind, upper) or (self._drawn_breve(upper) if kind == "breve" else None)

    SPACING = {"tilde": (0x2DC, 0x7E), "breve": (0x2D8,), "grave": (0x60,), "acute": (0xB4, 0x27),
               "circ": (0x2C6, 0x5E)}

    def _drawn_breve(self, upper):
        ref_cp = 0x41 if upper else 0x61
        letter = self.letter(ref_cp)
        if not letter:
            return None
        ref_bb = _bounds(letter)
        w = (ref_bb[2] - ref_bb[0]) * 0.62
        h = w * 0.62
        cx = (ref_bb[0] + ref_bb[2]) / 2
        bottom = ref_bb[3] + self.upm * 0.05
        line = []
        for i in range(13):
            ang = math.radians(200 + 140 * i / 12)
            line.append((cx + (w / 2) * math.cos(ang) * 1.05, bottom + h * (0.5 + 0.5 * math.sin(ang))))
        ac = self.accent("acute", upper)
        thick = (max(min(ac[2][2] - ac[2][0], ac[2][3] - ac[2][1]) * 0.95, self.upm * 0.03) if ac else self.upm * 0.04) * 0.6
        ops, pts = self.stroke(line, thick)
        mark = [self.orient(ops, pts, letter)]
        return mark, ref_bb, _bounds(mark)

    def _spacing_accent(self, kind, upper):
        """Fallback when the font has no precomposed letter to copy: use the spacing accent."""
        ref_cp = 0x41 if upper else 0x61
        ref_bb = _bounds(self.letter(ref_cp)) if self.letter(ref_cp) else None
        for cp in self.SPACING.get(kind, ()):
            c = self.contours(cp)
            if not c or not ref_bb:
                continue
            b = _bounds(c)
            h = b[3] - b[1]
            # centre it over the reference letter, just above its top
            dx = (ref_bb[0] + ref_bb[2]) / 2 - (b[0] + b[2]) / 2
            dy = ref_bb[3] + self.upm * 0.05 - b[1]
            mark = [_shift(k, dx, dy) for k in c]
            return mark, ref_bb, _bounds(mark)
        return None

    # -- drawn marks ------------------------------------------------------
    def stroke(self, centerline, thick):
        """Closed polygon (list of contour ops) around a polyline, with the given thickness."""
        left, right = [], []
        n = len(centerline)
        for i, (x, y) in enumerate(centerline):
            a = centerline[max(i - 1, 0)]
            b = centerline[min(i + 1, n - 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dy) or 1
            nx, ny = -dy / ln, dx / ln
            t = thick / 2 * (1 if i < n - 1 else 0.6)  # taper the tip a little
            left.append((x + nx * t, y + ny * t))
            right.append((x - nx * t, y - ny * t))
        pts = left + right[::-1]
        pts = [(round(x), round(y)) for x, y in pts]
        ops = [("moveTo", (pts[0],))] + [("lineTo", (p,)) for p in pts[1:]] + [("closePath", ())]
        return ops, pts

    def orient(self, ops, pts, like):
        """Flip a drawn polygon so it winds the same way as the font's outlines."""
        ref = max(like, key=lambda c: abs(_bounds([c])[2] - _bounds([c])[0]) if _bounds([c]) else 0)
        ref_pts = [p for op, a in ref for p in a if op in ("moveTo", "lineTo", "qCurveTo", "curveTo") and p]
        if len(ref_pts) < 3 or _area(ref_pts) * _area(pts) >= 0:
            return ops
        rev = pts[::-1]
        return [("moveTo", (rev[0],))] + [("lineTo", (p,)) for p in rev[1:]] + [("closePath", ())]

    def hook_mark(self, cx, bottom, w, h, thick, like):
        """A question-mark-like hook, bounding box (w x h) with its bottom at `bottom`."""
        pts = []
        steps = 14
        for i in range(steps + 1):
            ang = math.radians(200 - 270 * i / steps)  # from the left, over the top, down the right
            pts.append((cx + (w / 2) * math.cos(ang) * 0.9, bottom + h * 0.62 + (h * 0.38) * math.sin(ang)))
        # tail curling back toward the centre
        last = pts[-1]
        pts.append((last[0] - w * 0.12, last[1] - h * 0.22))
        ops, p = self.stroke(pts, thick)
        return [self.orient(ops, p, like)]

    def horn_mark(self, bb, upper, shape_cp, like, thick):
        x0, y0, x1, y1 = bb
        w, h = x1 - x0, y1 - y0
        if shape_cp in (0x75, 0x55):  # u: the horn leaves the right stem's top
            p0 = (x0 + w * 0.80, y0 + h * 0.80)
            p1 = (x0 + w * 1.00, y0 + h * 0.88)
            p2 = (x0 + w * 1.13, y0 + h * 1.02)
        else:  # o: the horn leaves the upper right of the bowl
            p0 = (x0 + w * 0.78, y0 + h * 0.74)
            p1 = (x0 + w * 1.00, y0 + h * 0.80)
            p2 = (x0 + w * 1.14, y0 + h * 0.98)
        centerline = []
        for i in range(11):
            t = i / 10
            centerline.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0],
                               (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]))
        ops, p = self.stroke(centerline, thick)
        return [self.orient(ops, p, like)]

    def build_stroked_d(self, cp):
        """d / D with a horizontal bar through the stem (Vietnamese đ, Đ)."""
        base_cp = 0x44 if cp == 0x110 else 0x64
        letter = self.letter(base_cp)
        if not letter or 0x2D not in self.cmap:
            return None
        lb = _bounds(letter)
        w, h = lb[2] - lb[0], lb[3] - lb[1]
        thick = max(self.upm * 0.035, 20)
        if cp == 0x110:
            y = lb[1] + h * 0.5
            bar = _rect_ops(lb[0] - w * 0.14, y - thick / 2, lb[0] + w * 0.55, y + thick / 2)
        else:
            y = lb[1] + h * 0.70
            bar = _rect_ops(lb[2] - w * 0.62, y - thick / 2, lb[2] + w * 0.10, y + thick / 2)
        pts = [a for op, args in bar for a in args if op in ("moveTo", "lineTo")]
        bar = self.orient(bar, [p[0] if isinstance(p[0], tuple) else p for p in pts], letter)
        return list(letter) + [bar], self.advance(base_cp)

    # -- building one letter ---------------------------------------------
    def build(self, cp):
        if cp in (0x110, 0x111):
            return self.build_stroked_d(cp)
        parts = unicodedata.normalize("NFD", chr(cp))
        base_ch, marks = parts[0], [ord(m) for m in parts[1:]]
        if len(parts) == 1 or any(m not in TONES and m not in SHAPES for m in marks):
            return None  # not a letter this module composes (cedilla, diaeresis, ...)
        tone = next((TONES[m] for m in marks if m in TONES), None)
        shape = next((SHAPES[m] for m in marks if m in SHAPES), None)
        upper = base_ch.isupper()
        base_cp = ord(base_ch)
        letter = self.letter(base_cp)
        if letter is None:
            return None
        adv = self.advance(base_cp)
        out = list(letter)
        lb = _bounds(letter)
        thick_ref = self.accent("acute", upper)
        if thick_ref is None:
            return None
        acute_bb = thick_ref[2]
        thick = max(min(acute_bb[2] - acute_bb[0], acute_bb[3] - acute_bb[1]) * 0.95, self.upm * 0.03)

        top_bb = lb  # where the next accent sits
        shape_bb = None
        if shape in ("circ", "breve"):
            acc = self.accent(shape, upper)
            if acc is None:
                return None
            mark, ref_base, mb = acc
            dx = (lb[0] + lb[2]) / 2 - (ref_base[0] + ref_base[2]) / 2
            dy = lb[3] - ref_base[3]
            out += [_shift(c, dx, dy) for c in mark]
            shape_bb = (mb[0] + dx, mb[1] + dy, mb[2] + dx, mb[3] + dy)
        elif shape == "horn":
            out += self.horn_mark(lb, upper, base_cp, letter, thick)

        if tone == "dot":
            period = self.contours(0x2E)
            if period is None:
                return None
            pb = _bounds(period)
            s = 0.9
            cx = (lb[0] + lb[2]) / 2
            ty = lb[1] - self.upm * 0.05
            for c in period:
                out.append(_scale_to(c, s, cx - s * (pb[0] + pb[2]) / 2, ty - s * pb[3]))
        elif tone:
            acc = self.accent("acute" if tone == "hook" else tone, upper)
            if acc is None:
                return None
            mark, ref_base, mb = acc
            w, h = mb[2] - mb[0], mb[3] - mb[1]
            if shape_bb:  # stacked over the circumflex / breve
                scx = (shape_bb[0] + shape_bb[2]) / 2
                sw = shape_bb[2] - shape_bb[0]
                if tone == "acute":
                    cx, bottom = scx + sw * 0.42, shape_bb[3] - h * 0.55
                elif tone == "grave":
                    cx, bottom = scx - sw * 0.42, shape_bb[3] - h * 0.55
                else:
                    cx, bottom = scx, shape_bb[3] + self.upm * 0.03
            else:
                cx = (lb[0] + lb[2]) / 2 + ((mb[0] + mb[2]) / 2 - (ref_base[0] + ref_base[2]) / 2)
                bottom = mb[1] + (lb[3] - ref_base[3])
            if tone == "hook":
                out += self.hook_mark(cx, bottom, w * 1.15, h * 1.5, thick * 0.6, letter)
            else:
                out += [_shift(c, cx - (mb[0] + mb[2]) / 2, bottom - mb[1]) for c in mark]
        return out, adv


def _rect_ops(x0, y0, x1, y1):
    pts = [(round(x0), round(y0)), (round(x0), round(y1)), (round(x1), round(y1)), (round(x1), round(y0))]
    return [("moveTo", (pts[0],))] + [("lineTo", (p,)) for p in pts[1:]] + [("closePath", ())]


def _shift(contour, dx, dy):
    return _map(contour, lambda x, y: (x + dx, y + dy))


def _scale_to(contour, s, dx, dy):
    return _map(contour, lambda x, y: (x * s + dx, y * s + dy))


def _map(contour, fn):
    res = []
    for op, args in contour:
        res.append((op, tuple(None if p is None else tuple(round(v) for v in fn(*p)) for p in args)))
    return res


def patch_ttf(data, only_missing_in=None):
    """Return patched font bytes, or None if there is nothing to add or it cannot be done."""
    try:
        font = TTFont(io.BytesIO(data))
    except Exception:
        return None
    if "glyf" not in font or "fvar" in font:
        return None
    cmap = font.getBestCmap()
    if not all(c in cmap for c in (0x61, 0x65, 0x6F, 0x75, 0xE0, 0xE1, 0x2E)):
        return None  # no Latin-1: pixel / display / CJK fonts
    fx = _Fixer(font)
    wanted = [c for c in VIET_RANGE if c not in cmap]
    if only_missing_in is not None:
        wanted = [c for c in wanted if c in only_missing_in]
    if not wanted:
        return None

    order = font.getGlyphOrder()
    glyf, hmtx = font["glyf"], font["hmtx"]
    added = 0
    for cp in wanted:
        res = fx.build(cp)
        if res is None:
            continue
        contours, adv = res
        pen = TTGlyphPen(None)
        try:
            _replay(contours, pen)
            glyph = pen.glyph()
        except Exception:
            continue
        name = "uni%04X" % cp
        if name in glyf.glyphs:
            continue
        glyf.glyphs[name] = glyph
        order.append(name)
        glyph.recalcBounds(glyf)
        hmtx[name] = (adv, getattr(glyph, "xMin", 0))
        for table in font["cmap"].tables:
            if table.isUnicode():
                table.cmap[cp] = name
        added += 1
    if not added:
        return None
    font.setGlyphOrder(order)
    glyf.glyphOrder = order
    if "post" in font:
        font["post"].formatType = 3.0
    for t in ("hdmx", "VDMX", "LTSH"):
        if t in font:
            del font[t]
    out = io.BytesIO()
    font.save(out)
    return out.getvalue()
