"""MEDIOLANUM-ES24.B — the Spanish report, which comes in **two files**.

The main document names its sub-fund on the cover and lists its holdings; the **annex** carries the
SFDR periodic disclosure and lives in `annex.py`. Both are passed **in the same job**, because they
are a single report:

```console
$ freeports -f MEDIOLANUM-ES24.B -i report.pdf -i annex.pdf …
```

Why this is Python: the whole document belongs to **one sub-fund, named only on the cover**, in a
fixed band under the title. Every other page — the holdings above all — takes its sub-fund from
there, through a promise under the document-wide key `title document`; the holdings' own pipe
emits that promise as its fund block. The holdings' amounts are also printed in thousands, and the
deserializer scales them back (`market_value × 1000`).

Until 2026-09-26 the annex was a separate format, `MEDIOLANUM-ES24.Bax`, and in that shape it could
not work: a job has **one** format, so the annex and the document it belongs to could not even be in
the same run, and the comparison between their sub-funds had nowhere to happen. Merging the two
into one format is the fix, and the comment on what it costs is in `annex.py`.

# The management company, which the cover declares next to the sub-fund

The first page puts the labels in 7.85 bold and the values in roman **on the same line**:

```
Gestora:        MEDIOLANUM GESTION, S.G.I.I.C., S.A.
Grupo Gestora:  MEDIOLANUM
Auditor:        PRICE WATERHOUSE COOPERS AUDITORES S.L.
```

The anchor is `^Gestora:` and not `Gestora:`, because `Grupo Gestora:` contains the same word and
the line it opens is another one.

**It is read in the cover's pipeline, not in a class of its own**, for two reasons. The geometric
one: `cover` is the class of page 1 — its classifier recognises it from `Grupo Gestora:` and
`Registro CNMV:` — and a page matching two classes would be assigned to neither, losing both
readings. And the schedule's: the management company's block carries the sub-funds the job has
seen, and `cover` runs **before** the holdings, so there would be no sub-funds seen yet. Nothing
needs to move, because the cover itself declares the sub-fund: the management company comes out
with that one, read on its own page.
"""

from typing import List, Optional, Any
from enum import auto, Enum

import sfdr
from freeports.standard_funcs.pdf_extract import (
    PdfExtractInvestmentsStandard,
    PdfExtractCurrencyConstant,
    PdfExtractLabelledValueStandard,
)
from freeports.interfaces.pdf_blks import ResultStandardExtraction
from freeports.interfaces.text_blks import ResultStandardFiltering
from freeports.utils.pdf_extract import (
    LabelledValueWhere,
    PdfLineSelection,
    pdflines_from_pagedict,
)
from freeports.standard_funcs.deserialize import (
    DeserializerInvestmentStandard,
    DeserializerInvestmentsManagerFromManco,
    DeserializerManagmentCompanyStandard,
)
from freeports.interfaces.text_blks import StandardManagmentCompanyTextBlock
from freeports.utils.text_filter import MatchFund
from freeports.utils.deserialize import deserialize_block_types
from freeports.consts import Currency
from freeports.output import Fund
from freeports.core import PdfBlock, TextBlock, Promise, Pipeline

from . import annex


class PdfBlockType(Enum):
    """Types of PDF blocks for MEDIOLANUM_ES24_B format."""

    RELEVANT_BLOCK = auto()


class TextBlockType(Enum):
    """Types of text blocks for MEDIOLANUM_ES24_B format."""

    BOND_TARGET = auto()
    EQUITY_TARGET = auto()


class FirstPageTextBlockType(Enum):
    """Types of text blocks for MEDIOLANUM_ES24_B format."""

    SUBFUND = auto()


def pdf_extract_first_page(dict_root) -> List[PdfBlock]:
    """The sub-fund's name written on the cover, in the fixed band under the title."""
    lines = pdflines_from_pagedict(dict_root)
    sl = PdfLineSelection.area(0, 88, 1e6, 102).select(lines)[0]
    subfund = sl.text.strip().upper()
    return [PdfBlock(PdfBlockType.RELEVANT_BLOCK.name, {"subfund": subfund}, sl.text)]


# The label and the value are on the same line, hence `RIGHT`: between the end of the label
# (112.8) and the start of the name (140.7) there are twenty-eight points of space.
pdf_extract_manco = PdfExtractLabelledValueStandard(
    PdfLineSelection(font="helvetica-bold", font_size=(7.5, 8.2), text="^Gestora:"),
    ResultStandardExtraction.MANAGEMENT_COMPANY.name,
    "managment company",
    where=LabelledValueWhere.RIGHT,
)


