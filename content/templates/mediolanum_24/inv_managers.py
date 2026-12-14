"""The reading of the Mediolanum investment managers section, shared by several formats.

Each row of the table is a manager followed, in brackets, by the sub-funds it manages; a bracket
may run over several lines. The rows are found by the tabulariser over a single declared column,
and the lines of one entry are tied together by their vertical gaps. Two details of the layout
need the hand-written reading:

* the note references are superscripts glued to what they qualify, and must be removed — but the
  ordinals of the addresses (`4`+`th Floor`) are superscripts in the same font, and stay
  (`without_note_references`);
* on the first page the part above the section heading is the management company, which also
  takes, as manager, the sub-funds that no delegate on any page has claimed.
"""

from freeports.interfaces.pdf_blks import ResultStandardExtraction
from freeports.utils.pdf_extract import (
    pdflines_from_pagedict,
    PdfLineSelection,
    TableConfig,
    ColumnConfig,
    get_table_coordinates,
    TablePosAlgorithm,
    get_groups,
)
from freeports.core import PdfBlock, TextBlock
from freeports.interfaces.text_blks import (
    StandardManagmentCompanyTextBlock,
    StandardInvestmentsMangerTextBlock,
    StandardFundTextBlock,
)
from freeports.utils.text_filter import MatchFund
from freeports.standard_funcs.deserialize import (
    DeserializerFundStandard,
    DeserializerManagmentCompanyStandard,
    DeserializerInvestmentsManagerStandard,
)
from freeports.output import Fund, InvestmentsManager

LEFT = 190.0
RIGHT = 1e6
table_cfg = TableConfig(ColumnConfig(limits=(LEFT, RIGHT)))

deselection = PdfLineSelection.text("^ $")

# The note references of this section are superscripts in a font of their own: the body of the
# table is 9.48 (9.6 on MEDIOLANUM-IT24.A's second document) and every reference is 6. Measured on
# the four pages of each of the three reports.
#
# They have to go, because a row is read by joining its lines and the reference ends up glued to
# what it qualifies: `Socially Responsible Investment Collection` plus the superscript `2*` is one
# fund in the report and two in the output, and `Blackrock Investment Management (UK) Limited`
# plus `6` is a manager whose name no other page spells that way.
#
# Small font is not enough to recognise one, because the **ordinals** of the addresses are
# superscripts in that same font — `4`+`th Floor`, `3`+`rd Floor` — and those belong to the text.
# What tells them apart is that a note reference carries no letter: it is digits, and sometimes an
# asterisk when a second note is stuck to the first.
NOTE_REFERENCE_SIZE = 7.0


def without_note_references(lines):
    """The lines of a row, less the superscript note references."""
    return [
        line
        for line in lines
        if line.font_size > NOTE_REFERENCE_SIZE or any(c.isalpha() for c in line.text)
    ]


def pdf_extract_body(
    body, type_block=ResultStandardExtraction.INVESTMENTS_MANAGER.name
):
    """The rows of the table, one block per row, with the group (the entry) each belongs to."""
    cs = get_table_coordinates(
        body,
        table_cfg,
        algorithm_flags=TablePosAlgorithm.USE_RULER_AREA
        | TablePosAlgorithm.USE_TEST_POS,
    )
    groups = get_groups(body, 15)
    rows, _ = zip(*cs)
    nrows = max(rows) + 1
    rows_info = []
    for r in range(nrows):
        rows_info.append(
            (
                next(iter(g for row, g in zip(rows, groups) if row == r)),
                "".join((line.text for row, line in zip(rows, body) if row == r)),
            )
        )
    return [PdfBlock(type_block, {"group": g}, text) for g, text in rows_info]


class PdfExtractBeginPage:
    """The first page of the section: the management company above the heading, managers below.

    `investments_manager_text` is the text of the section heading in that document.
    """

    def __init__(self, investments_manager_text):
        """The heading the managers section starts from."""
        self.investments_manager_text = investments_manager_text

    def __call__(self, page):
        """The management company's blocks, then the managers'."""
        lines = pdflines_from_pagedict(page)
        t = (
            PdfLineSelection.text(self.investments_manager_text)
            .select(lines)[0]
            .bbox[1]
            - 8.0
        )
        manco_selection = PdfLineSelection.area(LEFT, 70.0, RIGHT, t) / deselection
        b = 705.0
        body_selection = PdfLineSelection.area(LEFT, t, RIGHT, b) / deselection
        body = without_note_references(body_selection.select(lines))
        manco = without_note_references(manco_selection.select(lines))
        res = pdf_extract_body(manco, ResultStandardExtraction.MANAGEMENT_COMPANY.name)
        res.extend(
            pdf_extract_body(body, ResultStandardExtraction.INVESTMENTS_MANAGER.name)
        )
        return res


def pdf_extract(page):
    """A page in the middle of the section: the whole body band."""
    lines = pdflines_from_pagedict(page)
    t = 70.0
    b = 705.0
    body_selection = PdfLineSelection.area(LEFT, t, RIGHT, b) / deselection
    body = without_note_references(body_selection.select(lines))
    return pdf_extract_body(body)


