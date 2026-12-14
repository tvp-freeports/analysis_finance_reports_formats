"""`R30`: l'annesso è un documento a sé, e il suo articolo vale solo se il fondo coincide.

Non esiste nessun file dell'annesso di MEDIOLANUM-ES24.B — né fra i documenti di prova né fra i 905
della raccolta — quindi la ricetta `SF-7bis` non si può congelare su una pagina. Quello che **si
può** provare è il meccanismo, con i blocchi costruiti a mano: è lo stesso tubo del motore che gira
in produzione, `TextFilterSfdrSignStandard` con `funds_from="declared"`, costruito dalla pipeline del
template, e i due esiti che si leggono qui sono questi — il fondo coincide, la riga si scrive; il
fondo non coincide, la riga non si scrive. Che cosa il motore dica quando la scarta lo provano i suoi
test.
"""

import pytest

from freeports.core import PdfBlock, Promise
from freeports.interfaces.pdf_blks import ResultStandardExtraction
from freeports.interfaces.text_blks import ResultStandardFiltering
from freeports.output import Equity, Fund, FundAssets
from freeports.consts import Currency

import sfdr

#: Come la copertina del documento principale scrive il comparto.
FUND = "MEDIOLANUM ACTIVO S.A. SICAV"


def sign_blocks(name, answer="negative"):
    """I blocchi che il `pdf_extract` dell'annesso porta al filtro: il segno e il nome del prodotto."""
    return [
        PdfBlock(ResultStandardExtraction.SFDR_ARTICLE.name, {"answer": answer}, ""),
        PdfBlock(sfdr.PRODUCT_BLOCK, {}, name),
    ]


def equity(fund):
    return Equity(
        company="Apple Inc",
        company_match="Apple Inc",
        fund=fund,
        market_value=100.0,
        currency=Currency.EUR,
    )


@pytest.fixture
def annex_filter():
    """Il `text_filter` dell'annesso, com'è costruito dalla pipeline del formato."""
    (pipe,) = sfdr.SPANISH.pipeline(product_prefix=[], funds_from="declared").text_filter
    return pipe


class TestWhatCountsAsDeclared:
    """Che cosa conta come «fondo già dichiarato da questo job»."""

    def test_a_fund_declared_by_a_page_counts(self, annex_filter):
        assert len(annex_filter(sign_blocks(FUND), [Fund(name=FUND)])) == 1

    def test_an_investment_names_its_fund_too(self, annex_filter):
        assert len(annex_filter(sign_blocks(FUND), [equity(FUND)])) == 1

    def test_any_result_carrying_a_written_fund_counts(self, annex_filter):
        assets = FundAssets(
            fund=FUND, tot_assets=3.0, liabilities=1.0, net_assets=2.0, currency=Currency.EUR
        )
        assert len(annex_filter(sign_blocks(FUND), [assets])) == 1

    def test_the_two_spellings_of_one_fund_still_coincide(self, annex_filter):
        blocks = annex_filter(sign_blocks("Mediolanum Activo, S.A. SICAV"), [Fund(name=FUND)])
        assert len(blocks) == 1

    def test_a_promised_name_is_not_a_name(self, annex_filter):
        assert annex_filter(sign_blocks(FUND), [Fund(name=Promise("title document"))]) == []


class TestTheAnnexOfTheSameReport:
    """Il fondo coincide: la riga si scrive."""

    def test_the_article_is_read(self, annex_filter):
        blocks = annex_filter(sign_blocks(FUND), [Fund(name=FUND)])
        assert [block.type_block for block in blocks] == [
            ResultStandardFiltering.SFDR_ARTICLE.name
        ]
        assert blocks[0].content == FUND

    def test_the_article_read_is_the_one_the_tick_says(self, annex_filter):
        article = annex_filter(sign_blocks(FUND, "affirmative"), [Fund(name=FUND)])[0].metadata[
            "article"
        ]
        negative = annex_filter(sign_blocks(FUND, "negative"), [Fund(name=FUND)])[0].metadata[
            "article"
        ]
        assert article != negative


class TestTheAnnexOfAnotherFund:
    """Il fondo non coincide: la riga non si scrive."""

    def test_the_article_is_dropped(self, annex_filter):
        assert annex_filter(sign_blocks("MEDIOLANUM PREMIER"), [Fund(name=FUND)]) == []

    def test_the_other_funds_of_the_job_do_not_rescue_it(self, annex_filter):
        data = [Fund(name=FUND), equity(FUND), Fund(name="MEDIOLANUM BASE")]
        assert len(annex_filter(sign_blocks("MEDIOLANUM PREMIER"), data)) == 0
        assert len(annex_filter(sign_blocks("MEDIOLANUM BASE"), data)) == 1


class TestTheAnnexPassedAlone:
    """Nessun fondo dichiarato: niente si scrive."""

    def test_nothing_is_written(self, annex_filter):
        assert annex_filter(sign_blocks(FUND), []) == []

    def test_a_page_with_no_tick_stays_empty(self, annex_filter):
        assert annex_filter([PdfBlock(sfdr.PRODUCT_BLOCK, {}, FUND)], [Fund(name=FUND)]) == []
