"""EURIZON-EN23: the mergers and renamings among the events of the period.

Why the mergers are Python: each merger table is introduced by `The following Sub-Funds have been
merged on <date>:` and pairs the absorbed sub-fund (first column) with the absorbing one (fifth
column), but **the two name columns wrap independently**: a long name breaks over two or three
lines in one column while its partner fits on one line in the other, and which of the two is the
better-divided one changes from table to table. The rows are rebuilt by taking the column that
groups cleanly and attaching to each of its names the lines of the other column that fall within
its height (`create_text_from_table`).

A table may also **continue on the next page** without repeating the sentence that dates it. The
date of that tail arrives as a promise keyed by the previous page's printed number
(`date-merging-endpage-<n>`), which `text_filter_last_date` keeps from the last sentence of the
page before. Some pages are known not to hold such a tail — the page opening the events chapter,
and the investment-policy amendments — and are skipped.

The renamings are a sentence of prose, `The Sub-Fund <old> was renamed <new> on <date>`, read by
`pdf_extract_renaming` and `text_filter_renaming`. They live here because they produce the same
block shape as the mergers and share their `deserialize`; the sentence itself is nothing the
engine's `renaming` algorithm could not read with its `sentence` form, which came later, so this
part is a candidate for promotion.
"""

from freeports.utils.pdf_extract import PdfLineSelection, pdflines_from_pagedict
from freeports.interfaces.pdf_blks import OnePdfBlockType
from freeports.interfaces.text_blks import OneTextBlockType
from freeports.utils.text_filter import MatchFund
from freeports.utils.pdf_extract import get_table_coordinates, get_groups
from freeports.core import PdfBlock, TextBlock, Promise
from freeports.utils.deserialize import deserialize_block_type, to_date_with_en_month
from freeports.output import FundRename, Fund
import re
from enum import Enum, auto


class TypeBlock(Enum):
    """`RENAME_ENTRY` is one merger table; `LAST_DATE` the date of the page's last one, for the next page."""
    LAST_DATE = auto()
    RENAME_ENTRY = auto()


def create_text_from_table(well_divided, not_divided, groups):
    """The names of the two columns, row by row, when only one of them wraps legibly.

    `well_divided` is the column whose lines group cleanly (`groups` says which name each line belongs
    to); `not_divided` is the other one, consumed in order: to each name of the first column are
    attached the lines of the second whose centre falls within its height, measured symmetrically
    from the name's centre. Returns the two lists of texts, in the same order.
    """
    text_well_divided = []
    text_not_divided = []
    for g in sorted(set(groups)):
        group_g = sorted(
            [w for w, gg in zip(well_divided, groups) if gg == g],
            key=lambda line: line.bbox[1],
        )
        text_well_divided.append(" ".join((g.text for g in group_g)))
        y0 = group_g[0].bbox[1]
        y1 = group_g[-1].bbox[3]
        c = (y1 + y0) / 2.0
        first_not_divided = not_divided.pop(0)
        text_not_divided.append(first_not_divided.text)
        (_, not_divided_y0_begin, _, not_divided_y1_begin) = first_not_divided.bbox
        top = not_divided_y0_begin
        top_side = c - top
        bottom = top + 2.0 * top_side
        while len(not_divided) > 0:
            (_, not_divided_y0_end, _, not_divided_y1_end) = not_divided[0].bbox
            cc = (not_divided_y0_end + not_divided_y1_end) / 2.0
            if bottom > cc:
                text_not_divided[-1] += " " + not_divided.pop(0).text
            else:
                break
    return text_well_divided, text_not_divided


