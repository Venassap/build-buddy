"""A small writer for Excel .xlsx files with Python's own zip module (Build Buddy uses nothing outside the standard
library). Google Sheets and LibreOffice open them too. Reading them is importer.tabs_from_xlsx."""
import re
import zipfile
from xml.sax.saxutils import escape, quoteattr

MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG = "http://schemas.openxmlformats.org/package/2006"
OOX = "application/vnd.openxmlformats-officedocument.spreadsheetml"
HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
CELL_LIMIT = 32000              # Excel's own limit is 32,767 characters


def col(c):
    """"A" for 0, "AB" for 27."""
    out = ""
    c += 1
    while c:
        c, r = divmod(c - 1, 26)
        out = chr(65 + r) + out
    return out


def ref(r, c):
    return f"{col(c)}{r + 1}"


class Sum:
    """A live =SUM() from one cell to another, with the value it comes to (shown before anything recalculates)."""

    def __init__(self, first, last, value):
        self.formula, self.value = f"SUM({ref(*first)}:{ref(*last)})", value


class Sheet:
    def __init__(self, name, widths=(), freeze=0, hidden=False, colour=None):
        self.name = re.sub(r"[\[\]:*?/\\]", " ", name)[:31]
        self.widths, self.freeze, self.hidden, self.colour = list(widths), freeze, hidden, colour
        self.cells, self.heights = {}, {}

    def put(self, r, c, value, **style):
        """style: bold, italic, size, colour, fill ("RRGGBB"), align, valign, wrap, box (thin borders), fmt."""
        self.cells.setdefault(r, {})[c] = (value, tuple(sorted(style.items())))

    def row(self, r, c, values, **style):
        for i, v in enumerate(values):
            self.put(r, c + i, v, **style)


class _Styles:
    """The workbook's styles: each different look once."""

    def __init__(self):
        self.fonts, self.borders, self.formats, self.looks = [], [], [], []
        self.fills = ['<fill><patternFill patternType="none"/></fill>', '<fill><patternFill patternType="gray125"/></fill>']
        self.borders.append("<border><left/><right/><top/><bottom/><diagonal/></border>")
        self.of(())

    @staticmethod
    def _at(things, x):
        if x not in things:
            things.append(x)
        return things.index(x)

    def of(self, style):
        s = dict(style)
        font = self._at(self.fonts, "<font>" + ("<b/>" if s.get("bold") else "") + ("<i/>" if s.get("italic") else "") +
                        f'<sz val="{s.get("size", 11)}"/><color rgb="FF{s.get("colour", "222222")}"/><name val="Calibri"/>'
                        '<family val="2"/></font>')
        fill = self._at(self.fills, f'<fill><patternFill patternType="solid"><fgColor rgb="FF{s["fill"]}"/>'
                                    '<bgColor indexed="64"/></patternFill></fill>') if s.get("fill") else 0
        border = self._at(self.borders, "<border>" + "".join(
            f'<{x} style="thin"><color rgb="FFD0D5DD"/></{x}>' for x in ("left", "right", "top", "bottom")) +
            "<diagonal/></border>") if s.get("box") else 0
        fmt = 164 + self._at(self.formats, s["fmt"]) if s.get("fmt") else 0
        wrap = ' wrapText="1"' if s.get("wrap") else ""
        return self._at(self.looks, f'<xf numFmtId="{fmt}" fontId="{font}" fillId="{fill}" borderId="{border}" xfId="0" '
                                    'applyFont="1" applyFill="1" applyBorder="1" applyNumberFormat="1" applyAlignment="1">'
                                    f'<alignment horizontal="{s.get("align", "general")}" '
                                    f'vertical="{s.get("valign", "center")}"{wrap}/></xf>')

    def xml(self):
        def part(tag, things):
            return f'<{tag} count="{len(things)}">' + "".join(things) + f"</{tag}>" if things else ""
        fmts = [f'<numFmt numFmtId="{164 + i}" formatCode={quoteattr(f)}/>' for i, f in enumerate(self.formats)]
        return (HEAD + f'<styleSheet xmlns="{MAIN}">' + part("numFmts", fmts) + part("fonts", self.fonts) +
                part("fills", self.fills) + part("borders", self.borders) +
                '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>' +
                part("cellXfs", self.looks) +
                '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')


