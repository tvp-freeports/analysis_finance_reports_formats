"""EURIZON-EN23: the sustainability indicators of the SFDR annex.

Why this is Python: the annex names its product on one page (`Product name: …`) and prints the
indicator table on the next one, so the two have to be joined across pages. The join goes through
the **page number printed in the footer**: `esg_fund` deposits the product name under a key built
from that number, and `esg_indicators` asks for the key of the page before its own. Reading that
number is itself geometry the engine does not offer as a cell: the report is laid out like a book,
so the number sits bottom-left on one page and bottom-right on the next, and the selection is the
union of two areas.

The indicator table is built by hand as well: its columns are found on each page, the key is
the second of them and the value the last.
"""

from freeports.utils.pdf_extract import (
    PdfLineSelection,
    pdflines_from_pagedict,
)
from freeports.core import PdfBlock, TextBlock, Promise
from freeports.interfaces.pdf_blks import OnePdfBlockType
from freeports.interfaces.text_blks import OneTextBlockType
from freeports.utils.text_filter import (
    investment_fund_filter_data,
)
from freeports.utils.text_filter import MatchFund
from freeports.utils.pdf_extract import (
    Collapse,
    get_table_coordinates,
    TablePosAlgorithm,
)
from freeports.output import (
    FundEsgIndicator,
)


def get_page(lines):
    """The page number printed in the footer, bottom-left or bottom-right depending on the page.

    The lowest line of the two footer corners is taken: the footer also carries other text, and the
    number is the one at the very bottom.
    """
    return int(
        sorted(
            (
                PdfLineSelection.area(0.0, 780.0, 150, 1e6)
                | PdfLineSelection.area(450, 780.0, 1e6, 1e6)
            ).select(lines),
            key=lambda line: line.bbox[1],
        )[-1].text
    )


# def pdf_extract_sfdr_page_(page):
#     lines=pdflines_from_pagedict(page)
#     page=get_page(lines)


def pdf_extract(page):
    """The indicator table, as one block carrying an `indicator → value` map and the page number.

    The table runs from the question ending in `perform?` to the one comparing it with the previous
    period (`compared`), or to the sentence on promoted characteristics when the comparison is absent.
    Its heading row is skipped; the key is the second column and the value the last. A page without
    the table gives no block.
    """
    lines = pdflines_from_pagedict(page)
    page = get_page(lines)
    table = (
        PdfLineSelection.area_from_bounds(
            110,
            PdfLineSelection(font="arial-boldmt", text="perform?"),
            1e6,
            PdfLineSelection(font="arial-boldmt", text="compared")
            | PdfLineSelection.text("The fund also promoted"),
        )
    ).select(lines)
    if len(table) == 0:
        return []
    rows, cols = zip(
        *get_table_coordinates(
            table,
            algorithm_flags=TablePosAlgorithm.USE_RULER_AREA,
            col_tolerance=0,
            row_tolerance=0,
            collapse=Collapse(),
        )
    )
    ex_cols = sorted(set(cols))
    ex_rows = sorted(set(rows))[1:]
    k_col = ex_cols[1]
    v_col = ex_cols[-1]
    m = {}
    for r in ex_rows:
        key = " ".join(
            (
                ll.text
                for ll, row, col in zip(table, rows, cols)
                if row == r and col == k_col
            )
        )
        value = " ".join(
            (
                ll.text
                for ll, row, col in zip(table, rows, cols)
                if row == r and col == v_col
            )
        )
        m[key] = value
    return [
        PdfBlock(
            OnePdfBlockType.RELEVANT_BLOCK.name, {"page": page, "indicators": m}, ""
        )
    ]


def text_filter(pdf_blks, _):
    """One block per indicator, each keeping the page number the sub-fund is found by."""
    if len(pdf_blks) == 0:
        return []
    blk = next(iter(pdf_blks))
    m = blk.metadata
    return [
        TextBlock(
            OneTextBlockType.RELEVANT_BLOCK.name,
            {"page": m["page"], "key": k, "value": v},
            blk,
        )
        for k, v in m["indicators"].items()
    ]


def deserialize(txt_blk):
    """The indicator, its sub-fund promised by the annex page just before this one."""
    m = txt_blk.metadata
    prev_page = m["page"] - 1
    return FundEsgIndicator(
        fund=Promise(f"esg-fund-page-{prev_page}"), name=m["key"], value=m["value"]
    )


def pdf_extract_fund(page):
    """The product name, from `Product name` down to the legal entity identifier, with the page."""
    lines = pdflines_from_pagedict(page)
    page = get_page(lines)
    fund_blks = (
        PdfLineSelection.text("Product name")
        | PdfLineSelection.area_from_bounds(
            0.0,
            PdfLineSelection.text("Product name"),
            1e6,
            PdfLineSelection.text("Legal entity identifier"),
        )
    ).select(lines)
    fund = "".join(map(lambda sb: sb.text, sorted(fund_blks, key=lambda b: b.bbox[1])))
    return [PdfBlock(OnePdfBlockType.RELEVANT_BLOCK.name, {"page": page}, fund)]


@investment_fund_filter_data
def text_filter_fund(pdf_blks, investment_funds):
    """The annex's sub-fund, kept only when it is one of the sub-funds the holdings name."""
    blk = next(iter(pdf_blks))
    fund_name = blk.content.replace("Product name: ", "")
    fund = MatchFund(name=fund_name)
    if fund in investment_funds:
        return [
            TextBlock.from_content(
                OneTextBlockType.RELEVANT_BLOCK.name, blk.metadata, fund_name
            )
        ]
    else:
        return []


def deserialize_fund(txt_blk):
    """The sub-fund, deposited under the page-numbered key the next page will ask for."""
    page = txt_blk.metadata["page"]
    return {f"esg-fund-page-{page}": txt_blk.content}
