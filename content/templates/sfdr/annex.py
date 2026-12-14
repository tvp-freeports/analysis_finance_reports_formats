"""Il modulo periodico SFDR, una lingua alla volta.

Il modulo è l'**allegato del regolamento europeo**: la domanda, le due etichette, le due opzioni
della riga sotto, il titolo, l'etichetta del prodotto e il suo prefisso sono le stesse parole in
ogni rapporto scritto in quella lingua, e non una scelta del formato. Quelle parole le conosce il
motore: `PdfExtractSfdrSignStandard`, `PdfExtractLabelledColumnStandard` e
`TextFilterSfdrSignStandard` le prendono da `language=`, come fa l'algoritmo YAML `sfdr_annex`.
Questa classe porta quindi soltanto il nome della lingua, e l'etichetta del prodotto per i due tubi
`PdfExtractLabelledValueStandard`, che una lingua non la conoscono.

Quello che invece **resta del formato** è la tipografia — quale riconoscitore serve, quali glifi
sono un segno — e per quello ci sono i parametri di `PdfExtractSfdrSignStandard`, che questa classe
lascia passare com'è.

# Come si mette insieme

```python
import sfdr

pipelines = {
    "sfdr_classification": sfdr.ITALIAN.pipeline(),
}
```

e quando una pagina si discosta, si passa solo ciò che cambia:

```python
sfdr.ENGLISH.pipeline(title="pursuant to Article", funds_from="declared")
```

# Perché due tubi e non uno

Il segno e il nome del prodotto sono **due dati sulla stessa pagina**, non due pezzi dello stesso
dato: il primo è geometria, il secondo è una riga di testo con un'etichetta davanti. Sono quindi
due tubi del segmento `pdf_extract`, e il `text_filter` li riunisce — riceve i blocchi di tutti i
tubi della sua pipeline, quindi non serve nient'altro. In particolare **non serve una promessa**:
una promessa è per il dato che sta su un'altra pagina, e qui non c'è niente che attraversi la
pagina.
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

#: Il tipo di blocco con cui il nome del prodotto arriva al `text_filter`. È il difetto che
#: `TextFilterSfdrSignStandard` si aspetta, quindi non va nominato da nessuna delle due parti.
PRODUCT_BLOCK = "FUND_NAME"

#: Qualunque riga che non sia fatta di soli spazi.
#:
#: Nei moduli europei le righe di soli spazi sono dappertutto, e stanno **fra** l'etichetta e il suo
#: valore: senza questa sottrazione, `Product name:` su FINECO-EN23 prende come nome del prodotto
#: una riga di un carattere, lo spazio. Il predicato testuale del motore è una sottostringa con
#: ancore e non una regex, quindi le lunghezze si scrivono una per una invece di `^ +$`.
NOT_BLANK = PdfLineSelection.area(0.0, 0.0, 1e6, 1e6)
for _spaces in range(1, 7):
    NOT_BLANK = NOT_BLANK / PdfLineSelection.text("^" + " " * _spaces + "$")


def _selection(anchors):
    """Una selezione da un ancoraggio o da un'alternativa di ancoraggi."""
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
    """Il modulo periodico in una lingua: la lingua per il motore, e l'etichetta del prodotto."""

    def __init__(self, language, *, product):
        self.language = language
        self.product = product

    def sign(self, **overrides):
        """Il tubo del segno. Ogni parametro di `PdfExtractSfdrSignStandard` si può sovrascrivere.

        Gli ancoraggi lasciati fuori sono le parole della lingua; quelli passati — come testo,
        `question="…"`, `title=("…", "…")`, o come selezione — le sostituiscono.
        """
        return PdfExtractSfdrSignStandard(language=self.language, **overrides)

    def product_pipes(self, product=None):
        """I tubi del nome del prodotto, e sono **due** perché le impaginazioni sono due.

        Misurate sullo stesso documento, FINECO-EN23@LUX:

        - p223 scrive `Product name : CoRe Series - Bond 6M Fineco AM Fund` su **una riga**, e
          allora il valore è la riga dell'etichetta (`ON_LINE`);
        - p197 scrive `Product name:` in grassetto e il nome **accanto**, come riga a sé, e allora
          il valore sta a destra (`RIGHT`) — saltando le righe di soli spazi, che stanno in mezzo.

        Girano tutt'e due su ogni pagina, in quest'ordine, e il `text_filter` prende **il primo
        blocco che, tolta l'etichetta, non è vuoto**: dove la prima impaginazione non è quella
        giusta il suo tubo porta giù la sola etichetta, che si riduce a niente, e risponde il
        secondo. `take=ALL` e non `FIRST` perché un tubo che non trova niente qui è la normalità,
        non un difetto della pagina.
        """
        label = _selection(product or self.product)
        # Due altezze di riga a destra dell'etichetta, e non oltre: il nome del prodotto comincia
        # dove l'etichetta finisce, mentre l'identificativo della persona giuridica -- che sta sulla
        # stessa banda e ha la stessa forma -- comincia centocinquanta punti piu' in la'.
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
        """Il tubo unico che legge il nome **a capo**, nella colonna dell'etichetta.

        Cinque formati su sette scrivono il nome in piu' righe o in piu' frammenti, e i due tubi di
        `product_pipes` ne portano giu' solo il primo pezzo. Questo li sostituisce con uno solo:
        la colonna dell'etichetta, dalla sua riga fino al primo appiglio che chiude il blocco.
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
        """La pipeline intera: i tubi, il filtro che li riunisce, il cast.

        `product_pipes` sostituisce del tutto i due tubi predefiniti, e serve al formato il cui nome
        del prodotto **va a capo**: `PdfExtractLabelledValueStandard` restituisce un blocco per riga
        e non le riunisce, quindi quel caso vuole un tubo scritto dal formato. Gli basta emettere
        blocchi di tipo `PRODUCT_BLOCK`.

        `product_column` sceglie il lettore a colonna di `joined_pipes` al posto dei due tubi
        predefiniti: e' quello che serve dove il nome va a capo, o dove il PDF lo spezza in
        frammenti che nessuno dei due tubi riunisce. E' un dizionario con quello che il formato
        cambia -- `identifier`, `band`, `prepend` -- e `{}` prende tutto com'e'.

        `product_prefix` lasciato fuori e' il prefisso della lingua.

        `funds_from` dice quali comparti possono avere un articolo. `"holdings"`, il predefinito,
        sono quelli degli investimenti di uno step precedente del job. `"declared"` sono tutti
        quelli che uno step precedente ha dichiarato, e serve all'annesso che e' un documento a sé:
        li' gli investimenti il comparto possono soltanto prometterlo, e le promesse si risolvono
        dopo.

        `also_deserialize` aggiunge deserializzatori accanto a quello dell'articolo.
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
