"""The investments table of EURIZON-EN23, tabularised against columns read off the page.

The body of this format's portfolio tables is regular except in one respect: the column of company
names is **left**-aligned, and the names differ enormously in length. `HESS CORP.` is thirty-five
points wide, `CONSTELLATION ENERGY CORP.` is ninety-seven, and they begin at the same `x`. The
tabularizer groups a column around a ruler cell, and no single name overlaps all the others, so the
one column comes out as three — which shifts every offset the text filter reads from the anchor and
turns a market value into a percentage.

A tolerance wide enough to reunite them is not the answer: measured over the whole format it costs
two thousand rows, because the same width welds columns that are legitimately close on other pages.

So the columns are not guessed here, they are **read off the page**: cells that overlap horizontally
belong to the same column, and the relation is followed transitively — `HESS CORP.` reaches
`TARGA RESOURCES CORP.` through `CONSTELLATION ENERGY CORP.`. The bands that come out are handed to
the tabularizer as an explicit `TableConfig`, which is a thing the engine already accepts. Nothing
in the engine changes, and no other format is affected.
"""

from freeports.core import PdfBlock
from freeports.interfaces.pdf_blks import ResultStandardExtraction
from freeports.standard_funcs.pdf_extract import (
    PdfExtractCurrencyStandard,
    PdfExtractFundStandard,
)
from freeports.utils.pdf_extract import (
    CollapseAlgorithm,
    ColumnConfig,
    Limits,
    SplittingState,
    PdfLineSelection,
    TableConfig,
    TablePosAlgorithm,
    Collapse,
    get_table_coordinates,
    pdflines_from_pagedict,
)

# The three selections that used to sit in `args.csv` and `deselection_lists.csv`. They moved here
# with the pipe: the structured level configures the segments it still owns, and a segment is
# configured in one place or the other, never half in each.
body_set = PdfLineSelection(font="Frutiger-Light", area=(0.0, 160.0, 1e6, 765.0))
subfund_set = PdfLineSelection(font="Frutiger-Black", area=(0.0, 0.0, 1e6, 85.0))
# The interval is the one `[11.9735]` means in the compact grammar: the size, give or take the
# thousandth that separates it from a neighbouring size.
currency_set = PdfLineSelection(
    font="Frutiger-Black", font_size=(11.9725, 11.9745), text="PORTFOLIO AS AT"
)

# A footnote runs the width of the page and a lone asterisk sits in the margin: either of them
# bridges two columns, and a bridge is the one thing that defeats reading the columns off the page.
deselection_list = [
    PdfLineSelection(font="Frutiger-Light", area=(0.0, 160.0, 1e6, 765.0), text=t)
    for t in ("^*", "The price of this", "security is in default")
]


def _body_lines(page):
    selection = body_set
    for deselection in deselection_list:
        selection = selection / deselection
    return selection.select(pdflines_from_pagedict(page))


def _merge(spans):
    """The maximal runs of overlapping `x` intervals, from a sorted list of them."""
    bands = []
    low, high = spans[0]
    for x0, x1 in spans[1:]:
        if x0 <= high:
            high = max(high, x1)
        else:
            bands.append((low, high))
            low, high = x0, x1
    bands.append((low, high))
    return bands


def column_bands(lines):
    """The page's columns, as the maximal runs of horizontally overlapping cells.

    Transitive on purpose. Two cells share a column when their `x` intervals meet, and a chain of
    such meetings is still one column — which is exactly what a left-aligned column of names of
    very different lengths needs, and what a single ruler cell cannot express.

    Transitivity has one enemy, and it is handled here rather than left to a list to maintain: a
    line that runs across the gap between two columns joins them for everybody. On these pages that
    is always prose and never a cell — a footnote (`Cross umbrella holding, see further information
    in Note 2h.`), a section heading (`Unrealised loss on forward foreign exchange contracts`), a
    column title. So the bands are measured **without** the lines that hold two of them together,
    recognised by the only property that matters: they are the few that cross a place where the
    many stop. The line itself is not discarded — it is still a block, and the tabularizer puts it
    in the first band it meets, exactly as before.
    """
    spans = sorted((line.bbox[0], line.bbox[2]) for line in lines)
    # Removing a band's bridges can uncover the next gap along, so the measurement is repeated
    # until it stops changing. The loop is bounded because every pass that changes anything
    # removes at least one span.
    while True:
        kept = [s for group in _groups(spans) for s in _without_bridges(group)]
        if not kept or len(kept) == len(spans):
            return _partition(_merge(spans if not kept else kept), lines)
        spans = kept


def _groups(spans):
    """The sorted spans split into the bands they currently form."""
    groups, current, high = [], [spans[0]], spans[0][1]
    for span in spans[1:]:
        if span[0] <= high:
            current.append(span)
            high = max(high, span[1])
        else:
            groups.append(current)
            current, high = [span], span[1]
    groups.append(current)
    return groups


