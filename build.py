#!/usr/bin/env python3
"""
build.py - Pretendard 1.3.9 (static/alternative TTF)에서 Pretender 폰트 40종을 만든다.

    python build.py <Pretendard-1.3.9 폴더> [--out dist/fonts]

패밀리 4종 × 폭 5종(100/95/90/85/80) × Regular·Bold
  Pretender       줄간격 1.193em, 숫자 비례폭
  PretenderSL     줄간격 1.080em, 숫자 비례폭
  Pretender TF    줄간격 1.193em, 숫자 고정폭(tnum 굽기), 숫자 칸 폭 축소
  PretenderSL TF  줄간격 1.080em, 위와 같음

Bold는 Pretendard SemiBold이며, 숫자 칸 폭은 Regular와 같게 맞춘다.
TF Bold는 숫자와 , . : ; - 공백의 칸 폭·위치까지 Regular와 같다 (TFPlan 참고).

SIL OFL: 수정본에는 예약 이름(Pretendard)을 쓸 수 없다.
"""

import argparse
import os
import re

from fontTools.misc.roundTools import otRound
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.otBase import BaseTable, ValueRecord
from fontTools.ttLib.tables.ttProgram import Program

RELEASE = "2026.12.11"
WIDTHS = [100, 95, 90, 85, 80]
# Bold 슬롯에는 SemiBold를 넣는다 (진짜 Bold는 본문용으로 너무 굵다)
SOURCES = {"Regular": "Pretendard-Regular.ttf", "Bold": "Pretendard-SemiBold.ttf"}
SL_METRICS = (1765, -447)          # 1.080em, 원본은 1950/-494 (1.193em)
TF_MIN_GAP = 120                   # TF 숫자 사이 최소 간격 (가장 넓은 숫자 쌍 기준, 100% 폭에서)
TF_PUNCT = ",.:;- "                # TF Bold에서 칸 폭·위치를 Regular에 맞출 문장부호·공백
VARIABLE = os.path.join("public", "variable", "PretendardVariable.ttf")

FS_BOLD, FS_REGULAR, MAC_BOLD = 0x0020, 0x0040, 0x0001


# ---------------------------------------------------------------- 이름·굵기

def set_style(font, family, style):
    os2, head = font["OS/2"], font["head"]
    os2.usWeightClass = 700 if style == "Bold" else 400
    sel = os2.fsSelection & ~(FS_BOLD | FS_REGULAR)
    os2.fsSelection = sel | (FS_BOLD if style == "Bold" else FS_REGULAR)
    head.macStyle = (head.macStyle & ~MAC_BOLD) | (MAC_BOLD if style == "Bold" else 0)

    full = family if style == "Regular" else f"{family} {style}"
    ps = re.sub(r"[^A-Za-z0-9]", "", family) + "-" + style
    name = font["name"]
    version = f"{name.getDebugName(5)}; Pretender {RELEASE}"
    for nid, value in {1: family, 2: style, 3: full, 4: full, 5: version, 6: ps, 16: family, 17: style}.items():
        name.setName(value, nid, 3, 1, 0x409)
        name.setName(value, nid, 1, 0, 0)
    name.removeNames(nameID=25)
    if "DSIG" in font:      # 수정 후에는 무효한 서명
        del font["DSIG"]


# ---------------------------------------------------------------- 가로 폭

def _scale_layout(obj, s, seen):
    """GPOS/GDEF 안의 가로 값(커닝·앵커·캐럿)을 스케일. 공유 객체는 한 번만."""
    if isinstance(obj, list):
        for v in obj:
            _scale_layout(v, s, seen)
        return
    if not isinstance(obj, (BaseTable, ValueRecord)) or id(obj) in seen:
        return
    seen.add(id(obj))
    if isinstance(obj, ValueRecord):
        for a in ("XPlacement", "XAdvance"):
            if hasattr(obj, a):
                setattr(obj, a, otRound(getattr(obj, a) * s))
        return
    obj.ensureDecompiled()
    kind = type(obj).__name__
    if kind == "Anchor":
        obj.XCoordinate = otRound(obj.XCoordinate * s)
    elif kind == "CaretValue" and hasattr(obj, "Coordinate"):
        obj.Coordinate = otRound(obj.Coordinate * s)
    for v in list(vars(obj).values()):
        _scale_layout(v, s, seen)


