#!/usr/bin/env python3
"""
build.py - Pretendard 1.3.9 (static/alternative TTF)에서 Pretender 폰트 40종을 만든다.

    python build.py <Pretendard-1.3.9 폴더> [--out dist/fonts]

패밀리 4종 × 폭 5종(100/95/90/85/80) × Regular·Bold
  Pretender       줄간격 1.193em, 숫자 비례폭
  PretenderSL     줄간격 1.080em, 숫자 비례폭
  Pretender TF    줄간격 1.193em, 숫자 고정폭(tnum 굽기), 숫자 글자 93%
  PretenderSL TF  줄간격 1.080em, 위와 같음

Bold는 Pretendard SemiBold이며, 숫자 칸 폭은 Regular와 같게 맞춘다.

SIL OFL: 수정본에는 예약 이름(Pretendard)을 쓸 수 없다.
"""

import argparse
import os
import re

from fontTools.misc.roundTools import otRound
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates
from fontTools.ttLib.tables.otBase import BaseTable, ValueRecord
from fontTools.ttLib.tables.ttProgram import Program

RELEASE = "2026.11.17"
WIDTHS = [100, 95, 90, 85, 80]
# Bold 슬롯에는 SemiBold를 넣는다 (진짜 Bold는 본문용으로 너무 굵다)
SOURCES = {"Regular": "Pretendard-Regular.ttf", "Bold": "Pretendard-SemiBold.ttf"}
SL_METRICS = (1765, -447)          # 1.080em, 원본은 1950/-494 (1.193em)
DIGIT_SCALE = 0.93                 # TF 숫자 글자 모양만 이만큼 좁힌다 (칸 폭은 유지)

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


def _transform_digits(font, fn):
    """숫자 글리프마다 fn(glyph name, xMin, xMax) -> (x 변환 함수, 새 advance)를 적용.
    숫자를 부품으로 쓰는 글자(전각 숫자 등)는 먼저 분해해서 모양을 고정한다."""
    glyf, hmtx = font["glyf"], font["hmtx"]
    digits = set(_digit_glyphs(font))

    def uses(n):
        g = glyf[n]
        return g.isComposite() and any(c.glyphName in digits or uses(c.glyphName) for c in g.components)

    for n in [n for n in font.getGlyphOrder() if uses(n)] + [d for d in digits if glyf[d].isComposite()]:
        _flatten(glyf, n)
    for n in digits:
        g = glyf[n]
        tx, adv = fn(n, g.xMin, g.xMax)
        g.coordinates = GlyphCoordinates([(otRound(tx(x)), y) for x, y in g.coordinates])
        g.recalcBounds(glyf)
        hmtx[n] = (adv, g.xMin)


def match_regular_digits(font, regular):
    """Bold 숫자의 칸 폭을 Regular와 같게 (글자를 가로로 그만큼 좁힌다).
    Regular↔Bold를 바꿔도 숫자 위치가 밀리지 않는다."""
    hmtx = font["hmtx"]

    def fn(n, x0, x1):
        adv = regular["hmtx"][n][0]
        k = adv / hmtx[n][0]
        return (lambda x: x * k), adv

    _transform_digits(font, fn)


def narrow_digits(font, scale=DIGIT_SCALE):
    """숫자 글자 모양만 bbox 중심 기준으로 좁힌다. 칸 폭은 그대로."""
    hmtx = font["hmtx"]

    def fn(n, x0, x1):
        cx = (x0 + x1) / 2
        return (lambda x: cx + (x - cx) * scale), hmtx[n][0]

    _transform_digits(font, fn)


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


def build_one(src_dir, base, sl, tf, pct, style):
    font = TTFont(os.path.join(src_dir, SOURCES[style]))
    family = base if pct == 100 else f"{base} {pct}"
    set_style(font, family, style)
    if tf:
        bake_tnum(font)
    if style != "Regular":
        match_regular_digits(font, TTFont(os.path.join(src_dir, SOURCES["Regular"])))
    scale_width(font, pct)
    if tf:
        narrow_digits(font)
    if sl:
        set_line_metrics(font, *SL_METRICS)
    return font, family


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pretendard", help="Pretendard-1.3.9 폴더 (public/static/alternative 포함)")
    ap.add_argument("--out", default=os.path.join("dist", "fonts"))
    args = ap.parse_args()
    src_dir = os.path.join(args.pretendard, "public", "static", "alternative")

    for base, folder, sl, tf in FAMILIES:
        outdir = os.path.join(args.out, folder)
        os.makedirs(outdir, exist_ok=True)
        for pct in WIDTHS:
            for style in SOURCES:
                font, family = build_one(src_dir, base, sl, tf, pct, style)
                path = os.path.join(outdir, f"{family} {style}.ttf")
                font.save(path)
                print(path)


if __name__ == "__main__":
    main()
