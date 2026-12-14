"""EURIZON-IT24: name changes and mergers, and the sustainability indicators.

Why this is Python:

* **name changes and mergers** are not a list or one sentence per event: they are packed into the
  paragraph that institutes each fund — `Il fondo "<name>" (già denominato …) è stato istituito …`,
  followed by `Il Fondo è operativo a partire dal …` and every incorporation of the year, each
  introduced by its own date in one of several forms (`il <date>`, `e in data <date>`,
  `; il <date>`) and naming one fund or a list of quoted funds joined by commas, `e` and `ed`. The
  quotes are typographic and are straightened before reading;
* **the indicator table** is reached on two page classes — the annex's second page carries it
  whenever the annex is short enough — so the reader checks the table's heading itself, and it
  takes the indicator's name from the **first** of three columns and the value from the last,
  skipping the description in between;
* the SFDR annex hands its sub-fund to the indicator table through a fixed promise,
  `esg-indicator-fund`, written by an author deserializer added beside the annex's own.

The holdings, the statement of net assets and the management company are configuration.
"""

import re

import sfdr

from freeports.interfaces.pdf_blks import OnePdfBlockType
from freeports.core import Pipeline
from freeports.utils.pdf_extract import (
    PdfLineSelection,
    pdflines_from_pagedict,
    get_groups,
    Collapse,
    get_table_coordinates,
    TablePosAlgorithm,
)
from freeports.utils.deserialize import to_date_with_it_month, deserialize_block_type
from freeports.utils.text_filter import MatchFund
from freeports.core import PdfBlock, TextBlock
from freeports.output import (
    Fund,
    FundMerge,
    FundRename,
)
from enum import Enum, auto


class TypeChangeName(Enum):
    """The two facts a fund's institution paragraph may state: a merger, or a change of name."""
    MERGING = auto()
    RENAMING = auto()


fund_set = PdfLineSelection(
    font="TrebuchetMSItalic", font_size=(4, 6.5), area=(270, 700, 595, 805)
)

body_set = PdfLineSelection.font("TrebuchetMS")

# The currency is **written**, in the heading of the amounts column: `Controvalore in` on one line
# and `euro` on the line below. It used to be imposed by the configuration, with its warning; but a
# value the page declares is not imposed. The `investments` class is anchored on both headings
# (`Titolo` **and** `Controvalore in`), so every page of the class also carries this line: the pipe
# cannot find itself with nothing to read.
# The line **is** the currency, so it is selected by what it says and not by where it sits relative
# to the heading: a moving window measured on one document fell short on the other, where the body
# is 6 instead of 5.99814, and the investments page was lost entirely — one fund and eleven
# investments. The bold tells it apart from the roman `Euro`s in the rest of the document.
currency_set = PdfLineSelection(
    font="trebuchetmsbold", font_size=(5.5, 6.5), text="^euro$"
)

# The sentence opens the section and the name sits inside it, up to the first comma: `La società di
# gestione EURIZON CAPITAL SGR S.p.A., di seguito "la SGR"...`. It is the same shape as FIDEURAM-EN23
# and ANIMA_SGR-IT24, and it is now read by the native `manco` algorithm instead of a regex here.
deselection_list = [
    PdfLineSelection(font="TrebuchetMS", text="Totale"),
    PdfLineSelection(font="TrebuchetMS", text="Altri strumenti finanziari"),
]


def pdf_extract_change_name(page):
    """The first paragraph of the page, with its typographic quotes straightened.

    The paragraph quotes the fund names with curly quotes, and the patterns that read it look for
    straight ones; replacing them here keeps the substitution next to the patterns that need it.
    """
    lines = pdflines_from_pagedict(page)
    body = PdfLineSelection.font("trebuchetms").select(lines)
    groups = get_groups(body, 10)
    text = (
        " ".join((b.text for g, b in zip(groups, body) if g == 0))
        .replace("”", '"')
        .replace("“", '"')
    )
    return [PdfBlock(OnePdfBlockType.RELEVANT_BLOCK.name, {}, text)]


