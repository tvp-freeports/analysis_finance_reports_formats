"""FINECO-EN23@IR: the management company, from the `Directors and Other Information` page.

Why the `pdf_extract` is Python: the page is a column of bold section headings down the left
margin with each section's text beside it, and the management company's section (`Manager`) ends
at whichever heading comes next — `Investment Manager & Investment Advisor` in the FAM Series
reports, `Distributor` in the FAM Evolution ones. Its lower bound is therefore read from the
layout, as the first heading below `Manager`, rather than from a heading known in advance.
"""

from freeports.standard_funcs.pdf_extract import PdfExtractManagmentCompanyStandard
from freeports.utils.pdf_extract import PdfLineSelection, pdflines_from_pagedict
from freeports.standard_funcs.deserialize import (
    DeserializerInvestmentsManagerStandard,
    DeserializerManagmentCompanyStandard,
)

from enum import Enum, auto


class BlockType(Enum):
    """No reader produces it any longer; it stays as the module's declared block type."""
    INV_MAN = auto()


# "Directors and Other Information" is a column of bold section headings down the left margin, with
# each section's text beside it.  The management company is the one headed "Manager", and it runs
# down to whatever heading comes next: "Investment Manager & Investment Advisor" in the FAM Series
# reports, but "Distributor" in the FAM Evolution ones, which name no investment manager at all.
# So the end of the section is read from the layout rather than from a heading known in advance.
section_headings = PdfLineSelection(
    font="timesnewromanbold", area=(0.0, 0.0, 200.0, 1e6)
)
manager_heading = PdfLineSelection(font="timesnewromanbold", text="^Manager")


def pdf_filter(page):
    """The management company: the text beside the `Manager` heading, down to the next heading.

    A page without that heading, or without any heading below it, gives no block.
    """
    lines = pdflines_from_pagedict(page)
    manager = manager_heading.select(lines)
    if not manager:
        return []
    t = min(line.bbox[1] for line in manager)
    below = [
        line.bbox[1] for line in section_headings.select(lines) if line.bbox[1] > t
    ]
    if not below:
        return []
    std_pdf_filter = PdfExtractManagmentCompanyStandard(
        PdfLineSelection(font="timesnewroman", area=(0.0, t - 10.0, 1e6, min(below)))
    )
    return std_pdf_filter(page)


# The `text_filter` lives in the `semistructured` level: the management company with **all** the
# sub-funds of the document, and the remainder of those nobody took. This page closes the count
# because it is the last one: the table on p155 has already written its rows, and
# `inv_managers_closing` reads which sub-funds it took. `include_assigned_funds` brings them among
# the document's sub-funds even when no investment names them, or their rows in `funds.csv` would
# be left without a management company.
deserialize = DeserializerManagmentCompanyStandard()

deserialize_inv_manager = DeserializerInvestmentsManagerStandard()