def text_filter_first_page(
    pdf_blocks: List[PdfBlock], targets: List[str]
) -> List[TextBlock]:
    """The cover's sub-fund, and the management company the same page declares."""
    subfunds = [
        blk for blk in pdf_blocks if blk.type_block == PdfBlockType.RELEVANT_BLOCK.name
    ]
    if not subfunds:
        return []
    subfund = subfunds[0].metadata["subfund"]
    blocks = [
        TextBlock(
            FirstPageTextBlockType.SUBFUND.name,
            {"subfund": subfund},
            subfunds[0],
        )
    ]
    for blk in pdf_blocks:
        if blk.type_block != ResultStandardExtraction.MANAGEMENT_COMPANY.name:
            continue
        name = str(blk.content).strip()
        if name:
            # The sub-fund is the one this page has just read: the management company is
            # assigned every sub-fund of the document, and this report has one.
            blocks.append(
                StandardManagmentCompanyTextBlock.from_name(name, [MatchFund(subfund)])
            )
    return blocks


# The cover's two deserializers look **only** at the sub-fund block: since the same pipeline also
# reads the management company, the blocks arriving are of two types, and a deserializer taking
# them all would look for `subfund` where there is none.
@deserialize_block_types(FirstPageTextBlockType.SUBFUND.name)
def deserialize_first_page(txt_blk: Optional[TextBlock]) -> Optional[Any]:
    """The cover's sub-fund, kept under the promise `title document` that the holdings read."""
    return {"title document": txt_blk.metadata["subfund"]}


@deserialize_block_types(FirstPageTextBlockType.SUBFUND.name)
def deserialize_subfund(txt_blk: Optional[TextBlock]) -> Optional[Any]:
    """The sub-fund the cover declares, which is also the holdings' sub-fund."""
    return Fund(name=txt_blk.metadata["subfund"])


@deserialize_block_types(
    ResultStandardFiltering.BOND_TARGET.name,
    ResultStandardFiltering.EQUITY_TARGET.name,
    ResultStandardFiltering.FUND.name,
)
def deserialize(txt_blk: Optional[TextBlock]) -> Optional[Any]:
    """Deserialize text blocks into structured data for MEDIOLANUM_ES24_B format.

    Parameters
    ----------
    txt_blk : Optional[TextBlock]
        Text block to deserialize, or None

    Returns
    -------
    Optional[Any]
        Deserialized data object or None if input is None

    Notes
    -----
    Handles subfund context resolution and applies specific scaling
    to market values (multiplies by 1000).
    """
    if txt_blk.type_block == ResultStandardFiltering.FUND.name:
        return None
    std = DeserializerInvestmentStandard()
    blk = std(txt_blk)
    if blk is not None:
        blk.market_value = blk.market_value * 1000
    return blk


pipelines = {
    "investments": Pipeline(
        pdf_extract=(
            PdfExtractInvestmentsStandard(
                body=PdfLineSelection.font("Helvetica"),
                deselect=[
                    PdfLineSelection.text("Cartera de inversiones financieras a"),
                    PdfLineSelection(text="-$", font="Helvetica"),
                ],
            ),
            PdfExtractCurrencyConstant(Currency.EUR),
            lambda _: [
                PdfBlock(
                    ResultStandardExtraction.FUND_NAME.name,
                    {},
                    Promise("title document"),
                )
            ],
        ),
        deserialize=deserialize,
    ),
    "subfund": Pipeline(
        pdf_extract=(pdf_extract_first_page, pdf_extract_manco),
        text_filter=text_filter_first_page,
        deserialize=(
            deserialize_first_page,
            deserialize_subfund,
            DeserializerManagmentCompanyStandard(),
            DeserializerInvestmentsManagerFromManco(),
        ),
    ),
    # The annex, which the schedule places in a step **after** the cover: the cover declares the
    # fund, and `funds_from="declared"` is what reads it — the holdings' funds, the default, are
    # still a promised field in this format.
    "sfdr_classification": sfdr.SPANISH.pipeline(
        product_pipes=(annex.pdf_extract_product,),
        product_prefix=[],
        funds_from="declared",
    ),
}
