"""Version-unabhaengige Typ-Imports, hybrid mit Zauber, OHNE Liste.

Prinzip: Nichts wird hier von Hand gelistet.
Alles kommt von typing_extensions, automatisch.

1. Laufzeit, dynamisch:
   __all__ wird aus typing_extensions.__all__ gebaut.
   __getattr__ leitet JEDEN Namen an typing_extensions weiter,
   der dort existiert. Kein Whitelist-Check, kein manuelles
   Nachtragen von CapsuleType oder dem naechsten neuen Namen.

2. MYPY, statisch:
   MYPY fuehrt __getattr__ nicht aus. Deswegen steht unter
   if TYPE_CHECKING: ein Stern-Import aus typing_extensions.
   MYPY folgt dem Stern und sieht alle Namen, die
   typing_extensions exportiert - ohne dass wir sie hier
   einzeln aufschreiben.

Einziger echter Import, der bleibt: TypedDict aus typing,
weil class KwargsForPrint(TypedDict, ...) die Basisklasse
zur Laufzeit auswerten muss. Das ist kein Listen-Eintrag,
das ist die eigene Klasse in dieser Datei.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

import typing_extensions as _typing_extensions

# Nur fuer MYPY, wird zur Laufzeit nie ausgefuehrt.
# Stern-Import ist hier Absicht: MYPY sieht dadurch
# ALLE Namen aus typing_extensions, ohne dass wir sie
# einzeln auflisten muessen. Auch CapsuleType, auch
# alles, was in Zukunft dazukommt.
if TYPE_CHECKING:
    from typing import IO

    from typing_extensions import *  # noqa: F401,F403

# Kein Hand-Listen mehr. __all__ kommt von typing_extensions,
# plus unsere eigenen Namen aus dieser Datei.
__all__: list[str] = sorted(
    set(_typing_extensions.__all__)
    | {"KwargsForPrint", "TYPE_CHECKING", "TypedDict"}
)  # type: ignore


def __getattr__(name: str):
    """Laufzeit-Zauber: An typing_extensions weiterleiten.

    Kein Whitelist-Check mehr. Wenn typing_extensions den
    Namen hat, geben wir ihn zurueck. Wenn nicht, gibt es
    sauber AttributeError / ImportError.
    """
    if name == "KwargsForPrint":
        # Gehoert uns selbst, nicht typing_extensions.
        return KwargsForPrint
    try:
        value = getattr(_typing_extensions, name)
    except AttributeError:
        raise AttributeError(
            f"module {__name__!r} has no attribute {name!r}"
        ) from None
    # Caching: ab jetzt steht der Name in globals(),
    # __getattr__ wird dafuer nicht mehr aufgerufen.
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """dir() zeigt die magischen Namen auch an."""
    return sorted(__all__)


class KwargsForPrint(TypedDict, total=False):
    """Kwargs für print() – nur für Type Checking"""

    sep: str
    end: str
    file: IO[str]  # noqa: F821 - IO kommt aus typing_extensions, siehe TYPE_CHECKING-Stern oben
    flush: bool