regex_change_name = re.compile(
    r'Il fondo "(.+)" \(già denominato (.+)\) è stato istituito'
)
regex_rename = re.compile(r'"(.+)" fino al ([0-9]+ [a-z]+ [0-9]+)')
# Every incorporation in the paragraph, read one by one instead of splitting the paragraph on
# "in data": the same sentence also introduces them with "il <date>", with "e in data <date>" and
# with "; il <date>", and a split that misses one of those forms hands two incorporations to a
# single date.  The fund names come quoted, one for "il fondo" and a list for "i fondi", whose
# items are separated by a comma, by "e" or by "ed" -- often all three in the same list.
regex_merge = re.compile(
    r"([0-9]+ [a-zàèéìòù]+ [0-9]+) ha incorporato il? [Ff]ond[oi] "
    r'("[^"]*"(?:(?:,| ed?) "[^"]*")*)'
)


def text_filter_change_name(pdf_blks, filter_data):
    """The change of name and the incorporations that the institution paragraph declares.

    The paragraph opens with `Il fondo "<name>" (già denominato …) è stato istituito`: when the fund
    is not one of the document's, nothing else is read. From the former names the last one is taken,
    with its date; from the text after `Il Fondo è operativo a partire dal`, every incorporation with
    its date, one block per absorbed fund.
    """
    funds = set(
        map(
            lambda x: MatchFund(x.name),
            filter(lambda x: isinstance(x, Fund), filter_data),
        )
    )
    # The line breaks of the PDF reach the block as runs of spaces, and the day of a date is
    # written both "1" and "1°": both are noise for the patterns below, and normalising them here
    # once keeps every pattern free of the alternatives.
    text = re.sub(r"\s+", " ", pdf_blks[0].content.replace("°", "")).strip()
    m = regex_change_name.match(text)
    if not m:
        return []
    current_name = MatchFund(m.group(1))
    if current_name not in funds:
        return []

    rename = regex_rename.match(m.group(2).replace(" ed", ",").split(", ")[-1].strip())
    merges_text = text.partition("Il Fondo è operativo a partire dal")[2]

    # A renaming written in some other shape costs the renaming alone.  The incorporations below
    # are independent facts that happen to share the paragraph, and dropping them along with it
    # would lose more than it protects.
    res = (
        [
            TextBlock(
                TypeChangeName.RENAMING.name,
                {
                    "old_name": rename.group(1),
                    "current_name": current_name.name,
                    "date": rename.group(2),
                },
                pdf_blks[0],
            )
        ]
        if rename
        else []
    )
    for mrg in regex_merge.finditer(merges_text):
        date_merge = mrg.group(1)
        tmp = mrg.group(2).split('"')
        for i in range(1, len(tmp), 2):
            res.append(
                TextBlock(
                    TypeChangeName.MERGING.name,
                    {
                        "old_name": tmp[i],
                        "current_name": current_name.name,
                        "date": date_merge,
                    },
                    pdf_blks[0],
                )
            )
    return res


@deserialize_block_type(TypeChangeName.RENAMING.name)
def deserialize_rename(txt_blk):
    """The renaming, its date written in Italian."""
    md = txt_blk.metadata
    return FundRename(
        old_name=md["old_name"],
        current_name=md["current_name"],
        date=to_date_with_it_month(md["date"]),
    )


@deserialize_block_type(TypeChangeName.MERGING.name)
def deserialize_merge(txt_blk):
    """The merger, its date written in Italian."""
    md = txt_blk.metadata
    return FundMerge(
        old_name=md["old_name"],
        current_name=md["current_name"],
        date=to_date_with_it_month(md["date"]),
    )


def esg_indicators_deserialize_fund(txt_blk):
    """The annex's sub-fund, deposited under the fixed promise `esg-indicator-fund`.

    It runs beside the annex's own deserializer, so that the indicator table, read by another
    pipeline, can be attached to the sub-fund the annex names.
    """
    return {"esg-indicator-fund": txt_blk.content}


