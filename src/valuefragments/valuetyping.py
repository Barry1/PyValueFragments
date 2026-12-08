"""Version-unabhaengige Typ-Imports, hybrid mit Zauber.

Zauber, in zwei Teilen:

1. Laufzeit, dynamisch: Jeder Import aus diesem Modul wird
   an typing_extensions weitergeleitet. typing_extensions
   faellt selbst auf typing zurueck, wenn der Name dort
   schon existiert, sonst liefert es einen Backport.
   Das pflegt jemand anderes fuer jede Python-Version,
   auch fuer 3.14+ / 3.15+.

2. MYPY, statisch: MYPY fuehrt __getattr__ nicht aus,
   sieht also dynamisch weitergeleitete Namen nicht.
   Deswegen stehen alle Namen einmal explizit unter
   if TYPE_CHECKING: - nur fuer MYPY, wird zur Laufzeit
   nie ausgefuehrt. Explizite Liste, kein *.

Ergebnis: from valuefragments.valuetyping import Callable
geht zur Laufzeit UND ist fuer MYPY sichtbar.
"""

from __future__ import annotations
from typing import TYPE_CHECKING, TypedDict
import typing_extensions as _typing_extensions

# Nur fuer MYPY, wird zur Laufzeit nie ausgefuehrt.
# Explizite Liste, kein * - sonst sieht MYPY die Namen nicht sauber.
# TYPE_CHECKING selbst steht hier NICHT drin, weil es oben schon
# aus typing importiert ist - sonst gaebe es eine Redefinition.
if TYPE_CHECKING:
    from typing_extensions import (
        IO,
        Any,
        BinaryIO,
        Callable,
        Coroutine,
        Generator,
        Iterable,
        Literal,
        LiteralString,
        NamedTuple,
        Never,
        Optional,
        ParamSpec,
        Protocol,
        Self,
        SupportsAbs,
        SupportsFloat,
        TextIO,
        Type,
        TypedDict,
        TypeIs,
        TypeVar,
        assert_type,
        cast,
        override,
        reveal_type,
    )

__all__: list[str] = [
    "IO",
    "Any",
    "BinaryIO",
    "Callable",
    "Coroutine",
    "Generator",
    "Iterable",
    "KwargsForPrint",
    "Literal",
    "LiteralString",
    "NamedTuple",
    "Never",
    "Optional",
    "ParamSpec",
    "Protocol",
    "Self",
    "SupportsAbs",
    "SupportsFloat",
    "TYPE_CHECKING",
    "TextIO",
    "Type",
    "TypeIs",
    "TypeVar",
    "TypedDict",
    "assert_type",
    "cast",
    "override",
    "reveal_type",
]


def __getattr__(name: str):
    """Laufzeit-Zauber: An typing_extensions weiterleiten.

    Wird nur aufgerufen, wenn der Name nicht schon in globals()
    steht. Beim ersten Zugriff cachen wir ihn in globals(),
    damit der zweite Zugriff nicht wieder hier durch muss.
    """
    if name == "KwargsForPrint":
        # Gehoert uns selbst, nicht typing_extensions.
        return KwargsForPrint
    if name in __all__:
        # typing_extensions macht selbst den Fallback auf typing.
        value = getattr(_typing_extensions, name)
        # Caching: ab jetzt steht der Name in globals(),
        # __getattr__ wird dafuer nicht mehr aufgerufen.
        globals()[name] = value
        return value
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    """dir() zeigt die magischen Namen auch an."""
    return sorted(__all__)


class KwargsForPrint(TypedDict, total=False):
    """Kwargs für print() – nur für Type Checking"""

    sep: str
    end: str
    file: IO[str]
    flush: bool