def scale_width(font, pct):
    if pct == 100:
        return
    s = pct / 100
    glyf, hmtx = font["glyf"], font["hmtx"]
    order = font.getGlyphOrder()
    for n in order:
        g = glyf[n]
        if g.isComposite():
            for c in g.components:
                if hasattr(c, "x"):
                    c.x = otRound(c.x * s)
        elif g.numberOfContours > 0:
            g.coordinates = GlyphCoordinates([(otRound(x * s), y) for x, y in g.coordinates])
    for n in order:
        g = glyf[n]
        if g.numberOfContours:
            g.recalcBounds(glyf)
        adv, lsb = hmtx[n]
        hmtx[n] = (otRound(adv * s), g.xMin if g.numberOfContours else otRound(lsb * s))
    for tag in ("GPOS", "GDEF"):
        if tag in font:
            _scale_layout(font[tag].table, s, set())
    os2 = font["OS/2"]
    os2.xAvgCharWidth = otRound(os2.xAvgCharWidth * s)


# ---------------------------------------------------------------- TF

def _tnum_mapping(font):
    gsub = font["GSUB"].table
    out = {}
    for fr in gsub.FeatureList.FeatureRecord:
        if fr.FeatureTag != "tnum":
            continue
        for i in fr.Feature.LookupListIndex:
            for st in gsub.LookupList.Lookup[i].SubTable:
                st = getattr(st, "ExtSubTable", st)
                out.update(st.mapping)
    return out


def _flatten(glyf, n):
    """컴포지트 글리프를 같은 모양의 단순 글리프로."""
    g = glyf[n]
    coords, ends, flags = g.getCoordinates(glyf)
    del g.components
    g.numberOfContours = len(ends)
    g.coordinates, g.endPtsOfContours, g.flags = GlyphCoordinates(coords), list(ends), flags
    g.program = Program()
    g.program.fromBytecode(b"")
    g.recalcBounds(glyf)


def _digit_glyphs(font):
    cmap = font.getBestCmap()
    return [cmap[cp] for cp in range(0x30, 0x3A)]


def _punct_glyphs(font):
    cmap = font.getBestCmap()
    return [cmap[ord(c)] for c in TF_PUNCT]


def bake_tnum(font):
    """숫자 0-9의 cmap이 tnum 글리프를 직접 가리키게 한다. tnum 글리프에는 커닝이 없으므로
    피처를 지원하지 않는 앱에서도, 커닝을 켠 앱에서도 칸 폭이 일정하다.
    문장부호(, . : ;)의 tnum 변형은 쓰지 않는다 (비례폭 유지)."""
    mapping = _tnum_mapping(font)
    digits = set(_digit_glyphs(font))
    for table in font["cmap"].tables:
        for cp, g in list(table.cmap.items()):
            if g in digits and g in mapping:
                table.cmap[cp] = mapping[g]


def _protect(font, targets):
    """targets를 고치기 전에, targets를 부품으로 쓰는 글자(전각 숫자, 콜론 등)와
    컴포지트인 targets를 분해해서 지금 모양으로 고정한다."""
    glyf = font["glyf"]
    targets = set(targets)

    def uses(n):
        g = glyf[n]
        return g.isComposite() and any(c.glyphName in targets or uses(c.glyphName) for c in g.components)

    todo = [n for n in font.getGlyphOrder() if uses(n)] + [t for t in targets if glyf[t].isComposite()]
    for n in dict.fromkeys(todo):
        _flatten(glyf, n)