# The heading the sustainability-indicator table hangs from.  The pipe runs on two page classes now
# -- the second page of the SFDR annex carries the table whenever the annex is short enough -- so it
# checks the heading itself instead of trusting the class: without it `area_from_bounds` falls back
# to the whole page and builds a table out of the article's prose.
esg_indicators_title = PdfLineSelection.text(
    "stata la prestazione degli indicatori di sostenibi"
)


def esg_indicators_pdf_extract(page):
    """The sustainability-indicator table: one block per indicator, carrying its value.

    The indicator's name is the first column and the value the last; the heading row is skipped. A
    page that does not carry the table's heading gives no block.
    """
    lines = pdflines_from_pagedict(page)
    if len(esg_indicators_title.select(lines)) == 0:
        return []
    table_lines = (
        PdfLineSelection.area_from_bounds(
            0.0,
            PdfLineSelection.text("stata la prestazione degli indicatori di sostenibi"),
            1e6,
            PdfLineSelection.text("il prodotto finanziario promuove l'interazione"),
        )
        / (
            PdfLineSelection.text("^ $")
            | PdfLineSelection.text("^  $")
            | PdfLineSelection.area(0.0, 780, 1e6, 1e6)
        )
    ).select(lines)
    if len(table_lines) == 0:
        return []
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

    # The table has **three** columns: the indicator's name on the left, the description in the
    # middle — twenty lines of prose — and the value on the right. The name used to be taken from
    # the middle column, and `funds_esg_indicators.csv` carried whole paragraphs instead of names.
    # The name is the **first** column and the value the **last**; the heading row is skipped.
    name_col = min(cols)
    value_col = max(cols)
    blocks = []
    for row in sorted(set(rows))[1:]:
        name = " ".join(
            line.text
            for line, r, c in zip(table_lines, rows, cols)
            if r == row and c == name_col
        ).strip()
        value = " ".join(
            line.text
            for line, r, c in zip(table_lines, rows, cols)
            if r == row and c == value_col
        ).strip()
        if not name:
            continue
        blocks.append(
            PdfBlock(
                OnePdfBlockType.RELEVANT_BLOCK.name,
                {"indicator": name, "series": 0, "column": 0},
                value,
            )
        )
    return blocks


# The `text_filter` and the `deserialize` are the engine's: `esg` reads the indicators in the
# shape this page uses and attaches them to the sub-fund, `esg_indicator` builds the row. Which
# reader, and whose page it is, are in `content/algorithms/semistructured/args/text_filter.yaml`.


# The two statements of net assets are **all configuration**: `currency_constant` + `fund` +
# `labelled_value` in the `pdf_extract`, `labelled_assets` in the `text_filter`,
# `carryover_deposit` and `assets` in the `deserialize`. The column geometry and the sub-fund the
# page does not name are explained in the comments of `args/pdf_extract.yaml` and
# `args/text_filter.yaml`.
#
# The management company is configuration too: `labelled_value` on the anchor
# `^La società di gestione`, and the trimming of the name is the `after`/`before` of the `manco`
# algorithm.


pipelines = {
    "merges": Pipeline(
        pdf_extract_change_name,
        text_filter_change_name,
        (deserialize_rename, deserialize_merge),
    ),
    # The article used to be read by **sniffing the prose** of the annex's second page — if it said
    # `obiettivo di investimento sostenibile` it was 9, if it said `soddisfatte le caratteristiche
    # ambientali` it was 8 — and the first page handed it the fund with a promise. Now it is read
    # from the check box, on one page and with no promise.
    #
    # Three things in this format differ from the standard Italian annex: the product label is
    # `Nome prodotto` and not `Nome del prodotto`, and the two options on the line below start in
    # lower case. The annex has no title — on all 200 annexes of the collection — so there is no
    # title to verify.
    "sfdr_classification": sfdr.ITALIAN.pipeline(
        product="Nome prodotto",
        product_prefix=re.compile(r"Nome prodotto\s*:\s*"),
        made="ha effettuato investimenti sostenibili",
        promoted="ha promosso caratteristiche Ambientali",
        also_deserialize=(esg_indicators_deserialize_fund,),
    ),
    "esg_indicators": Pipeline(
        esg_indicators_pdf_extract,
    ),
}