def _without_bridges(group):
    """One band's spans, minus the ones that hold it together across a gap.

    Removing a span can only ever split the band it belongs to, so the search is run band by band
    rather than over the whole page: on a table of six columns that is six small problems instead
    of one large one, and the page has a few hundred lines.
    """
    if len(group) < 3:
        return group
    remaining = list(group)
    for bridge in _bridges(group):
        remaining.remove(bridge)
    return remaining


def _bridges(group):
    """The spans that keep one band from falling into two, however many of them there are.

    Asking instead which single span splits the band when removed — which is the same question for
    one bridge and the wrong question for two — misses the page that carries two footnotes over the
    same gap, and neither of them is visible while the other is there.

    A gap is a place where the spans on the left end, the spans on the right begin, and a handful
    cross. The handful has to be a **minority of both sides**: that is what separates a gap from the
    inside of a column, where a long cell may well be the only one reaching a given `x`, but nothing
    starts beyond it — a column of left-aligned names has no cell entirely to the right of one of
    its own, and a column of right-aligned figures none entirely to the left. The narrowest such
    place is the one taken, and its crossing spans are the bridges.
    """
    best = None
    for x in sorted({span[1] for span in group}):
        left = [span for span in group if span[1] <= x]
        right = [span for span in group if span[0] >= x]
        if not left or not right:
            continue
        crossing = [span for span in group if span[0] < x < span[1]]
        if len(crossing) < min(len(left), len(right)) and (
            best is None or len(crossing) < len(best)
        ):
            best = crossing
    return best or []


def _partition(bands, lines):
    """The bands widened until they tile the whole strip the page's cells occupy.

    The bands measure where the columns *are*; a declared column also has to say where everything
    else goes. A line left outside every band — the prose that was set aside above, a stray mark in
    the margin — would make the tabularizer invent a column of its own and then refuse the page for
    having more columns than were declared. So the boundary between two columns is put halfway
    across the gap between them, and the outermost two reach the ends of the strip.
    """
    low = min(line.bbox[0] for line in lines)
    high = max(line.bbox[2] for line in lines)
    cuts = [(left[1] + right[0]) / 2.0 for left, right in zip(bands, bands[1:])]
    edges = [min(low, bands[0][0]), *cuts, max(high, bands[-1][1])]
    return [(a, b) for a, b in zip(edges, edges[1:]) if b > a]


def pdf_extract(page):
    """The holdings of the page, tabularised against column bands read off the page itself.

    The bands come from `column_bands`; only the name column may wrap. A page without body lines gives
    no block.
    """
    lines = _body_lines(page)
    if not lines:
        return []

    # Only the name column may break over several lines: the others carry numbers, and a number
    # does not wrap. Saying it per column is necessary because here the columns are **declared** —
    # with an explicit `TableConfig` the `collapse` cannot infer it from the name column, as it
    # does where it finds the columns itself.
    config = TableConfig(
        cols=[
            ColumnConfig(
                limits=Limits(low, high),
                splitting=SplittingState.ALLOW_DOWN
                if index == _NAME_COLUMN
                else SplittingState.DISALLOW,
            )
            for index, (low, high) in enumerate(column_bands(lines))
        ]
    )
    # `USE_RULER_AREA` is what makes a declared band capture the cells that *overlap* it. The
    # default predicate asks instead that the band's midpoint fall inside the cell, which a band
    # spanning a whole column of names never does.
    coordinates = get_table_coordinates(
        lines,
        table_cfg=config,
        algorithm_flags=TablePosAlgorithm.USE_RULER_AREA,
        collapse=Collapse(),
        collapse_alg=CollapseAlgorithm.PATTERN,
    )

    return _cells(lines, coordinates)


_NAME_COLUMN = 1
"""The index of the name column: the quantities are to its left.

Measured on the page fixtures, which carry the quantity in column 0 and the name in column 1 — and
it is also what the cells of the structured level say, where `Quantity` sits at `-1` from the name.
"""


def _cells(lines, coordinates):
    """One block per **cell**, with the text of the lines the `collapse` put in it.

    It is the same work `PdfExtractInvestmentsStandard` does when the `Collapse` cell is set: the
    lines of a cell are joined **with nothing in between**, because the PDF producer leaves the space
    at the end of the first piece when it breaks on a word and leaves none when it breaks inside a
    word. And the rows are renumbered contiguously from zero, because a run that collapses onto its
    last row leaves the first without any cell, and whoever reads this metadata counts the rows it
    finds.
    """
    cells = {}
    for line, (row, col) in zip(lines, coordinates):
        cells.setdefault((row, col), []).append(line)

    renumbered = {row: new for new, row in enumerate(sorted({row for row, _ in cells}))}
    return [
        PdfBlock(
            ResultStandardExtraction.TABLE_BODY.name,
            {
                "table-row": renumbered[row],
                "table-col": col,
            },
            "".join(line.text for line in group),
        )
        for (row, col), group in cells.items()
    ]


pdf_extract_fund = PdfExtractFundStandard(subfund_set)
pdf_extract_currency = PdfExtractCurrencyStandard(currency_set)
