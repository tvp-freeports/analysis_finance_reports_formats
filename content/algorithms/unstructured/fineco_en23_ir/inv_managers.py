"""FINECO-EN23@IR p155: one row per sub-fund, and the manager in a column.

The `Date of Commencement` table lists thirty-five sub-funds with their launch date and their
manager, and the same manager comes back on many rows: the `pdf_extract` discovers the columns
(`get_table_coordinates`), and the reading only says **which** of the three are needed.

Why the `pdf_extract` is Python: the FAM Series reports insert a `Previous Name` column between
the sub-fund and the date, which would push the manager from the third column to the fourth. That
column is removed by its abscissa — from its own heading to the next one — measured on each page,
so that every document of the format yields the same three columns to the native filter.

The remainder is not decided here (`inv_managers_partial`): the table names only the sub-funds a
delegate holds, and what is left belongs to the management company, which is on another page —
`managment_company` closes the count with `inv_managers_closing`, which reads what this page has
already taken.
"""

from freeports.utils.pdf_extract import (
    PdfLineSelection,
    pdflines_from_pagedict,
    get_table_coordinates,
)
from freeports.standard_funcs.deserialize import (
    DeserializerFundStandard,
    DeserializerInvestmentsManagerStandard,
)
from freeports.core import PdfBlock
from enum import Enum, auto


class BlockType(Enum):
    """`INV_MAN` is a cell of the sub-fund table; `MANCO` is no longer produced by any reader."""
    MANCO = auto()
    INV_MAN = auto()


# The FAM Series reports add a `Previous Name` column between the sub-fund and the date, which would
# push the manager from column 2 to column 3. It is left out by its abscissa — from its own heading
# to the next one — so the table keeps the three columns the filter reads.
heading_font = PdfLineSelection(font="timesnewromanbold", font_size=(9.9, 10.1))


def pdf_filter(page):
    """The cells of the `Date of Commencement` table, each with its row and column.

    When the report adds the `Previous Name` column, its lines are dropped, so that the manager stays
    in the same column across every document of the format.
    """
    lines = pdflines_from_pagedict(page)
    s = (
        PdfLineSelection(font="timesnewroman", font_size=(9.9, 10.1))
        & PdfLineSelection.area_from_bounds(
            x0=0.0,
            y0=heading_font & PdfLineSelection.text("Date of Commencement"),
            x1=1e6,
            y1=520.0,
        )
    ).select(lines)
    previous_name = (heading_font & PdfLineSelection.text("^Previous Name")).select(
        lines
    )
    if previous_name:
        left = previous_name[0].bbox[0] - 1.0
        right = (
            min(
                line.bbox[0]
                for line in (
                    heading_font & PdfLineSelection.text("^Date of Commencement")
                ).select(lines)
            )
            - 1.0
        )
        s = [line for line in s if not left <= line.bbox[0] < right]
    coord = get_table_coordinates(s)
    blks = [
        PdfBlock(
            BlockType.INV_MAN.name, {"table-row": cs[0], "table-col": cs[1]}, line.text
        )
        for cs, line in zip(coord, s)
    ]
    return blks


# The `text_filter` lives in the `semistructured` level: one row per sub-fund, the sub-fund in
# column 0 and the manager in column 2, and `inv_managers_partial` because the count is closed by
# the management company's page.
deserialize = DeserializerInvestmentsManagerStandard()

deserialize_fund = DeserializerFundStandard()
