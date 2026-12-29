"""Create Hadasim.ttf: Hadasim CLM Bold with the two marks of a voiced sheva.

The original (Culmus 0.133, HadasimCLM-Bold.ttf) has empty glyphs for U+0592 and
U+05AF, which this siddur uses above a letter with a voiced sheva. Their outlines
come from Taamey David CLM (face2.ttf). Both fonts are by Yoram Gnat, GPL-2 with a
font exception, and this modified version keeps the same terms.

Usage: python3 fonts/hadasim.py HadasimCLM-Bold.ttf   (requires fonttools)
"""
import sys
from pathlib import Path
from fontTools.otlLib import builder
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

here = Path(__file__).parent
font, donor = TTFont(sys.argv[1]), TTFont(here / 'face2.ttf')
names, glyf = font.getBestCmap(), font['glyf']
SCALE, BOTTOM = .8, 1235   # units of 2048 per em; letters are about 1170 high

marks = {}
for code in (0x592, 0x5AF):
    name, source = names[code], donor.getBestCmap()[code]
    shape = donor['glyf'][source]
    middle = (shape.xMin + shape.xMax) / 2
    pen = TTGlyphPen(None)
    donor.getGlyphSet()[source].draw(
        TransformPen(pen, (SCALE, 0, 0, SCALE, -middle * SCALE, BOTTOM - shape.yMin * SCALE)))
    glyf[name] = pen.glyph()
    glyf[name].recalcBounds(glyf)
    font['hmtx'][name] = (0, glyf[name].xMin)
    marks[name] = (0, builder.buildAnchor(0, BOTTOM))

# The original also replaces every cantillation mark with an empty glyph.
for lookup in font['GSUB'].table.LookupList.Lookup:
    for table in lookup.SubTable:
        if table.LookupType == 1:
            for name in marks:
                if table.mapping.get(name) == 'empty':
                    del table.mapping[name]

gpos = font['GPOS'].table
letters = set()
for lookup in gpos.LookupList.Lookup:
    for table in lookup.SubTable:
        table = getattr(table, 'ExtSubTable', table)
        if table.LookupType == 4:
            letters.update(table.BaseCoverage.glyphs)
bases = {}
for name in letters:
    shape = glyf[name]
    if not shape.numberOfContours:
        continue
    x = (shape.xMin + shape.xMax) // 2
    if name.startswith('lamed'):   # beside the ascender, not above it
        x = shape.xMin + (shape.xMax - shape.xMin) * 7 // 8
    bases[name] = {0: builder.buildAnchor(x, BOTTOM)}
lookup = builder.buildLookup(
    [builder.buildMarkBasePosSubtable(marks, bases, font.getReverseGlyphMap())], flags=1)
gpos.LookupList.Lookup.append(lookup)
gpos.LookupList.LookupCount = len(gpos.LookupList.Lookup)
for record in gpos.FeatureList.FeatureRecord:
    if record.FeatureTag == 'mark':
        record.Feature.LookupListIndex.append(gpos.LookupList.LookupCount - 1)
        record.Feature.LookupCount = len(record.Feature.LookupListIndex)
for record in font['name'].names:
    if record.nameID in (1, 4):
        record.string = record.toUnicode().replace('Hadasim CLM', 'Hadasim CLM Siddur')
    if record.nameID == 0:
        record.string = 'Modified in 2026: added U+0592 and U+05AF.\n' + record.toUnicode()
font.save(here / 'Hadasim.ttf')
