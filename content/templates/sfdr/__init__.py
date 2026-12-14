"""`A3` dal lato dei formati: il modulo periodico SFDR, una lingua alla volta.

`PdfExtractSfdrSignStandard` legge **il segno nella casella** e lo assegna per posizione. Come
sono scritte la domanda e le due etichette sono parole dell'allegato europeo e della sua lingua, e
il motore le conosce per le quattro lingue pronte: questo pacchetto gliele chiede per nome. Le
lingue portano l'una la misura dell'altra:

| | domanda | etichette | riga sotto |
|---|---|---|---|
| `ITALIAN` | *aveva un obiettivo di investimento sostenibile* | `Sì` · `No` | *Ha effettuato…* · *Ha promosso…* |
| `ENGLISH` | *have a sustainable investment objective* | `Yes` · `No` (e `Oui` · `Non`) | *It made…* · *…promoted Environmental…* |
| `SPANISH` | *tenía un objetivo de inversión sostenible* | `Sí` · `No` | *Realizó…* · *…promovía características…* |
| `FRENCH` | *avait-il un objectif d'investissement durable* | `Oui` · `Non` | *Il a réalisé…* · *…a promu des caractéristiques…* |

`ENGLISH` porta anche `Oui`/`Non` fra le etichette, e non è una svista: **un solo rapporto
AMUNDI-EN24 scrive le etichette in francese su due moduli su centotré**, con la domanda in inglese.
È la ragione per cui il piano chiede etichette **misurate** e non dedotte dalla lingua del
documento.

Lo `SPANISH` non ha nessun documento su cui provarlo: serve all'**annesso** di
`MEDIOLANUM-ES24.B` (`R30`), e di quell'annesso non esiste un file né nei test né nei 905 della
raccolta. Sta qui perché il giorno in cui arriva non ci sia da rifare il lavoro, e le sue parole
vengono dal testo dell'allegato, non da una pagina misurata — **che è esattamente ciò che lo rende
da verificare**.

L'annesso ha anche una regola sua: è un documento a sé, quindi l'articolo si scrive **solo se il
fondo coincide** con quello che il documento principale dello stesso job ha dichiarato. La chiede il
parametro `funds_from="declared"` di `Annex.pipeline`.
"""

from .annex import PRODUCT_BLOCK, Annex

#: Italiano — misurato su ARCA-IT24 p45 e ANIMA_SGR-IT24.
ITALIAN = Annex("ITALIAN", product="Nome del prodotto")

#: Inglese — misurato su UBS-EN23, KAIROS-EN23, FINECO-EN23@IR e @LUX, ASTERIA-EN24,
#: DANSKEINVEST-EN24, CARNE-EN23, ANIMA-EN23, AMUNDI-EN24.
ENGLISH = Annex("ENGLISH", product="Product name")

#: Spagnolo — **non misurato su nessun documento**: v. il docstring del pacchetto.
SPANISH = Annex("SPANISH", product="Nombre del producto")

#: Francese — le etichette sono misurate (AMUNDI-EN24 p777), il resto no: nessun documento della
#: raccolta porta il modulo **interamente** in francese.
FRENCH = Annex("FRENCH", product="Nom du produit")

__all__ = [
    "PRODUCT_BLOCK",
    "Annex",
    "ENGLISH",
    "FRENCH",
    "ITALIAN",
    "SPANISH",
]
