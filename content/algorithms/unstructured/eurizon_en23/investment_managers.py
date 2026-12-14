"""EURIZON-EN23: the investment managers section (`INVESTMENT MANAGERS`).

Why this is Python: the section is spread over several pages, and each page needs its own bounds —
from the `INVESTMENT MANAGERS` subheading down on the first page, the whole page in the middle,
from the top down to the auditor's subheading on the last, and both bounds when the section fits
on one page. On every page the **role of a line is carried only by its font**, all at the same
size: the manager's name in Frutiger Black, the sub-funds it manages in light italic, its address
and tenure notes in light roman. The three are merged back in reading order, because what ties a
manager to its sub-funds is that they are adjacent.

The `text_filter` that reads these blocks is native (`semistructured` level).
"""

from freeports.utils.pdf_extract import pdflines_from_pagedict, PdfLineSelection
from freeports.core import PdfBlock
from freeports.standard_funcs.deserialize import (
    DeserializerFundStandard,
    DeserializerInvestmentsManagerStandard,
)


import logging
from enum import Enum, auto

logger = logging.getLogger(__name__)


class TipiBlocco(Enum):
    """The block types of the section, decided by the font of the line.

    `INV` is a manager's name, `SUB` the statement of the sub-funds it manages, `NOTE` its address
    or a tenure note. `MAN` and `ALT_INV` are no longer produced by any reader.
    """

    INV = auto()
    MAN = auto()
    SUB = auto()
    ALT_INV = auto()
    NOTE = auto()


def _blocks(lines, managers, funds, notes=None):
    """The blocks in the order the page writes them: name, secondary lines, specification.

    The selections are merged and re-sorted by ordinate because what binds a manager to its
    sub-funds is adjacency: keeping all the names first and all the specifications after, as the
    earlier hand-written reading did, the link would be rebuilt from the **position** in the two
    lists, which is right as long as the two lists have the same length and wrong as soon as one
    entry does not carry its parenthesis.

    `notes` is the light roman, that is the address and the tenure qualification. They are lines
    the reader must not mistake for names, and they are carried because one of them says the
    manager is **no longer in charge** (p10: `(until 10th of May 2023)`).
    """
    selected = [(line, TipiBlocco.INV.name) for line in managers.select(lines)]
    selected += [(line, TipiBlocco.SUB.name) for line in funds.select(lines)]
    if notes is not None:
        selected += [(line, TipiBlocco.NOTE.name) for line in notes.select(lines)]
    selected.sort(key=lambda pair: pair[0].bbox[1])
    return [PdfBlock(type_block, {}, line.text) for line, type_block in selected]


def pdf_extract_inv_managers_begin(page):
    """The first page of the section: from the `INVESTMENT MANAGERS` subheading down.

    When the section also ends on this page, the reading stops at the auditor's subheading.
    """

    lines = pdflines_from_pagedict(page)
    condition_text = PdfLineSelection(
        text="INVESTMENT MANAGERS", font="frutiger-lightitalic"
    )
    end = PdfLineSelection(
        text="INDEPENDENT AUDITOR OF THE INVESTMENT FUND AND OF THE MANAGEMENT COMPANY",
        font="frutiger-lightitalic",
    ).select(lines)
    btm = 1e6
    if end:
        btm = end[0].bbox[1]
    bold_text = PdfLineSelection(
        font="frutiger-black", font_size=(8.98, 8.99)
    ) & PdfLineSelection.area_from_bounds(x0=0, y0=condition_text, x1=1e6, y1=btm)
    fund_text = PdfLineSelection(
        font="frutiger-lightitalic", font_size=(8.98, 8.99)
    ) & PdfLineSelection.area_from_bounds(x0=0, y0=condition_text, x1=1e6, y1=btm)
    note_text = PdfLineSelection(
        font="frutiger-light", font_size=(8.98, 8.99)
    ) & PdfLineSelection.area_from_bounds(x0=0, y0=condition_text, x1=1e6, y1=btm)

    return _blocks(lines, bold_text, fund_text, note_text)


# def pdf_extract_inv_managers_begin_alt(lines):
#     condition_text = PdfLineSelection(
#         text="INVESTMENT MANAGERS", font="frutiger-lightitalic"
#     )

