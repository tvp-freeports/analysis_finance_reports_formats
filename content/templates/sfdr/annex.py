"""The SFDR periodic disclosure, one language at a time.

The form is the **annex of the European regulation**: the question, the two labels, the two options
on the line below, the title, the product label and its prefix are the same words in every report
written in that language, not a choice of the format. The engine knows those words:
`PdfExtractSfdrSignStandard`, `PdfExtractLabelledColumnStandard` and `TextFilterSfdrSignStandard`
take them from `language=`, as the YAML algorithm `sfdr_annex` does. This class therefore carries
only the name of the language, and the product label for the two `PdfExtractLabelledValueStandard`
pipes, which do not know a language.

What **does remain the format's** is the typography — which recogniser is needed, which glyphs are a
mark — and for that there are the parameters of `PdfExtractSfdrSignStandard`, which this class
passes through as they are.

# How it fits together

```python
import sfdr

pipelines = {
    "sfdr_classification": sfdr.ITALIAN.pipeline(),
}
```

and when a page departs from it, only what changes is passed:

```python
sfdr.ENGLISH.pipeline(title="pursuant to Article", funds_from="declared")
```

# Why two pipes and not one

The mark and the product name are **two data on the same page**, not two pieces of the same datum:
the first is geometry, the second a line of text with a label in front. They are therefore two pipes
of the `pdf_extract` segment, and the `text_filter` brings them together — it receives the blocks of
every pipe of its pipeline, so nothing else is needed. In particular **no promise is needed**: a
promise is for a datum on another page, and here nothing crosses the page.
"""

from freeports.core import Pipeline
from freeports.standard_funcs.deserialize import DeserializeSfdrArticleStandard
from freeports.standard_funcs.pdf_extract import (
    PdfExtractLabelledColumnStandard,
    PdfExtractLabelledValueStandard,
    PdfExtractSfdrSignStandard,
)
from freeports.standard_funcs.text_filter import TextFilterSfdrSignStandard
from freeports.utils.pdf_extract import LabelledValueWhere, PdfLineSelection, Take

#: The block type the product name reaches the `text_filter` with. It is the default
#: `TextFilterSfdrSignStandard` expects, so neither side needs to name it.
PRODUCT_BLOCK = "FUND_NAME"

#: Any line not made of spaces only.
#:
#: In the European forms lines of spaces only are everywhere, and they sit **between** the label and
#: its value: without this subtraction, `Product name:` on FINECO-EN23 takes as the product name a
#: one-character line, the space. The engine's text predicate is a substring with anchors and not a
#: regex, so the lengths are written one by one instead of `^ +$`.
NOT_BLANK = PdfLineSelection.area(0.0, 0.0, 1e6, 1e6)
for _spaces in range(1, 7):
    NOT_BLANK = NOT_BLANK / PdfLineSelection.text("^" + " " * _spaces + "$")


def _selection(anchors):
    """A selection from one anchor or from an alternative of anchors."""
    if isinstance(anchors, str):
        anchors = (anchors,)
    selection = None
    for anchor in anchors:
        one = PdfLineSelection.text(anchor)
        selection = one if selection is None else selection | one
    if selection is None:
        raise ValueError("an anchor with no text would select every line of the page")
    return selection


class Annex:
    """The periodic disclosure in one language: the language for the engine, and the product label."""

    def __init__(self, language, *, product):
        """`language` is the form's language for the engine, `product` the product's label."""
        self.language = language
        self.product = product

    def sign(self, **overrides):
        """The mark's pipe. Every parameter of `PdfExtractSfdrSignStandard` can be overridden.

        The anchors left out are the language's words; those passed — as text, `question="…"`,
        `title=("…", "…")`, or as a selection — replace them.
        """
        return PdfExtractSfdrSignStandard(language=self.language, **overrides)

    def product_pipes(self, product=None):
        """The product name's pipes, and there are **two** because there are two layouts.

        Measured on the same document, FINECO-EN23@LUX:

        - p223 writes `Product name : CoRe Series - Bond 6M Fineco AM Fund` on **one line**, and
          then the value is the label's line (`ON_LINE`);
        - p197 writes `Product name:` in bold and the name **beside it**, as a line of its own, and
          then the value is to the right (`RIGHT`) — skipping the lines of spaces in between.

        Both run on every page, in this order, and the `text_filter` takes **the first block that,
        once the label is removed, is not empty**: where the first layout is not the right one its
        pipe brings down the label alone, which reduces to nothing, and the second answers.
        `take=ALL` and not `FIRST` because a pipe finding nothing here is normal, not a defect of
        the page.
        """
        label = _selection(product or self.product)
        # Two line heights to the right of the label, and no further: the product name starts
        # where the label ends, while the legal entity identifier — which sits on the same band
        # and has the same shape — starts a hundred and fifty points further on.
        return (
            PdfExtractLabelledValueStandard(
                label,
                PRODUCT_BLOCK,
                "fund",
                where=LabelledValueWhere.ON_LINE,
                take=Take.ALL,
            ),
            PdfExtractLabelledValueStandard(
                label,
                PRODUCT_BLOCK,
                "fund",
                where=LabelledValueWhere.RIGHT.reach(2.0),
                value=NOT_BLANK,
                take=Take.ALL,
            ),
        )

    def joined_pipes(self, product=None, identifier=None, band=None, prepend=""):
        """The single pipe that reads a **wrapped** name, in the label's column.

        Five formats out of seven write the name over several lines or in several fragments, and the
        two pipes of `product_pipes` bring down only its first piece. This one replaces them with a
        single pipe: the label's column, from its line down to the first hold that closes the block.
        """
        return (
            PdfExtractLabelledColumnStandard(
                product,
                identifier,
                band,
                language=self.language,
                prepend=prepend,
            ),
        )

    def pipeline(
        self,
        *,
        product=None,
        product_pipes=None,
        product_prefix=None,
        product_column=None,
        funds_from="holdings",
        also_deserialize=(),
        **overrides,
    ):
        """The whole pipeline: the pipes, the filter that brings them together, the cast.

        `product_pipes` replaces the two default pipes entirely, and serves the format whose product
        name **wraps**: `PdfExtractLabelledValueStandard` returns one block per line and does not
        join them, so that case wants a pipe written by the format. It only has to emit blocks of
        type `PRODUCT_BLOCK`.

        `product_column` chooses the column reader of `joined_pipes` instead of the two default
        pipes: it is what is needed where the name wraps, or where the PDF breaks it into fragments
        that neither of the two pipes joins. It is a dictionary with what the format changes —
        `identifier`, `band`, `prepend` — and `{}` takes everything as it is.

        `product_prefix` left out is the language's prefix.

        `funds_from` says which sub-funds may have an article. `"holdings"`, the default, are those
        of the holdings of an earlier step of the job. `"declared"` are all those an earlier step
        has declared, and serves the annex that is a document of its own: there the holdings can
        only promise the sub-fund, and promises are resolved later.

        `also_deserialize` adds deserializers beside the article's.
        """
        if product_pipes is None and product_column is not None:
            product_pipes = self.joined_pipes(product, **product_column)
        text_filter = TextFilterSfdrSignStandard(
            product_prefix, language=self.language, funds_from=funds_from
        )
        return Pipeline(
            (self.sign(**overrides),)
            + tuple(
                product_pipes
                if product_pipes is not None
                else self.product_pipes(product)
            ),
            text_filter,
            (DeserializeSfdrArticleStandard(),) + tuple(also_deserialize),
        )
