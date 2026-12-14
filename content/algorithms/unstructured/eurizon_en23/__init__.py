"""EURIZON-EN23: holdings, investment managers, mergers and renamings, ESG indicators.

The format is a package because each of its author-written readers answers a different quirk of
this report, and none of them is something a cell of the `structured` level can say:

* `investments` — the holdings table has no fixed column grid: the column bands are computed on
  each page from the cells themselves and widened until they cover the whole strip;
* `investment_managers` — the managers section runs over several pages, and the role of each line
  (manager, sub-funds it manages, address or tenure note) is carried only by its font;
* `merging` — the merger tables have two name columns that wrap independently of each other, and a
  table may continue on the next page without repeating the sentence that dates it;
* `esg_indicators` — the sub-fund is named on one page of the SFDR annex and its indicators sit on
  the next, joined through the page number printed in a footer that alternates sides.

This module holds only the classification of the managers pages and the map of the pipelines.
"""

from freeports.core import Pipeline, PdfBlock
from freeports.interfaces.pdf_blks import ResultStandardExtraction
from freeports.utils.pdf_extract import PdfLineSelection, pdflines_from_pagedict
from . import investments
from . import investment_managers
from . import merging
from . import esg_indicators as esg


def compute_page_class(classification):
    """The pages between the start and the end of the managers section, classed `inv_managers`.

    Only the first page of the section (`inv_managers_begin`) and the last (`inv_managers_end`)
    carry a heading that identifies them; the pages in between carry nothing a page-by-page
    classifier could recognise, so they are filled in here, where the whole document's
    classification is visible at once. A section that starts and ends on the same page
    (`inv_managers_total`) becomes a start, because the start page is the one that reads the
    section from its heading down.
    """
    inv_managers = False
    for i, val in enumerate(classification):
        if val == "inv_managers_total":
            classification[i] = "inv_managers_begin"
        elif inv_managers and val is None:
            classification[i] = "inv_managers"
        elif val == "inv_managers_begin":
            inv_managers = True
        elif val == "inv_managers_end":
            inv_managers = False

    return classification


def pdf_extract_page_classify(page):
    """The class of a page of `ORGANISATION OF THE FUND`, from which of its two subheadings it carries.

    `INVESTMENT MANAGERS` opens the managers section and `INDEPENDENT AUDITOR OF THE …` closes it.
    Both on the page make `inv_managers_total`, the first alone `inv_managers_begin`, the second
    alone `inv_managers_end`. The class depends on which subheading is **missing** as well as on
    which is present, and the classification table can only list what a page must carry; a page
    outside that chapter gets no class.
    """
    lines = pdflines_from_pagedict(page)
    organization = PdfLineSelection(
        font="frutiger-black", text="ORGANISATION OF THE FUND"
    ).select(lines)
    inv_man = PdfLineSelection(
        font="frutiger-lightitalic", text="INVESTMENT MANAGERS"
    ).select(lines)
    auditor = PdfLineSelection(
        font="frutiger-lightitalic", text="INDEPENDENT AUDITOR OF THE"
    ).select(lines)
    page_type = None
    if organization:
        if auditor and inv_man:
            page_type = "inv_managers_total"
        elif inv_man:
            page_type = "inv_managers_begin"
        elif auditor:
            page_type = "inv_managers_end"

    return [
        PdfBlock(ResultStandardExtraction.PAGE_CLASS.name, {"page_type": page_type}, "")
    ]


pipelines = {
    "": Pipeline(pdf_extract=pdf_extract_page_classify),
    # Only `pdf_extract`: the column positions, the flags and the deserializer stay in the
    # structured CSVs, which is where every other format of this repository keeps them. The
    # `partial_pipes.csv` row switches the structured `pdf_extract` off so the two do not stack.
    "investments": Pipeline(
        pdf_extract=(
            investments.pdf_extract,
            investments.pdf_extract_fund,
            investments.pdf_extract_currency,
        )
    ),
    "inv_managers_begin": Pipeline(
        pdf_extract=investment_managers.pdf_extract_inv_managers_begin
    ),
    "inv_managers": Pipeline(pdf_extract=investment_managers.pdf_extract_inv_managers),
    "inv_managers_end": Pipeline(
        pdf_extract=investment_managers.pdf_extract_inv_managers_end
    ),
    "merges": Pipeline(
        merging.pdf_extract,
        (merging.text_filter, merging.text_filter_last_date),
        (merging.deserialize, merging.deserialize_last_date),
    ),
    # The format draws its check boxes in the `funddsymbol` font, where the empty box is the letter
    # `U` and the ticked one is `C`: this is the case for which the list of marks is a parameter
    # and not a criterion. The engine's default list already knows them, so there is nothing to
    # declare here.
    "esg_fund": Pipeline(
        esg.pdf_extract_fund, esg.text_filter_fund, esg.deserialize_fund
    ),
    "esg_indicators": Pipeline(esg.pdf_extract, esg.text_filter, esg.deserialize),
    # "merging":Pipeline(merging.pdf_extract,merging.text_filter,merging.deserialize),
    # "merging_end":Pipeline(merging.pdf_extract_end,merging.text_filter,merging.deserialize),
    "renaming": Pipeline(
        merging.pdf_extract_renaming, merging.text_filter_renaming, merging.deserialize
    ),
}
