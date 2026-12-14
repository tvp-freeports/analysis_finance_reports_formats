"""The **annex** of MEDIOLANUM-ES24.B: the SFDR periodic disclosure, in a file of its own.

This is not a format. It is the second file of the same report — the periodic disclosure the
regulation requires as an attachment — and it is read in **the same job** as the main document:
`freeports -f MEDIOLANUM-ES24.B -i report.pdf -i annex.pdf`. The pages of the two files are
classified one document at a time and then scheduled over their union, so the annex's step sees
what the main document's steps have extracted. Until 2026-09-26 it was instead a separate format,
`MEDIOLANUM-ES24.Bax`: a separate format cannot sit in the same job as the document it belongs to,
because a job has **one** format, and that is why the merge had to be made.

**No file of this annex exists**, neither among the test documents nor among the 905 of the
collection. The wiring is therefore what the text of the Spanish annex leads one to expect, and it
must be checked the day such a report arrives. Two things set it apart from the SFDR pages of the
other formats, and are why its product pipe is Python:

- the product name **wraps** in the right-hand column of the header, and the native labelled-value
  reader returns one block per line without joining them: the format writes the pipe itself, as
  FINECO-EN23@IR does;
- the fund is **not declared by the annex**: the cover of the main document declares it, and here
  the product name only serves to check that the two speak of the same sub-fund
  (`funds_from="declared"`). While it was a format of its own the annex declared the fund by
  itself, and could not do otherwise: no other page of its job named it.
"""

import sfdr
from freeports.core import PdfBlock
from freeports.utils.pdf_extract import PdfLineSelection, pdflines_from_pagedict

#: The right-hand column of the header, between the reference to the regulation and the identifier.
product_set = PdfLineSelection.area_from_bounds(
    x0=PdfLineSelection.text("significa una inversión"),
    x1=1e6,
    y0=PdfLineSelection.text("eglamento (UE) 2020/852"),
    y1=PdfLineSelection.text("dentificador de entidad"),
) & PdfLineSelection(font="calibri")


def pdf_extract_product(page):
    """The lines of the product name, top to bottom, in a single block."""
    lines = pdflines_from_pagedict(page)
    selected = sorted(product_set.select(lines), key=lambda line: line.bbox[1])
    name = "".join(line.text for line in selected)
    return [PdfBlock(sfdr.PRODUCT_BLOCK, {}, name)] if name.strip() else []
