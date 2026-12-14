"""Carrying a value by page number: the value a page leaves to one a few pages later.

Of this package **only this remains**. The other three parts — gathering into a single statement
the bare blocks several labelled-value pipes leave on a page, carrying an amount from the first page
to the second by pairing them on the sub-fund's name, and assigning the statement to the document's
only sub-fund — moved to the engine on 2026-10-05 and are now written in
`content/algorithms/semistructured/args/`:

| what it did | how it is written now |
|---|---|
| `Record(fund="FUND_NAME", ...)` | the `gather` cell of `labelled_assets` (`text_filter`) |
| `Carryover("tot_assets").deposit` | the `carryover_deposit` algorithm (`deserialize`) |
| `Carryover("tot_assets").resume` | the `resume` cell of `labelled_assets` |
| `sole_fund(filter_data)` | the cell `fund: {kind: sole_if_absent}` |
| `DeserializerAssetsStandard(...)` | the `assets` algorithm, with `amount_cast` and `date_cast` |

`PageCarryover` and `page_number` stay here because an **author-written** `pdf_extract` calls them:
the page number is read from the footer, and the footer is geometry the native labelled-value
reader does not cover yet. Three formats use them — UBS-EN23 (two vehicles), AMUNDI-EN24 and
FINECO-EN23@IR — and all from the same side: the product name at the top of the European periodic
disclosure, and the indicators on the next page.

The `nearest` form is no longer needed from Python: UBS-EN23's assets `text_filter` now asks the
engine for it, with the cell `fund: {kind: nearest_page}`.
"""

from .page import PageCarryover, page_number

__all__ = [
    "PageCarryover",
    "page_number",
]
