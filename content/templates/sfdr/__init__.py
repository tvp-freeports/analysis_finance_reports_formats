"""The formats' side of the SFDR periodic disclosure: one language at a time.

`PdfExtractSfdrSignStandard` reads **the mark in the check box** and assigns it by position. How the
question and the two labels are written are words of the European annex and of its language, and
the engine knows them for the four ready languages: this package asks for them by name. The
languages carry each other's measure:

| | question | labels | line below |
|---|---|---|---|
| `ITALIAN` | *aveva un obiettivo di investimento sostenibile* | `Sì` · `No` | *Ha effettuato…* · *Ha promosso…* |
| `ENGLISH` | *have a sustainable investment objective* | `Yes` · `No` (and `Oui` · `Non`) | *It made…* · *…promoted Environmental…* |
| `SPANISH` | *tenía un objetivo de inversión sostenible* | `Sí` · `No` | *Realizó…* · *…promovía características…* |
| `FRENCH` | *avait-il un objectif d'investissement durable* | `Oui` · `Non` | *Il a réalisé…* · *…a promu des caractéristiques…* |

`ENGLISH` also carries `Oui`/`Non` among its labels, and it is not an oversight: **a single
AMUNDI-EN24 report writes the labels in French on two forms out of a hundred and three**, with the
question in English. That is why labels are **measured** and not deduced from the document's
language.

`SPANISH` has no document to try it on: it serves the **annex** of `MEDIOLANUM-ES24.B`, and no file
of that annex exists either in the tests or among the 905 of the collection. It is here so that the
work need not be redone the day one arrives, and its words come from the text of the annex, not
from a measured page — **which is exactly what makes it to be checked**.

The annex also has a rule of its own: it is a document of its own, so the article is written **only
if the fund matches** the one the main document of the same job declared. The parameter
`funds_from="declared"` of `Annex.pipeline` asks for it.
"""

from .annex import PRODUCT_BLOCK, Annex

#: Italian — measured on ARCA-IT24 p45 and ANIMA_SGR-IT24.
ITALIAN = Annex("ITALIAN", product="Nome del prodotto")

#: English — measured on UBS-EN23, KAIROS-EN23, FINECO-EN23@IR e @LUX, ASTERIA-EN24,
#: DANSKEINVEST-EN24, CARNE-EN23, ANIMA-EN23, AMUNDI-EN24.
ENGLISH = Annex("ENGLISH", product="Product name")

#: Spanish — **not measured on any document**: see the package docstring.
SPANISH = Annex("SPANISH", product="Nombre del producto")

#: French — the labels are measured (AMUNDI-EN24 p777), the rest is not: no document of the
#: collection carries the form **entirely** in French.
FRENCH = Annex("FRENCH", product="Nom du produit")

__all__ = [
    "PRODUCT_BLOCK",
    "Annex",
    "ENGLISH",
    "FRENCH",
    "ITALIAN",
    "SPANISH",
]