def pdf_extract(page):
    """The merger tables of the page, one per opening sentence, plus the one continuing from before.

    The part at the top of the page, before the first sentence, is the tail of a table started on the
    previous page — unless the page opens the events chapter or the investment-policy amendments — and
    its date is a promise. When the page has at least one sentence of its own, the last one is also
    left in a `LAST_DATE` block for the page that follows.
    """
    lines = pdflines_from_pagedict(page)
    opening_statements = PdfLineSelection.text(
        "The following Sub-Funds have been merged on"
    ).select(lines)
    res = []
    n_page = int(
        PdfLineSelection(
            font="frutiger-light", font_size=(7.5, 8.2), area=(0.0, 790, 1e6, 1e6)
        )
        .select(lines)[0]
        .text
    )
    previous_page = n_page - 1
    last_date_md = {"n_page": n_page}
    last_date_content = None
    for i in range(-1, len(opening_statements)):
        if i == -1:
            # BEGIN FROM PREVIOUS PAGE
            begin_page = PdfLineSelection.text("EVENTS OCCURRED DURING THE").select(
                lines
            )
            amended = PdfLineSelection(
                text="amended", area=(0.0, 0.0, 1e6, 95.0)
            ).select(lines)
            policy = PdfLineSelection(
                text="Investment policy", area=(0.0, 0.0, 1e6, 250.0)
            ).select(lines)
            if begin_page or (amended and policy):
                continue
            top = 0.0
            last_date_content = Promise(f"date-merging-endpage-{previous_page}")
        else:
            top = opening_statements[i].bbox[3]
            last_date_content = opening_statements[i].text
        try:
            btm = opening_statements[i + 1].bbox[1]
        except IndexError:
            uf = PdfLineSelection.text("UNFUNDED COMMITMENTS").select(lines)
            se = PdfLineSelection.text("SUBSEQUENT EVENTS").select(lines)
            if len(uf) > 0:
                btm = uf[0].bbox[1]
            elif len(se) > 0:
                btm = se[0].bbox[1]
            else:
                btm = 800

        table = PdfLineSelection(
            font="frutiger-light", area=(0.0, top, 1e6, btm)
        ).select(lines)
        _, cols = zip(*get_table_coordinates(table))
        # Blank lines carry no name.  They are the indentation of the bullet lists that a
        # subsequent-events page carries when it has no merger table at all, and taken as names
        # they make an empty page look like a table of three old names against one new one.
        old_names = [line for line, c in zip(table, cols) if c == 0 and line.text.strip()]
        new_names = [line for line, c in zip(table, cols) if c == 4 and line.text.strip()]
        if i == -1 and len(new_names) == 0:
            return []
        threshold = 17
        gn = get_groups(new_names, threshold)
        go = get_groups(old_names, threshold)

        if len(set(gn)) > len(set(go)):
            text_new_names, text_old_names = create_text_from_table(
                new_names, old_names, gn
            )
        else:
            text_old_names, text_new_names = create_text_from_table(
                old_names, new_names, go
            )
        # (_,y0,_,y1)=old_names[0].bbox
        # text_new_names=[]
        # text_old_names=[]
        # for o in old_names:
        #     text_old_names.append(o.text)
        #     (_,y0,_,y1)=o.bbox
        #     c=(y1+y0)/2.0
        #     new_first=new_names.pop(0)
        #     text_new_names.append(new_first.text)
        #     (_,new_y0_begin,_,new_y1_begin)=new_first.bbox
        #     top=new_y0_begin
        #     top_side=c-top
        #     bottom=top+2.0*top_side
        #     while len(new_names) > 0:
        #         (_,new_y0_end,_,new_y1_end)=new_names[0].bbox
        #         cc=(new_y0_end+new_y1_end)/2.0
        #         if bottom>cc:
        #             text_new_names[-1]+=" "+new_names.pop(0).text
        #         else:
        #             break
        res.append(
            PdfBlock(
                TypeBlock.RENAME_ENTRY.name,
                {"old_names": text_old_names, "new_names": text_new_names},
                last_date_content,
            )
        )
    if last_date_content is not None and not isinstance(last_date_content, Promise):
        res.append(PdfBlock(TypeBlock.LAST_DATE.name, last_date_md, last_date_content))
    return res


