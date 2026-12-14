"""KAIROS-EN23: renamings, mergers and the sustainability indicators.

What the document does that these readers answer:

* the **dates** of renamings and mergers are written `Month day, year` (`January 1, 2023`), which
  `to_date_with_en_month` rejects — it reads only `day Month year` — so `to_date` reads them;
* the **mergers** are a list of sentences `- On <date>, <old> merged into <new>`, and the names
  in them carry the same decorations as everywhere in this report — the comparison with the
  previous period in brackets, and an asterisk — which have to be cut from the groups of a regular
  expression run over prose (`remove_fund_excess`);
* the **indicator table** of the SFDR annex is bounded on its left by `Characteristics promoted`
  and runs from `Indicator` down to `RATING`, and it is built by hand: key in the first column,
  value in the second, the sub-fund given by the `Product name:` line of the same page.

The first two no longer need Python: these readers predate the engine's `renaming` algorithm,
whose `sentence` form takes a pattern with the groups `old`, `current` and `when` and a `strip`
list, and the `en_month_first` date cast, which reads `Month day, year`. They are candidates for
promotion to the `semistructured` level; the indicator table is not.
"""

import re

from freeports.standard_funcs.text_filter import TextFilterInvestmentsStandard
from freeports.interfaces.text_blks import OneTextBlockType
from freeports.interfaces.pdf_blks import OnePdfBlockType
from freeports.utils.deserialize import to_int_en_month
from freeports.utils.pdf_extract import (
    PdfLineSelection,
    pdflines_from_pagedict,
    Collapse,
    get_table_coordinates,
    TablePosAlgorithm,
)
from freeports.utils.text_filter import MatchFund, investment_fund_filter_data
from freeports.core import Pipeline
from freeports.core import TextBlock, PdfBlock
from freeports.output import (
    FundRename,
    FundMerge,
    Fund,
    FundEsgIndicator,
)
from datetime import date

market_value_regex = re.compile(r"(([0-9]+,)?[0-9]+,?[0-9]+\.[0-9]{2}) ")
# not sure how this regex was rewritten, nor what the groups were for

#: The sub-fund's name carries the comparison with the previous period in brackets
#: (`Kairos International Sicav - Bond (2023: 4.21%)`) and, on some pages, an asterisk: neither is
#: part of the name. Cleaning it in the **two** places it ends up — the fund block and the `fund`
#: key of every holding's metadata — is done by the engine's pipe through `remove_from_fund`: it
#: used to be a shared piece of this repository, and it is a parameter.
FUND_NAME_CUTS = (r"\s*\(.*\)", r"\*")

cleaned_std = TextFilterInvestmentsStandard(
    quantity=0,
    perc_net_assets=3,
    acquisition_currency=1,
    market_value=2,
    remove_from_fund=FUND_NAME_CUTS,
    # The columns holding the names, on every page of the test document: the others are not read.
    company_columns=[0, 4],
    # Checked on every page: no name falls outside them, so nothing outside is looked at.
    warn_outside_company_columns=False,
)


def remove_fund_excess(txt):
    """The same cuts on a single string: the mergers reader calls it.

    The engine's pipe applies them to blocks; here the name comes from a regular expression over the
    prose of the note, which has no blocks of its own.
    """
    for pattern in FUND_NAME_CUTS:
        txt = re.sub(pattern, "", txt)
    return " ".join(txt.split())


def pdf_extract_rename(page):
    """The sentence `… has changed its name …` and the lines that follow it, as one block."""
    lines = pdflines_from_pagedict(page)
    renames = PdfLineSelection.area_from_movewindow(
        PdfLineSelection.text("has changed its name"), (-0.1, 0.0), 1.2, 2.5
    ).select(lines)
    rename = "".join((r.text for r in renames))
    return [PdfBlock(OnePdfBlockType.RELEVANT_BLOCK.name, {}, rename)]


rename_regex = re.compile(
    "As at (.+ [0-9]+, [0-9]+), the Sub-Fund ([^*]+) has changed .+ in ([^*]+)"
)


def text_filter_rename(pdf_blks, filter_data):
    """The renaming, when the new name is a sub-fund of the document."""
    funds = set(
        map(
            lambda x: MatchFund(name=x.name),
            filter(lambda x: isinstance(x, Fund), filter_data),
        )
    )
    m = rename_regex.match(pdf_blks[0].content)
    current_name = MatchFund(m.group(3))
    if current_name in funds:
        return [
            TextBlock(
                OneTextBlockType.RELEVANT_BLOCK.name,
                {
                    "old_name": m.group(2),
                    "current_name": current_name.name,
                    "date": m.group(1),
                },
                pdf_blks[0],
            )
        ]
    else:
        return []


merges_regex = re.compile(r"([^,]+ [0-9]+, [0-9]+), ([^*]+)\*? merged into ([^*,]+)")


