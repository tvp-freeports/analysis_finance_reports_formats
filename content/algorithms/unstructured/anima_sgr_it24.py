"""ANIMA_SGR-IT24: the fund mergers.

Why the mergers are Python: the merger is announced by a two-column table under the heading
`…FONDO OGGETTO DI…`, the absorbed fund on the left and the absorbing one on the right, each name
broken over several lines and repeated across the table's rows; the two names are rebuilt from the
distinct lines of each column. The date is not in the table but in the paragraph around
`di fusione`, read from a window moved from that phrase, where it follows `con efficacia a far
data dal`.

The periodic disclosure of this format sometimes answers the question on the indicators **with
prose only**: p1726 writes four lines of discourse and no measure, and the right reading is to
extract nothing, because an indicator without a number does not exist. That is not a branch of the
ESG reader but its general rule applied, which is why the pipeline is the same one that would read
a list of percentages.
"""

from freeports.core import PdfBlock, TextBlock

from freeports.interfaces.pdf_blks import OnePdfBlockType
from freeports.interfaces.text_blks import OneTextBlockType
from freeports.utils.text_filter import MatchFund
from freeports.utils.deserialize import to_date_with_it_month
from freeports.utils.pdf_extract import (
    PdfLineSelection,
    pdflines_from_pagedict,
    get_table_coordinates,
)
from freeports.core import Pipeline
from freeports.output import Fund, FundMerge
import re


h_font_selection = (
    PdfLineSelection.font("Lato,Bold")
    | PdfLineSelection.font("TrebuchetMS-Bold")
    | PdfLineSelection.font("Open Sans,Bold")
)
header_sets = [
    PdfLineSelection.text("Titoli") & h_font_selection,
    PdfLineSelection.text("Divisa") & h_font_selection,
]

s_font_selection = (
    PdfLineSelection.font("Lato")
    | PdfLineSelection.font("Open Sans")
    | PdfLineSelection.font("Lato-Regular")
)

manco_set = PdfLineSelection.text("di Gestione del Risparmio") & s_font_selection

subfund_set = (
    PdfLineSelection.area_from_bounds(x0=manco_set, y1=header_sets[0], x1=1e6, y0=0.0)
    & s_font_selection
)


currency_font = (
    PdfLineSelection.font("Lato,Bold")
    | PdfLineSelection.font("TrebuchetMS-Bold")
    | PdfLineSelection.font("Open Sans,Bold")
)

currency_set = (
    PdfLineSelection(text="Controvalore in ")
    & currency_font - PdfLineSelection(text="in $")
) | (
    PdfLineSelection.area_from_movewindow(
        PdfLineSelection(text="Controvalore in ") & currency_font,
        vec=(0.0, 1.0),
        width_mult=1.2,
        height_mult=1.2,
    )
    & currency_font
)

b_font_selection = (
    PdfLineSelection.font("Lato")
    | PdfLineSelection.font("TrebuchetMS")
    | PdfLineSelection.font("Open Sans")
)

# The listing is closed below as well as above. The section that follows it — the fund's
# "Ripartizione degli strumenti finanziari" summary — is set in the same font at the same size, so
# only its position tells the two apart; left unbounded, its much finer column grid is tabularised
# together with the holdings and pushes every field of every holding out of the column the format
# reads.
body_set = (
    PdfLineSelection.area_from_bounds(
        x0=0.0,
        x1=1e6,
        y0=PdfLineSelection(text="Elenco analitico", font_size=(11, 13))
        & b_font_selection,
        y1=PdfLineSelection(
            text="Ripartizione degli strumenti finanziari", font_size=(11, 13)
        )
        & b_font_selection,
    )
    & PdfLineSelection.font_size(6.8, 7.2)
    & b_font_selection
)