merging_regex = re.compile("The following Sub-Funds have been merged on (.+):")


def text_filter(pdf_blks, filter_data):
    """One merger per pair of names, when the absorbing name is a sub-fund of the document."""
    funds = set(
        map(
            lambda x: MatchFund(name=x.name),
            filter(lambda x: isinstance(x, Fund), filter_data),
        )
    )
    res = []
    for blk in pdf_blks:
        if blk.type_block == TypeBlock.RENAME_ENTRY.name:
            if isinstance(blk.content, Promise):
                date_text = blk.content
            else:
                date_text = merging_regex.search(blk.content).group(1)
            for o, n in zip(blk.metadata["old_names"], blk.metadata["new_names"]):
                current_name = MatchFund(name=n)
                if current_name in funds:
                    res.append(
                        TextBlock(
                            TypeBlock.RENAME_ENTRY.name,
                            {
                                "old_name": o,
                                "current_name": current_name.name,
                                "date": date_text,
                            },
                            blk,
                        )
                    )
    return res


def text_filter_last_date(pdf_blks, filter_data):
    """The date of the page's last merger sentence, with the page number it is promised under."""
    try:
        blk = next(filter(lambda x: x.type_block == TypeBlock.LAST_DATE.name, pdf_blks))
    except StopIteration:
        return []
    m = merging_regex.search(blk.content)
    if not m:
        return []
    date_text = m.group(1)
    return [
        TextBlock.from_content(
            TypeBlock.LAST_DATE.name, {"n_page": blk.metadata["n_page"]}, date_text
        )
    ]


def pdf_extract_renaming(page):
    """The text between the events heading and the `Merging Sub-Fund` table, as one block."""
    lines = pdflines_from_pagedict(page)
    selected = (
        PdfLineSelection.area_from_bounds(
            x0=0.0,
            y0=PdfLineSelection.text("EVENTS OCCURRED DURING THE PERIOD"),
            x1=1e6,
            y1=PdfLineSelection(font="frutiger-black", text="Merging Sub-Fund"),
        )
        & PdfLineSelection.font("frutiger-light")
    ).select(lines)
    text = " ".join([x.text for x in selected])

    return [PdfBlock(OnePdfBlockType.RELEVANT_BLOCK.name, {}, text)]


renaming_regex = re.compile(
    "The Sub-Fund (.+?) was renamed (.+?) on ([0-9]+[^,]+?[0-9]+)"
)


def text_filter_renaming(pdf_blks, filter_data):
    """The renaming written in the prose, when the new name is a sub-fund of the document."""
    if len(pdf_blks) == 0:
        return []
    funds = set(
        map(
            lambda x: MatchFund(name=x.name),
            filter(lambda x: isinstance(x, Fund), filter_data),
        )
    )
    m = renaming_regex.search(pdf_blks[0].content)
    if not m:
        return []
    old_name = m.group(1)
    current_name = MatchFund(name=m.group(2))
    date = m.group(3)
    if current_name in funds:
        return [
            TextBlock(
                OneTextBlockType.RELEVANT_BLOCK.name,
                {"old_name": old_name, "current_name": current_name.name, "date": date},
                pdf_blks[0],
            )
        ]
    return []


@deserialize_block_type(TypeBlock.RENAME_ENTRY.name)
def deserialize(txt_blk):
    """The renaming; its date is a promise when the table continues from the previous page."""
    md = {**txt_blk.metadata}
    return FundRename(
        old_name=md["old_name"],
        current_name=md["current_name"],
        date=to_date_with_en_month(md["date"])
        if not isinstance(md["date"], Promise)
        else md["date"],
    )


@deserialize_block_type(TypeBlock.LAST_DATE.name)
def deserialize_last_date(txt_blk):
    """The date that keeps the next page's promise."""
    n_page = txt_blk.metadata["n_page"]
    return {f"date-merging-endpage-{n_page}": to_date_with_en_month(txt_blk.content)}