def text_filter_merges(pdf_blks, filter_data):
    """The mergers of the list `- On <date>, <old> merged into <new>`, one per entry.

    A merger is kept when the absorbing sub-fund is one of the document's; both names lose the
    bracketed comparison and the asterisk, as everywhere else in the format.
    """
    funds = set(
        map(
            lambda x: MatchFund(name=x.name),
            filter(lambda x: isinstance(x, Fund), filter_data),
        )
    )
    merges = pdf_blks[0].content.split("- On ")[1:]
    res = []
    for mrg in merges:
        m = merges_regex.match(mrg)
        current_name = MatchFund(remove_fund_excess(m.group(3)))
        if current_name in funds:
            old_name = remove_fund_excess(m.group(2))
            date = m.group(1)
            res.append(
                TextBlock(
                    OneTextBlockType.RELEVANT_BLOCK.name,
                    {
                        "old_name": old_name,
                        "current_name": current_name.name,
                        "date": date,
                    },
                    pdf_blks[0],
                )
            )
    return res


def to_date(txt):
    """A date written `Month day, year`, which `to_date_with_en_month` does not read."""
    parts = txt.replace(",", "").split()
    return date(int(parts[2]), to_int_en_month(parts[0]), int(parts[1]))


def deserialize_rename(txt_blk):
    """The renaming, with its `Month day, year` date."""
    md = txt_blk.metadata
    return FundRename(
        old_name=md["old_name"],
        current_name=md["current_name"],
        date=to_date(md["date"]),
    )


def deserialize_merges(txt_blk):
    """The merger, with its `Month day, year` date."""
    md = txt_blk.metadata
    return FundMerge(
        old_name=md["old_name"],
        current_name=md["current_name"],
        date=to_date(md["date"]),
    )


def esg_indicators_pdf_extact_art8(page):
    """The annex's indicator table (article 8), with the product name.

    The table runs from `Indicator` down to `RATING`, right of `Characteristics promoted`; the key is
    the first column and the value the second. The block carries the map in its metadata and the
    `Product name:` line as its content. A page without `RATING` gives no block.
    """
    lines = pdflines_from_pagedict(page)
    r = PdfLineSelection.text("RATING").select(lines)
    if len(r) == 0:
        return []
    table = PdfLineSelection.area_from_bounds(
        PdfLineSelection.text("Characteristics promoted"),
        PdfLineSelection.text("Indicator"),
        1e6,
        PdfLineSelection.text("RATING"),
    ).select(lines)
    f = PdfLineSelection.text("Product name: ").select(lines)
    rows, cols = zip(
        *get_table_coordinates(
            table,
            algorithm_flags=TablePosAlgorithm.USE_RULER_AREA
            | TablePosAlgorithm.BIG_CELL_RULE,
            col_tolerance=-0.2,
            row_tolerance=-0.2,
            collapse=Collapse(),
        )
    )
    # nrows=max(rows)+1
    # ncols=max(cols)+1
    # blks=[PdfBlock(OnePdfBlockType.RELEVANT_BLOCK.name,{"table-row":r,"table-col":c},ll.text) for ll,(r,c) in zip(l,cc)]
    # values=[ll.text for ll,r,c in zip(l,rows,cols) for row in range(n_rows) if c==1 and row==r]

    res = []
    for row in sorted(set(rows)):
        key = "".join(
            (ll.text for r, c, ll in zip(rows, cols, table) if row == r and c == 0)
        ).strip()
        value = "".join(
            (ll.text for r, c, ll in zip(rows, cols, table) if row == r and c == 1)
        ).strip()

        res.append((key, value))
    return [
        PdfBlock(OnePdfBlockType.RELEVANT_BLOCK.name, {k: v for k, v in res}, f[0].text)
    ]


@investment_fund_filter_data
def esg_indicators_text_filter_art8(pdf_blks, filter_funds):
    """One block per indicator, when the product is one of the sub-funds the holdings name."""
    if len(pdf_blks) == 0:
        return []
    blk = next(iter(pdf_blks))
    fund_name = blk.content.removeprefix("Product name: ")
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


def esg_indicators_deserialize_art8(txt_blk):
    """The indicator, its sub-fund given by name."""
    return FundEsgIndicator(
        name=txt_blk.metadata["index"],
        value=txt_blk.content,
        fund=txt_blk.metadata["fund"],
    )


pipelines = {
    # The two page classes are two layouts of the same annex, and they are read with the same
    # module: what changes is how the report titles the annex and how it writes the product label.
    "esg_indicators": Pipeline(
        esg_indicators_pdf_extact_art8,
        esg_indicators_text_filter_art8,
        esg_indicators_deserialize_art8,
    ),
    "renaming": Pipeline(pdf_extract_rename, text_filter_rename, deserialize_rename),
    "merges": Pipeline(text_filter=text_filter_merges, deserialize=deserialize_merges),
}
