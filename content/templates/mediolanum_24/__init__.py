"""The investment managers section of the 2024 Mediolanum reports, in English and Italian.

Why this is Python, and a template of this repository rather than an engine algorithm: it is the
geometry of one family of documents, not the logic of a data type. The section is a table running
over several pages, with the management company at the top of the first one; its body starts at a
fixed column edge (x = 190), and the pages between its first and its last carry no heading of their
own. `compute_page_class` gives those middle pages their class; the reading is in `inv_managers`,
and each format only states the texts that open and close the section in its own document.
"""

from . import inv_managers

__all__ = ["compute_page_class", "inv_managers"]


def compute_page_class(classification):
    """The pages between the start and the end of the managers section, classed `inv_managers`.

    The middle pages carry nothing a page-by-page classifier could recognise; they are filled in here,
    where the whole document's classification is visible at once.
    """
    in_section = False
    for i, val in enumerate(classification):
        if in_section and val is None:
            classification[i] = "inv_managers"
        elif val == "inv_managers_begin":
            in_section = True
        elif val == "inv_managers_end":
            in_section = False
    return classification
