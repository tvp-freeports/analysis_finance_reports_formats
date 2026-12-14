"""MEDIOLANUM-ES24.A: the page classes, the management company and the investment managers.

Why this is Python:

* **the format classifies its own pages**. Its investments class is recognised by the font of a
  column heading that no table names — whatever font the line `n de la cartera` is written in —
  and writing the classes into `page_classify/args.csv` would switch on the default classifier as
  well, so every page would come out classified twice;
* **the investment managers section** starts under its heading at the bottom of the left column
  and continues at the top of the right column down to `Administrador Fiduciario`; inside it a
  manager's name and its sub-fund in brackets alternate line by line, decorated with tenure dates
  (`(desde el …)`, `(hasta el …)`) that are not part of either name.

The statement of net assets is at p18, p26 and p33 — one per sub-fund — and **not** at p16, which
is the `COMBINADO` statement of the whole fund. Statements are extracted per sub-fund, and the
combined one is their sum: extracting it would write a row that matches no sub-fund and that,
read together with the others, counts the assets twice. The two pages are told apart by the line
under the title: `COMBINADO` on the combined one, the sub-fund's name on the others.

The three totals sit **on the label's line** (`TOTAL ACTIVO`, `TOTAL PASIVOS`, `TOTAL PATRIMONIO
NETO`) and the equation balances. The date is written in Spanish — `31 de diciembre de 2024` — and
is read by the engine's `es_month` date cast.
"""

from freeports.core import PdfBlock
from freeports.standard_funcs.pdf_extract import (
    PdfExtractPageClassifyStandard,
    PdfExtractManagmentCompanyStandard,
)
from freeports.interfaces.pdf_blks import ResultStandardExtraction
from freeports.utils.pdf_extract import pdflines_from_pagedict, PdfLineSelection
from freeports.standard_funcs.text_filter import (
    TextFilterPageClassifyStandard,
    TextFilterManagmentCompanyStandard,
)
from freeports.interfaces.text_blks import StandardInvestmentsMangerTextBlock
from freeports.utils.text_filter import MatchFund
from freeports.standard_funcs.deserialize import (
    DeserializerPageClassifyStandard,
    DeserializerManagmentCompanyStandard,
    DeserializerInvestmentsManagerStandard,
)
from freeports.output import Fund
from freeports.core import Pipeline
import re

# The two selections this format's **classifier** still uses. The font is not written anywhere: it
# is the one of the column heading, and `font_of` is that *the one*. The portfolio said the same
# three things and now says them in `args/pdf_extract.yaml`, where `font_of` is a key of the map.
h_font = PdfLineSelection.font_of(PdfLineSelection.text("n de la cartera"))
curr_set = PdfLineSelection(font_size=(8.9, 9.1), text="(expresado en") & h_font


def pdf_extract_inv_managers(page):
    """The lines of the `Gestores Delegados de Inversiones` section, one block each.

    The section starts under its heading in the left column and continues at the top of the right
    column down to `Administrador Fiduciario`; the left column is read first.
    """
    lines = pdflines_from_pagedict(page)
    top = (
        PdfLineSelection.text("Gestores Delegados de Inversiones")
        .select(lines)[0]
        .bbox[3]
    )
    left_column = PdfLineSelection.area_from_bounds(
        x0=0.0, y0=top - 10, x1=290, y1=1e6
    ) & PdfLineSelection.font_size(9.8, 10.0)
    right_column = PdfLineSelection.area_from_bounds(
        x0=290, y0=0.0, x1=1e6, y1=PdfLineSelection.text("Administrador Fiduciario")
    )
    body = (
        (left_column | right_column)
        / PdfLineSelection.text("^ $")
        / PdfLineSelection.text("^  $")
    ).select(lines)
    return [
        PdfBlock(ResultStandardExtraction.INVESTMENTS_MANAGER.name, {}, b.text)
        for b in body
    ]


date_regex = re.compile("\\((desde el|hasta el) [^)]+\\)")
fund_regex = re.compile("\\((.*)\\)")


