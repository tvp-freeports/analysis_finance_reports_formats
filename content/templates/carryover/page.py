"""The datum a page leaves to a later one when the link **is the page**, not the name.

# Why a second vehicle is needed beside `Carryover`

`Carryover` pairs two pages **by the sub-fund's name**, because the liabilities statement names the
sub-fund it is about. The European periodic disclosure offers no such hold: the product name is at
the top of the form and the sustainability indicators on the **next** page, which does not name the
sub-fund at all. There the only thing linking the two pages is that they are adjacent.

Three documents have this shape — FINECO-EN23@IR p893→894, AMUNDI-EN24 p777→778, EURIZON-IT24
p54→55 — and UBS-EN23 has a variant with **two** pages in between, the sub-fund's title on p14 and
its statement of net assets on p16. KAIROS-EN23 is **not** of this family: there the name is on the
same page, and what is missing is the font's Unicode map.

# The choice, and what it costs

It was decided on 2026-09-21, between two roads. This one — the promise with the page number in its
key — lives **entirely in the format**: the engine does not change, and neither does the public
surface of the output types. The other — having `FundSfdrClassification` carry the page it comes
from, and looking for the nearest one before — would not break if a third page slipped in between
the two, but it would add a column to an output type, that is pre-existing engine code.

The weak point is declared: **if a third page slips in between the two, the promise is not resolved
and the row disappears silently.** In the documents measured the pages are adjacent, and the
distance between the two pages is a property of the format and not a constant, stated by the
engine's `offset` cell.

# The page number is the **printed** one

The `pdf_extract` receives the page's dictionary and not its index, so it reads the number from the
page: that is `page_number`, which takes the selection where the format prints its footer. It is not
a defect that it is the printed number rather than the PDF's — the two pipelines only have to
compute the **same** key, and the footer is the only thing both of them see.

# How it fits together

The `pdf_extract` stays author-written, because the page number is read from the footer and that
is geometry; the indicators' `text_filter` and `deserialize` are the engine's (`esg` and
`esg_indicator`), and the key that ties them to this page is the cell
`fund: {kind: page_promise, field: ...}`:

```python
import carryover

carry = carryover.PageCarryover("esg-fund")

def pdf_extract_product(page):
    lines = pdflines_from_pagedict(page)
    number = carryover.page_number(lines, FOOT)
    return [PdfBlock(BLOCK, {"page": number}, name)]

pipelines = {
    # the form's page, which has the name: it deposits
    "esg_fund": Pipeline(pdf_extract_product, text_filter_product, carry.deposit),
    # the indicators' page, which does not have the name: the engine resolves it
    "esg_indicators": Pipeline(pdf_extract_section),
}
```

In `algorithms_schedule.csv` the two classes do **not** need to be in two steps when the key is
computed: the engine resolves it at the end of the job, not the `text_filter`. With `nearest` —
which is now the cell `fund: {kind: nearest_page}` of `labelled_assets` — they do, because there it
is the `text_filter` that searches among what earlier pages left, and `filter_data` only carries the
results of **closed** steps.

# The two forms, which are now two cells of the engine

| | how it is resolved | where it is written |
|---|---|---|
| the key is **computed** | by the **engine**, at the end of the job | `fund: {kind: page_promise, field: ...}` of `esg` |
| the key is **searched** among those left earlier | by the **`text_filter`** | `fund: {kind: nearest_page, field: ...}` of `labelled_assets` |

The first serves where the distance between the two pages is a constant of the format —
FINECO-EN23@IR and AMUNDI-EN24, where the name is on the page immediately before. The second where
it **varies**: on UBS-EN23 between a sub-fund's title and its statement of net assets there are one,
two, three or four pages, because the management commentary and the three-year table sit in
between.

All that stays here is the **deposit**, plus `page_number`, which reads the number from the footer:
the resolution, in both forms, is the engine's.

"""

from freeports import log
from freeports.utils.pdf_extract import PdfLineSelection


def page_number(lines, selection=None):
    """The number printed on the page, or `None` if the page carries none.

    `selection` is the footer's selection, which every format writes its own way. By default the two
    strips at the bottom of the page — left and right — are looked at, which is where the formats of
    the collection put the number when they do not centre it.

    Of the selected lines **the lowest one that is a number** is taken: a footer often carries the
    fund's name or the date as well, and discarding what is not a number costs less than describing
    every format's footer.
    """
    if selection is None:
        selection = PdfLineSelection.area(
            0.0, 780.0, 150.0, 1e6
        ) | PdfLineSelection.area(450.0, 780.0, 1e6, 1e6)
    candidates = sorted(selection.select(lines), key=lambda line: line.bbox[1])
    for line in reversed(candidates):
        text = line.text.strip()
        if text.isdigit():
            return int(text)
    log.debug(
        "this page carries no printed page number: nothing can be carried over from it"
    )
    return None


#: The key of a block's metadata holding the printed page number: the same one the engine reads.
PAGE_KEY = "page"


class PageCarryover:
    """The value a page leaves to one a few pages later: here, the **deposit**.

    Whoever finds it again is the engine — `fund: {kind: page_promise}` of `esg`, or
    `fund: {kind: nearest_page}` of `labelled_assets` — and that is also where the distance between
    the two pages lives. This object writes the key and nothing else.

    ```python
    carry = carryover.PageCarryover("esg-fund")
    ```

    Like `Carryover`, it is built **once per format** and both pipelines use it: the promise's
    identifier is written in one place only, and the two pages cannot call it two different ways.
    """

    def __init__(self, field):
        """`field` names the datum carried, and is the prefix of the promise's key."""
        if not field:
            raise ValueError("a carryover with no field would carry nothing")
        self.field = field

    def __repr__(self):
        """The form that rebuilds it, as a format writes it."""
        return "PageCarryover({!r})".format(self.field)

    def promise_id(self, page):
        """The identifier, written here and nowhere else.

        It holds **within a job**, like every promise: two documents of the same run carrying the
        same printed page are two different jobs and do not see each other.
        """
        return "{}-page-{}".format(self.field, page)

    def deposit(self, block):
        """The first page's `deserialize`: the promise it leaves to the next one.

        It is passed as it is as a deserializer — `deserialize=carry.deposit` — because a dictionary
        is the shape in which the engine recognises promises. The value is the block's content, which
        is the product name as the `text_filter` cleaned it.
        """
        page = block.metadata.get(PAGE_KEY)
        if page is None:
            log.error(
                "a block with no '{}' cannot leave anything to the next page: it is dropped".format(PAGE_KEY),
                page_key=PAGE_KEY,
            )
            return {}
        return {self.promise_id(page): str(block.content).strip()}