def _set_outline(font, n, coords, ends=None, flags=None, adv=None):
    glyf, hmtx = font["glyf"], font["hmtx"]
    g = glyf[n]
    g.coordinates = GlyphCoordinates([(otRound(x), y) for x, y in coords])
    if ends is not None:
        g.endPtsOfContours, g.flags, g.numberOfContours = list(ends), flags, len(ends)
    g.recalcBounds(glyf)
    hmtx[n] = (hmtx[n][0] if adv is None else adv, g.xMin)


def _ink(coords):
    xs = [x for x, _ in coords]
    return min(xs), max(xs)


def _stem(coords, ends, y=500):
    """y 높이에서 첫 윤곽 구간의 폭 (숫자 1의 기둥 굵기 측정용)."""
    xs, s = [], 0
    for e in ends:
        pts = coords[s:e + 1]
        s = e + 1
        for i in range(len(pts)):
            (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % len(pts)]
            if (y0 - y) * (y1 - y) < 0:
                xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    xs.sort()
    return xs[1] - xs[0]


def match_regular_digits(font, regular):
    """Bold 숫자의 칸 폭을 Regular와 같게 (글자를 가로로 그만큼 좁힌다).
    Regular↔Bold를 바꿔도 숫자 위치가 밀리지 않는다."""
    digits = _digit_glyphs(font)
    _protect(font, digits)
    glyf, hmtx = font["glyf"], font["hmtx"]
    for n in digits:
        adv = regular["hmtx"][n][0]
        k = adv / hmtx[n][0]
        _set_outline(font, n, [(x * k, y) for x, y in glyf[n].coordinates], adv=adv)


class TFPlan:
    """TF 숫자·문장부호 배치 (100% 폭 기준, 폭 축소 전에 적용).

    Regular: 숫자 모양은 원본 tnum 그대로, 가장 좁은 숫자 쌍 간격이 TF_MIN_GAP이 될 때까지
             칸 폭을 줄인다 (좌우 여백을 같은 양씩).
    Bold:    칸 폭·숫자 가운데를 Regular와 같게. 간격 조건을 지키도록 가로 k배로 좁히고,
             그만큼 가늘어지는 획은 가변 폰트에서 더 굵은 굵기를 가져와 SemiBold 굵기로 되돌린다.
             문장부호(, . : ; -)와 공백도 칸 폭·가운데를 Regular와 같게."""

    def __init__(self, src_dir, variable):
        reg = TTFont(os.path.join(src_dir, SOURCES["Regular"]))
        bake_tnum(reg)
        g, h = reg["glyf"], reg["hmtx"]
        names = _digit_glyphs(reg)
        outl = [g[n].getCoordinates(g)[0] for n in names]
        advs = {h[n][0] for n in names}
        assert len(advs) == 1, advs
        tnum_adv = advs.pop()
        inks = [_ink(c) for c in outl]
        gap0 = min(tnum_adv - a[1] + b[0] for a in inks for b in inks)
        self.advance = tnum_adv - (gap0 - TF_MIN_GAP)
        self.shift = -(tnum_adv - self.advance) / 2
        self.centers = [(a + b) / 2 + self.shift for a, b in inks]
        self.punct = {}
        for n in _punct_glyphs(reg):
            co = g[n].getCoordinates(g)[0] if g[n].numberOfContours else []
            self.punct[n] = (h[n][0], sum(_ink(co)) / 2 if len(co) else None)

        # Bold 숫자: SemiBold 정적 폰트의 '1' 기둥 굵기를 목표로 가변 폰트 굵기를 고른다
        sb = TTFont(os.path.join(src_dir, SOURCES["Bold"]))
        bake_tnum(sb)
        sg = sb["glyf"]
        one = sg[_digit_glyphs(sb)[1]].getCoordinates(sg)
        target = _stem(one[0], one[1])
        mapping, cmap = _tnum_mapping(variable), variable.getBestCmap()
        best = None
        for w in range(600, 801, 5):
            gs = variable.getGlyphSet(location={"wght": w})
            glyphs = []
            for cp in range(0x30, 0x3A):
                rec = DecomposingRecordingPen(gs)
                gs[mapping[cmap[cp]]].draw(rec)
                pen = TTGlyphPen(None)
                rec.replay(pen)
                glyphs.append(pen.glyph())
            widths = [b - a for a, b in (_ink(x.coordinates) for x in glyphs)]
            k = min(1.0, min((self.advance - ca + cb - TF_MIN_GAP) / ((wa + wb) / 2)
                             for ca, wa in zip(self.centers, widths) for cb, wb in zip(self.centers, widths)))
            stem = _stem(list(glyphs[1].coordinates), glyphs[1].endPtsOfContours) * k
            if best is None or abs(stem - target) < abs(best[0] - target):
                best = (stem, w, k, glyphs)
        _, self.bold_wght, self.bold_k, self.bold_glyphs = best

    def apply(self, font, style):
        digits = _digit_glyphs(font)
        if style == "Regular":
            _protect(font, digits)
            g = font["glyf"]
            for n in digits:
                _set_outline(font, n, [(x + self.shift, y) for x, y in g[n].coordinates], adv=self.advance)
            return
        punct = _punct_glyphs(font)
        _protect(font, digits + punct)
        for n, c, src in zip(digits, self.centers, self.bold_glyphs):
            a, b = _ink(src.coordinates)
            cb = (a + b) / 2
            coords = [(c + (x - cb) * self.bold_k, y) for x, y in src.coordinates]
            _set_outline(font, n, coords, src.endPtsOfContours, src.flags, adv=self.advance)
        g = font["glyf"]
        for n in punct:
            adv, c = self.punct[n]
            if c is None:           # 공백: 칸 폭만
                font["hmtx"][n] = (adv, font["hmtx"][n][1])
                continue
            a, b = _ink(g[n].coordinates)
            dx = c - (a + b) / 2
            _set_outline(font, n, [(x + dx, y) for x, y in g[n].coordinates], adv=adv)