def text_filter_inv_managers(pdf_blks, filter_data):
    """The managers with their sub-funds, and the management company with those left over.

    The lines alternate: the manager's name, then its sub-fund in brackets. Asterisks and the tenure
    dates `(desde el …)` / `(hasta el …)` are removed first. The sub-funds no manager took go to the
    management company.
    """
    funds = set(
        map(
            lambda x: MatchFund(x.name),
            filter(lambda x: isinstance(x, Fund), filter_data),
        )
    )
    curr_inv_man = None
    manco = None
    res = []
    investments_managers_funds = set()
    for blk in pdf_blks:
        if blk.type_block == ResultStandardExtraction.MANAGEMENT_COMPANY.name:
            manco = blk.content
            continue
        txt = blk.content
        txt = txt.replace("*", "")
        txt = date_regex.sub("", txt)
        txt = txt.strip()
        if txt == "":
            continue
        if curr_inv_man is None:
            curr_inv_man = txt
            continue
        m = fund_regex.match(txt)
        if m:
            f = MatchFund(m.group(1).strip())
            if f in funds:
                investments_managers_funds.add(f)
                res.append(
                    StandardInvestmentsMangerTextBlock.from_name(curr_inv_man, [f])
                )
            curr_inv_man = None
    res.append(
        StandardInvestmentsMangerTextBlock.from_name(
            manco, funds - investments_managers_funds
        )
    )
    return res


deserialize_inv_managers = DeserializerInvestmentsManagerStandard()


# ----------------------------------------------------------------------------------------------
# The statement of net assets, one per sub-fund
# ----------------------------------------------------------------------------------------------

# The statement is **all configuration**: `fund` + `currency` + four `labelled_value` in the
# `pdf_extract`, `labelled_assets` in the `text_filter` and `assets` in the `deserialize`. The
# sub-fund's title, the column heading and the three total labels are explained in the comments of
# `args/pdf_extract.yaml`.
#
# What stays here is `assets_statement_set`, which this same page's **classifier** needs.
assets_statement_set = PdfLineSelection.text("Estado del patrimonio neto")

# The sub-fund's title, under the statement's. On the combined statement `COMBINADO` stands in its
# place, and the dash is what tells them apart without naming it. The classifier uses it.
subfund_set = PdfLineSelection(font_size=(11.9, 12.1)) & PdfLineSelection.text(
    "^GAMAX FUNDS - "
)

# The statement's `text_filter` and `deserialize` are the engine's: `labelled_assets` gathers the
# bare blocks the `labelled_value` pipes leave and filters on the sub-funds of interest, and
# `assets` builds the row. The statement sits on **one** page, so there are no promises.
#
# The date — `31 de diciembre de 2024`, the only way this format writes it — was a fifteen-line
# function in here and is now the cell `date_cast: es_month`: a month in words is the logic of a
# **data type**, not the shape of this document, and the engine already knew three languages.


pipelines = {
    "": Pipeline(
        pdf_extract=(
            PdfExtractPageClassifyStandard(
                header=[PdfLineSelection.text("Descripci") & h_font, curr_set],
                page_class="investments",
            ),
            PdfExtractPageClassifyStandard(
                header=[
                    PdfLineSelection.text(
                        "Gestor de Inversiones y Gestora de Tesorería"
                    ),
                    PdfLineSelection.text(
                        "Presidente del Consejo de Administración de la Sociedad"
                    ),
                    PdfLineSelection.text("Gestores Delegados de Inversiones"),
                ],
                page_class="manco",
            ),
            # The format classifies its own pages, so a new class is added **here** and not in
            # `page_classify/args.csv`: writing it there would switch on the default classifier
            # as well, and every page would come out classified twice.
            #
            # The two conditions together exclude the combined statement: the statement's title
            # is on both, the sub-fund's name only on the pages that have one.
            PdfExtractPageClassifyStandard(
                header=[assets_statement_set, subfund_set],
                page_class="fund_assets",
            ),
        ),
        text_filter=TextFilterPageClassifyStandard(),
        deserialize=DeserializerPageClassifyStandard(),
    ),
    "manco": Pipeline(
        pdf_extract=(
            PdfExtractManagmentCompanyStandard(
                PdfLineSelection.area_from_movewindow(
                    PdfLineSelection.text(
                        "Gestor de Inversiones y Gestora de Tesorería"
                    ),
                    (-0.1, 0.8),
                    2.0,
                    1.4,
                )
            ),
            pdf_extract_inv_managers,
        ),
        text_filter=(TextFilterManagmentCompanyStandard(), text_filter_inv_managers),
        deserialize=(DeserializerManagmentCompanyStandard(), deserialize_inv_managers),
    ),
}
