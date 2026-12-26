"""Turns text into SVG outlines, so the graphics look the same on every device."""

from functools import cache
from io import BytesIO

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont


class Lettering:
    def __init__(self, path):
        self.path = path

    @cache
    def _font(self, weight):
        font = instantiateVariableFont(TTFont(self.path), {"wght": weight})
        data = BytesIO()
        font.save(data)
        return font, font.getGlyphSet(), hb.Font(hb.Face(data.getvalue()))

    def _shape(self, text, weight):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self._font(weight)[2], buf, {"kern": True, "liga": True})
        return zip(buf.glyph_infos, buf.glyph_positions)

    def width(self, text, size, weight, track=0):
        scale = size / self._font(weight)[0]["head"].unitsPerEm
        return sum(p.x_advance * scale + track for _, p in self._shape(text, weight))

    def text(self, text, x, y, size, weight, fill, track=0):
        font, glyphs, _ = self._font(weight)
        scale = size / font["head"].unitsPerEm
        out = []
        for info, pos in self._shape(text, weight):
            pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
            move = (scale, 0, 0, -scale, x + pos.x_offset * scale, y - pos.y_offset * scale)
            glyphs[font.getGlyphName(info.codepoint)].draw(TransformPen(pen, move))
            out.append(pen.getCommands())
            x += pos.x_advance * scale + track
        return f'<path fill="{fill}" d="{"".join(out)}"/>'