# ---------------------------------------------------------------- 줄간격

def set_line_metrics(font, ascent, descent):
    hhea, os2 = font["hhea"], font["OS/2"]
    hhea.ascent, hhea.descent, hhea.lineGap = ascent, descent, 0
    os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = ascent, descent, 0
    os2.usWinAscent, os2.usWinDescent = ascent, -descent


# ---------------------------------------------------------------- 조립

FAMILIES = [
    # (패밀리, 출력 폴더, SL, TF)
    ("Pretender", "Pretender", False, False),
    ("PretenderSL", "PretenderSL", True, False),
    ("Pretender TF", "Pretender TF", False, True),
    ("PretenderSL TF", "PretenderSL TF", True, True),
]


def build_one(src_dir, base, sl, tf, pct, style, plan=None):
    font = TTFont(os.path.join(src_dir, SOURCES[style]))
    family = base if pct == 100 else f"{base} {pct}"
    set_style(font, family, style)
    if tf:
        bake_tnum(font)
        plan.apply(font, style)
    elif style != "Regular":
        match_regular_digits(font, TTFont(os.path.join(src_dir, SOURCES["Regular"])))
    scale_width(font, pct)
    if sl:
        set_line_metrics(font, *SL_METRICS)
    return font, family


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pretendard", help="Pretendard-1.3.9 폴더 (public/static/alternative, public/variable 포함)")
    ap.add_argument("--out", default=os.path.join("dist", "fonts"))
    args = ap.parse_args()
    src_dir = os.path.join(args.pretendard, "public", "static", "alternative")
    plan = TFPlan(src_dir, TTFont(os.path.join(args.pretendard, VARIABLE)))
    print(f"TF: 숫자 칸 폭 {plan.advance}, Bold 가변 굵기 {plan.bold_wght}, k={plan.bold_k:.3f}")

    for base, folder, sl, tf in FAMILIES:
        outdir = os.path.join(args.out, folder)
        os.makedirs(outdir, exist_ok=True)
        for pct in WIDTHS:
            for style in SOURCES:
                font, family = build_one(src_dir, base, sl, tf, pct, style, plan)
                path = os.path.join(outdir, f"{family} {style}.ttf")
                font.save(path)
                print(path)


if __name__ == "__main__":
    main()