def pdf_extract_merges(page):
    """The merger table under `…FONDO OGGETTO DI…`, with the paragraph that dates it.

    The old name is the first column and the new one the second, each rebuilt from its distinct
    lines; the block's content is the text around `di fusione`.
    """
    lines = pdflines_from_pagedict(page)
    top = PdfLineSelection.area_from_bounds(
        x0=0.0, y0=PdfLineSelection.text("ONDO OGGETTO DI"), x1=1e6, y1=1e6
    )
    table = (
        PdfLineSelection.area_from_bounds(
            x0=0.0,
            y0=PdfLineSelection.text("ONDO OGGETTO DI"),
            x1=1e6,
            y1=top & PdfLineSelection.text("Il Consiglio di Amministrazione"),
        )
        & PdfLineSelection.font("latobolditalic")
    ).select(lines)
    _, cols = zip(*get_table_coordinates(table))
    lines_old_name = []
    lines_current_name = []
    for c, f in zip(cols, table):
        text = f.text.strip()
        if c == 0 and text not in lines_old_name:
            lines_old_name.append(text)
        elif c == 1 and text not in lines_current_name:
            lines_current_name.append(text)
    old_name = " ".join(lines_old_name)
    current_name = " ".join(lines_current_name)
    body = (
        PdfLineSelection.area_from_movewindow(
            PdfLineSelection.text("di fusione"), (-0.5, -1.5), 100.0, 4.0
        )
        & b_font_selection
    ).select(lines)
    return [
        PdfBlock(
            OnePdfBlockType.RELEVANT_BLOCK.name,
            {"old_name": old_name, "current_name": current_name},
            "".join((b.text for b in body)),
        )
    ]


date_regex = re.compile(".+ con efficacia a far data dal ([0-9]+ [a-z]+ [0-9]+)")


def text_filter_merges(pdf_blks, filter_data):
    """The merger, when the absorbing fund is one of the document's, with its effective date."""
    funds = set(
        map(
            lambda x: MatchFund(x.name),
            filter(lambda x: isinstance(x, Fund), filter_data),
        )
    )
    text = pdf_blks[0].content
    md = {**pdf_blks[0].metadata}
    if MatchFund(md["current_name"]) not in funds:
        return []
    m = date_regex.match(text)
    md["date"] = m.group(1)
    return [TextBlock(OneTextBlockType.RELEVANT_BLOCK.name, md, pdf_blks[0])]


def deserialize_merges(txt_blk):
    """The merger, its date written in Italian."""
    md = txt_blk.metadata
    return FundMerge(
        old_name=md["old_name"],
        current_name=md["current_name"],
        date=to_date_with_it_month(md["date"]),
    )


# ----------------------------------------------------------------------------------------------
# The statement of net assets, which spans two pages
# ----------------------------------------------------------------------------------------------
# A hundred and three pairs over five documents, and this format carries the case of **the same
# statement in four type families**. Lato and Lato Bold in the two large documents, Trebuchet in the
# second and the fourth, Open Sans in the third, and the second and the fourth mix them — headers in
# Open Sans or Lato, table in Trebuchet. The font therefore comes in as a **union of variants**, and
# the rest of the recipe does not change by a line.
#
# The sub-fund's name is in the running header at the top right, except in the fourth document,
# where the header is a single line starting with the management company. That document carries
# **a single fund**, though, so the cell `fund: sole_if_absent` answers, and declares it as an
# imposed value.

# The two statements and the management company are **all configuration**: the sub-fund's header,
# the column abscissae and the subtraction of the share classes are explained in the comments of
# `args/pdf_extract.yaml`, and the trimming of the management company's name is the `after` of the
# `manco` algorithm.


# The ESG indicators section is configuration: `section` in the `pdf_extract`. The glossary of the
# European template sits in the left column and, in reading order, interleaves with the body: what
# leaves it out is the body font and the **abscissa**, which is geometry and lives in the cell.

pipelines = {
    # The SFDR mark is a text `X`, and on almost every annex it is **fused into the label's
    # line** (`Si'` / `X No`): that is why the labels are anchored at their end too.
    "merges": Pipeline(pdf_extract_merges, text_filter_merges, deserialize_merges),
}