#     bold_text = PdfLineSelection(
#         font="frutiger-black", font_size=(8.98, 8.99)
#     ) & PdfLineSelection.area_from_bounds(x0=0, y0=condition_text, x1=1e6, y1=1e6)

#     funds = ((
#         PdfLineSelection.area_from_bounds(
#             x0=0.0,y0=PdfLineSelection.text("This function has been delegated by"),x1=1e6,y1=1e6
#         ) / PdfLineSelection.area_from_movewindow(
#             bold_text & PdfLineSelection.area_from_bounds(
#                 x0=0.0,
#                 y0=PdfLineSelection.text("This function has been delegated by"),
#                 x1=1e6,
#                 y1=1e6
#             ),(-0.1,0.0),1.0,4.0
#         )
#     ) & PdfLineSelection.font_size(8.9,9.0)).select(lines)

#     return [

#     ]


def pdf_extract_inv_managers(page):
    """A page in the middle of the section: all of its lines in the three body fonts."""

    lines = pdflines_from_pagedict(page)

    bold_text = PdfLineSelection(font="frutiger-black", font_size=(8.98, 8.99))
    fund_text = PdfLineSelection(font="frutiger-lightitalic", font_size=(8.98, 8.99))
    note_text = PdfLineSelection(font="frutiger-light", font_size=(8.98, 8.99))

    return _blocks(lines, bold_text, fund_text, note_text)


def pdf_extract_inv_managers_end(page):
    """The last page of the section: from the top down to the auditor's subheading."""

    lines = pdflines_from_pagedict(page)
    condition_text = PdfLineSelection(
        text="INDEPENDENT AUDITOR OF THE INVESTMENT FUND AND OF THE MANAGEMENT COMPANY",
        font="frutiger-lightitalic",
    )

    bold_text = PdfLineSelection(
        font="frutiger-black", font_size=(8.98, 8.99)
    ) & PdfLineSelection.area_from_bounds(x0=0, y0=0, x1=1e6, y1=condition_text)
    fund_text = PdfLineSelection(
        font="frutiger-lightitalic", font_size=(8.98, 8.99)
    ) & PdfLineSelection.area_from_bounds(x0=0, y0=0, x1=1e6, y1=condition_text)
    note_text = PdfLineSelection(
        font="frutiger-light", font_size=(8.98, 8.99)
    ) & PdfLineSelection.area_from_bounds(x0=0, y0=0, x1=1e6, y1=condition_text)

    return _blocks(lines, bold_text, fund_text, note_text)


# The management company is all configuration: the band between the two headings and the trimming
# of the name live in `args/pdf_extract.yaml` and `args/text_filter.yaml`.

# The three managers' `text_filter`s live in the `semistructured` level. The specification sits
# **below** the name and is recognised by the block type, not by the parenthesis; the markers are
# tried in order, so the plural first. The first parenthesis on p9 carries none of them — it says
# *when* Eurizon Capital S.A. took over, not *what* it manages — and that is why that manager is
# left **with no declared sub-funds**, that is the one the remainder goes to.
#
# `retired` drops the outgoing manager: p10 writes `Eurizon Capital Asia Limited` and below it
# `(until 10th of May 2023)`, and its parenthesis claims `Eurizon Fund - Equity China A` and
# `Eurizon Fund - Asian Equity Opportunities`; p9 says of the same two sub-funds that they *are
# managed by Eurizon Capital S.A. as from 10 May 2023*. What is extracted is whoever is in charge
# at the closing date, as for the management company: the outgoing statement does not come out,
# and its two sub-funds go back to the remainder.
#
# p9 is the only page that closes the count, and the schedule processes it **last**: rows build
# up within a step and the flag closes it *after* including them, so `inv_managers_end` and
# `inv_managers` are in the step before and `inv_managers_begin` alone in the step after. This is
# not a whim: the manager that takes the remainder is declared there, and the remainder is known
# only once every other page has claimed its own.
deserialize_inv_managers = DeserializerInvestmentsManagerStandard()

deserialize_fund = DeserializerFundStandard()