class PdfExtractEndPage:
    """The last page of the section, which stops at the depositary's heading.

    `depositary_text` is the text of that heading in the document.
    """

    def __init__(self, depositary_text):
        """The heading the managers section ends at."""
        self.depositary_text = depositary_text

    def __call__(self, page):
        """The managers' blocks, from the top down to the depositary's heading."""
        lines = pdflines_from_pagedict(page)
        t = 70.0
        b = PdfLineSelection.text(self.depositary_text).select(lines)[0].bbox[1]
        body_selection = PdfLineSelection.area(LEFT, t, RIGHT, b) / deselection
        body = without_note_references(body_selection.select(lines))
        return pdf_extract_body(body, ResultStandardExtraction.INVESTMENTS_MANAGER.name)


def text_filter_with_subfunds(blocks, subfunds):
    """The managers managing at least one of `subfunds`, each with its sub-funds.

    The first line of each group is the manager's name; the bracket that follows, possibly over
    several lines, lists the sub-funds separated by commas. For a manager's sub-funds that are not in
    `subfunds`, the sub-fund block is added as well, so that they enter the document.
    """
    invs = {}
    invs_blks = {}
    current_group = None
    current_inv = None
    fund_line = False
    for rb in blocks:
        r = rb.content.strip()
        if current_group != rb.metadata["group"]:
            current_inv = r
            invs_blks[r] = rb
            current_group = rb.metadata["group"]
        elif r.startswith("("):
            current_fund = r.replace("(", "")
            fund_line = True
            if r.endswith(")"):
                invs[current_inv] = set(
                    (
                        MatchFund(name=s.replace("*", "").strip())
                        for s in current_fund.replace(")", "").split(",")
                    )
                )
                fund_line = False
        else:
            if fund_line:
                current_fund += " " + r
                if r.endswith(")"):
                    invs[current_inv] = set(
                        (
                            MatchFund(name=s.replace("*", "").strip())
                            for s in current_fund.replace(")", "").split(",")
                        )
                    )
                    fund_line = False
    res = []
    for i, s in invs.items():
        if not s.isdisjoint(subfunds):
            res.append(StandardInvestmentsMangerTextBlock.from_name(i, s))
            res.extend(
                [
                    StandardFundTextBlock.from_matched_fund(f)
                    for f in s
                    if f not in subfunds
                ]
            )
    return res


def text_filter(blocks, results):
    """The managers of a middle or last page, over the document's sub-funds."""
    funds = set(
        map(lambda x: MatchFund(x.name), filter(lambda x: isinstance(x, Fund), results))
    )
    return text_filter_with_subfunds(blocks, funds)


def text_filter_begin_page(blocks, results):
    """The managers and the management company of the first page, with the remainder.

    The management company is given every sub-fund of the document, plus those the managers name; as
    a manager it takes the sub-funds no other manager, on any page, has taken.
    """
    filter_funds = set(
        map(lambda x: MatchFund(x.name), filter(lambda x: isinstance(x, Fund), results))
    )
    inv_managers = list(filter(lambda x: isinstance(x, InvestmentsManager), results))
    a_subfunds = set([f for inv in inv_managers for f in inv.managed_funds])
    residual_funds = filter_funds - a_subfunds

    inv_blocks = [
        blk
        for blk in blocks
        if blk.type_block == ResultStandardExtraction.INVESTMENTS_MANAGER.name
    ]
    manco_blocks = [
        blk
        for blk in blocks
        if blk.type_block == ResultStandardExtraction.MANAGEMENT_COMPANY.name
    ]

    res_inv = text_filter_with_subfunds(inv_blocks, filter_funds)
    res_manco = text_filter_with_subfunds(manco_blocks, filter_funds)
    additional_a_subfunds = set(
        [
            MatchFund(name=s)
            for inv in res_inv
            if isinstance(inv, InvestmentsManager)
            for s in inv.metadata["funds"]
        ]
    )
    additional_manco_subfunds = set(
        [
            MatchFund(name=s)
            for inv in res_manco
            if isinstance(inv, InvestmentsManager)
            for s in inv.metadata["funds"]
        ]
    )

    funds_manco = residual_funds - additional_a_subfunds - additional_manco_subfunds

    res = res_inv
    res.extend(res_manco)
    res.extend(
        [
            TextBlock(
                ResultStandardExtraction.MANAGEMENT_COMPANY.name, r.metadata, r.content
            )
            for r in res_manco
        ]
    )
    res.append(StandardInvestmentsMangerTextBlock(manco_blocks[0], funds_manco))
    res.append(
        StandardManagmentCompanyTextBlock(
            manco_blocks[0],
            filter_funds.union(additional_a_subfunds).union(additional_manco_subfunds),
        )
    )
    return res


deserialize = DeserializerInvestmentsManagerStandard()

deserialize_manco = DeserializerManagmentCompanyStandard()

deserialize_fund = DeserializerFundStandard()
