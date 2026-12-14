"""MEDIOLANUM-EN24: the management company and the investment managers.

The whole reading belongs to the `mediolanum_24` template, shared with MEDIOLANUM-IT24.A: what
changes here are only the two texts that open and close the section in this document,
`DELEGATE INV…` and `TRUSTEE`. Why the template is Python is explained in its own docstring.
"""

from freeports.core import Pipeline
import mediolanum_24

compute_page_class = mediolanum_24.compute_page_class

pipelines = {
    "inv_managers_begin": Pipeline(
        pdf_extract=mediolanum_24.inv_managers.PdfExtractBeginPage("^DELEGATE INV"),
        text_filter=mediolanum_24.inv_managers.text_filter_begin_page,
        deserialize=(
            mediolanum_24.inv_managers.deserialize,
            mediolanum_24.inv_managers.deserialize_fund,
            mediolanum_24.inv_managers.deserialize_manco,
        ),
    ),
    "inv_managers": Pipeline(
        pdf_extract=mediolanum_24.inv_managers.pdf_extract,
        text_filter=mediolanum_24.inv_managers.text_filter,
        deserialize=(
            mediolanum_24.inv_managers.deserialize,
            mediolanum_24.inv_managers.deserialize_fund,
        ),
    ),
    "inv_managers_end": Pipeline(
        pdf_extract=mediolanum_24.inv_managers.PdfExtractEndPage("^TRUSTEE"),
        text_filter=mediolanum_24.inv_managers.text_filter,
        deserialize=(
            mediolanum_24.inv_managers.deserialize,
            mediolanum_24.inv_managers.deserialize_fund,
        ),
    ),
}