def _cell(r, c, value, look):
    at = f'<c r="{ref(r, c)}" s="{look}"'
    if isinstance(value, Sum):
        return f"{at}><f>{value.formula}</f><v>{value.value}</v></c>"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"{at}><v>{value}</v></c>"
    if value is None or value == "":
        return at + "/>"
    s = re.sub("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", str(value))[:CELL_LIMIT]
    return f'{at} t="inlineStr"><is><t xml:space="preserve">{escape(s)}</t></is></c>'   # always text, never a formula


def _sheet(sh, styles, first):
    selected = ' tabSelected="1"' if first else ""
    out = [HEAD, f'<worksheet xmlns="{MAIN}"><sheetPr>', f'<tabColor rgb="FF{sh.colour}"/>' if sh.colour else "",
           '<pageSetUpPr fitToPage="1"/></sheetPr>',
           f'<sheetViews><sheetView showGridLines="0"{selected} workbookViewId="0">']
    if sh.freeze:
        out.append(f'<pane ySplit="{sh.freeze}" topLeftCell="A{sh.freeze + 1}" activePane="bottomLeft" state="frozen"/>')
    out.append('</sheetView></sheetViews><sheetFormatPr defaultRowHeight="15"/>')
    if sh.widths:
        out.append("<cols>" + "".join(f'<col min="{i}" max="{i}" width="{w}" customWidth="1"/>'
                                      for i, w in enumerate(sh.widths, 1)) + "</cols>")
    out.append("<sheetData>")
    for r in sorted(sh.cells):
        high = f' ht="{sh.heights[r]}" customHeight="1"' if r in sh.heights else ""
        out.append(f'<row r="{r + 1}"{high}>' + "".join(_cell(r, c, v, styles.of(st))
                                                       for c, (v, st) in sorted(sh.cells[r].items())) + "</row>")
    out.append('</sheetData><pageMargins left="0.4" right="0.4" top="0.5" bottom="0.5" header="0.3" footer="0.3"/>'
               '<pageSetup orientation="landscape" fitToWidth="1" fitToHeight="0"/></worksheet>')
    return "".join(out)


def save(path, sheets):
    styles = _Styles()
    bodies = [_sheet(s, styles, i == 0) for i, s in enumerate(sheets)]
    parts = {"[Content_Types].xml":
             f'<Types xmlns="{PKG}/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/>'
             f'<Override PartName="/xl/workbook.xml" ContentType="{OOX}.sheet.main+xml"/>'
             f'<Override PartName="/xl/styles.xml" ContentType="{OOX}.styles+xml"/>' +
             "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="{OOX}.worksheet+xml"/>'
                     for i in range(1, len(sheets) + 1)) + "</Types>",
             "_rels/.rels": f'<Relationships xmlns="{PKG}/relationships"><Relationship Id="rId1" '
                            f'Type="{REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>'}
    rows = []
    for i, s in enumerate(sheets, 1):
        state = ' state="hidden"' if s.hidden else ""
        rows.append(f'<sheet name={quoteattr(s.name)} sheetId="{i}"{state} r:id="rId{i}"/>')
    parts["xl/workbook.xml"] = (f'<workbook xmlns="{MAIN}" xmlns:r="{REL}"><sheets>' + "".join(rows) +
                                '</sheets><calcPr fullCalcOnLoad="1"/></workbook>')
    parts["xl/_rels/workbook.xml.rels"] = (
        f'<Relationships xmlns="{PKG}/relationships">' +
        "".join(f'<Relationship Id="rId{i}" Type="{REL}/worksheet" Target="worksheets/sheet{i}.xml"/>'
                for i in range(1, len(sheets) + 1)) +
        f'<Relationship Id="rId{len(sheets) + 1}" Type="{REL}/styles" Target="styles.xml"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, text in parts.items():
            z.writestr(name, HEAD + text)
        z.writestr("xl/styles.xml", styles.xml())
        for i, body in enumerate(bodies, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", body)
