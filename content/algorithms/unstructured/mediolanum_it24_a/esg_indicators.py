"""MEDIOLANUM-IT24.A: the sustainability-indicator table of the SFDR annex.

Why this is Python: the table has no heading of its own to hang from. Its top is the line `per il`
that sits beside the quarter heading `4° T.` in the section `…stata la prestazione degli
indicatori di sostenibilità`, found through a window moved from that heading, and its left edge is
a fixed abscissa; it ends at `rispetto ai periodi precedenti`. The columns are found on each page,
the key is the first and the value the second. The sub-fund is the page's `Nome del prodotto:`
line, which carries a tail `(… Comparto …), …` that is not part of the name.
"""

from freeports.utils.pdf_extract import (
    pdflines_from_pagedict,
    PdfLineSelection,
    Collapse,
    get_table_coordinates,
    TablePosAlgorithm,
)
from freeports.core import PdfBlock, TextBlock
from freeports.interfaces.pdf_blks import OnePdfBlockType
from freeports.utils.text_filter import MatchFund, investment_fund_filter_data
from freeports.output import FundEsgIndicator
import re


def pdf_extract(page):
    """The indicator table, with the product name.

    The block carries the `indicator → value` map in its metadata and the `Nome del prodotto:` line
    as its content.
    """
    lines = pdflines_from_pagedict(page)
    right_section = PdfLineSelection.area_from_bounds(
        0.0,
        PdfLineSelection.text("stata la prestazione degli indicatori"),
        1e6,
        PdfLineSelection.text("rispetto ai periodi precedenti"),
    )
    table_lines = (
        PdfLineSelection.area_from_bounds(
            130,
            PdfLineSelection.text("per il")
            & right_section
            & PdfLineSelection.area_from_movewindow(
                PdfLineSelection.text("4° T.") & right_section, (1.0, -0.1), 5.0, 6.0
            ),
            1e6,
            PdfLineSelection(text="rispetto ai periodi precedenti"),
        )
        / (
            PdfLineSelection.text("^ $")
            | PdfLineSelection.text("^  $")
            | PdfLineSelection.area(0.0, 780, 1e6, 1e6)
        )
    ).select(lines)
    f = PdfLineSelection.text("Nome del prodotto:").select(lines)
    rows, cols = zip(
        *get_table_coordinates(
            table_lines,
            algorithm_flags=TablePosAlgorithm.USE_RULER_AREA
            | TablePosAlgorithm.BIG_CELL_RULE,
            col_tolerance=0.0,
            row_tolerance=0.0,
            collapse=Collapse(),
        )
    )

    res = []
    for row in sorted(set(rows)):
        key = " ".join(
            (
                table_lines.text
                for r, c, table_lines in zip(rows, cols, table_lines)
                if row == r and c == 0
            )
        ).strip()
        value = " ".join(
            (
                table_lines.text
                for r, c, table_lines in zip(rows, cols, table_lines)
                if row == r and c == 1
            )
        ).strip()
        res.append((key, value))
    return [
        PdfBlock(OnePdfBlockType.RELEVANT_BLOCK.name, {k: v for k, v in res}, f[0].text)
    ]


suffix_regex = re.compile(r" \(.*Comparto.*\),.*")
prefix = "Nome del prodotto: "


@investment_fund_filter_data
def text_filter(pdf_blks, filter_funds):
    """One block per indicator, when the product is one of the sub-funds the holdings name.

    The name loses the prefix `Nome del prodotto:` and the tail `(… Comparto …), …`.
    """
    if len(pdf_blks) == 0:
        return []
    blk = next(iter(pdf_blks))
    fund_name = suffix_regex.sub("", blk.content).removeprefix(prefix)
    fund = MatchFund(name=fund_name)
    if fund in filter_funds:
        return [
            TextBlock.from_content(
                OnePdfBlockType.RELEVANT_BLOCK.name, {"index": k, "fund": fund_name}, v
            )
            for k, v in blk.metadata.items()
        ]
    else:
        return []


def deserialize(txt_blk):
    """The indicator, its sub-fund given by name."""
    return FundEsgIndicator(
        name=txt_blk.metadata["index"],
        value=txt_blk.content,
        fund=txt_blk.metadata["fund"],
    )
