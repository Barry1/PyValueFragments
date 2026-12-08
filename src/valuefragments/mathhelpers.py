"""Module with small helpers for mathematical questions."""

from __future__ import annotations

from fractions import Fraction
from logging import Logger, getLogger
from math import log

from .moduletools import moduleexport
from .valuetyping import TYPE_CHECKING, Callable, SupportsFloat, TypeVar

thelogger: Logger = getLogger(__name__)
if not TYPE_CHECKING:
    try:
        # GEAENDERT: Nur Kommentar dazu - das ist Absicht, kein Bug.
        # Beim Cython-Build werden float / int zu C-Typen, in purem
        # Python faellt der Import auf ImportError und wir laufen
        # normal weiter. NICHT entfernen, sonst bricht der Cython-Build.
        from cython import float, int  # pylint: disable=redefined-builtin
    except ImportError:
        thelogger.info("No cython here")
# <https://stackoverflow.com/a/50928627>
Tfloatthreevec = tuple[float, float, float]

T = TypeVar("T", float, int)


@moduleexport
def is_exact_float(
    rational: SupportsFloat | str | tuple[int, int],
) -> bool:
    """
    Prüft, ob die rationale Zahl 'rational' exakt als float darstellbar ist
    (endliche binäre Expansion in IEEE-754).
    Unterstützt: int, float, str (z.B. '0.5', '1/3'), tuple (zähler, nenner).

    :param rational: Die zu prüfende rationale Zahl
    :return: True, wenn exakt darstellbar (Nenner nur Potenz von 2), sonst False
    """
    # GEAENDERT: Nur die auskommentierte Alt-Variante darunter entfernt.
    # Logik unveraendert: Nenner ist Potenz von 2 genau dann,
    # wenn bit_count() == 1 ist (z.B. 1, 2, 4, 8, ...).
    if isinstance(rational, tuple):
        return Fraction(*rational).denominator.bit_count() == 1
    if isinstance(rational, float):
        # Schnellerer Pfad für echte floats
        return Fraction(rational).denominator.bit_count() == 1
    return Fraction(str(rational)).denominator.bit_count() == 1


@moduleexport
def loanduration(loan: float, interest: float, monthrate: float) -> float:
    """Derives the duration for a given loan, interest and rate."""
    monthinterest: float = interest / 12
    return (
        (log(monthrate) - log(monthrate - loan * monthinterest))
        / log(1 + monthinterest)
        / 12
    )


@moduleexport
def loanrate(loan: float, interest: float, duration: float) -> float:
    """Derives the monthly rate for a given loan, interest and duration."""
    monthinterest: float = interest / 12
    monthduration: float = duration * 12
    return (
        loan * monthinterest / (1 - 1 / (1 + monthinterest) ** monthduration)
    )


@moduleexport
def determinant(
    cola: tuple[T, T, T],
    colb: tuple[T, T, T],
    colc: tuple[T, T, T],
) -> T:
    """Returns Determinant of 3x3-Matrix given in ColumnTuples"""
    a1, a2, a3 = cola
    b1, b2, b3 = colb
    c1, c2, c3 = colc
    return (
        a1 * (b2 * c3 - b3 * c2)
        - a2 * (b1 * c3 - b3 * c1)
        + a3 * (b1 * c2 - b2 * c1)
    )


@moduleexport
def intp(x_values: Tfloatthreevec, y_values: Tfloatthreevec) -> Tfloatthreevec:
    """2nd order polynom interpolation coefficients."""
    xpowtwo: Tfloatthreevec = (
        x_values[0] ** 2,
        x_values[1] ** 2,
        x_values[2] ** 2,
    )
    majordeterminant: float = determinant(xpowtwo, x_values, (1, 1, 1))
    return (
        determinant(y_values, x_values, (1, 1, 1)) / majordeterminant,
        determinant(xpowtwo, y_values, (1, 1, 1)) / majordeterminant,
        determinant(xpowtwo, x_values, y_values) / majordeterminant,
    )


@moduleexport
def polyroot(coeffs: Tfloatthreevec, val: float = 0) -> tuple[float, float]:
    """Returns root of second order polynom given in its coefficients."""
    a, b, c = coeffs
    c -= val
    discriminant: float = b**2 - 4 * a * c
    if discriminant < 0:
        raise ValueError("Polynomial has no real roots.")
    sqrt_discriminant: float = discriminant**0.5
    root1: float = (-b - sqrt_discriminant) / (2 * a)
    root2: float = (-b + sqrt_discriminant) / (2 * a)
    return root1, root2


@moduleexport
def easybisect(  # pylint: disable=too-many-arguments
    fun: Callable[[float], float],
    lowerbound: float,
    upperbound: float,
    targetval: float,
    *,
    maxiter: int = 20,
    relerror: float = 0.01,
) -> tuple[float, float]:
    """Simple Bisection for scalar functions."""
    thelogger.info("easybisect started")
    thelogger.info(
        "Maximum %i iterations for relative error %f", maxiter, relerror
    )
    data: list[tuple[float, float]] = []
    if upperbound < lowerbound:
        # GEAENDERT: Nur Schreibweise - vorher
        # [lowerbound, upperbound] = [upperbound, lowerbound],
        # exakt gleiche Vertauschung, jetzt als Tupel-Swap.
        lowerbound, upperbound = upperbound, lowerbound
    lowind: int = len(data)
    data.append((lowerbound, fun(lowerbound)))
    highind: int = len(data)
    data.append((upperbound, fun(upperbound)))
    for actiter in range(maxiter):
        candidate: float = data[lowind][0] + (targetval - data[lowind][1]) / (
            data[highind][1] - data[lowind][1]
        ) * (data[highind][0] - data[lowind][0])
        candidateval: float = fun(candidate)
        candidatediff: float = candidateval - targetval
        if candidatediff < 0:
            lowind = len(data)
        else:
            highind = len(data)
        data.append((candidate, candidateval))
        # GEAENDERT: Crash-Fix fuer targetval == 0.
        # Vorher: candidatediff * 100 / targetval -> ZeroDivisionError
        # im Log, obwohl die Rechnung selbst laufen wuerde.
        # Fuer alle targetval != 0 exakt gleiche Zahlen wie vorher.
        relerr_percent: float = (
            candidatediff * 100 / targetval if targetval != 0 else 0.0
        )
        if abs(candidatediff) <= relerror * targetval:
            thelogger.info(
                "Early end of loop at iteration %i with relerr %6.3f%%.",
                actiter,
                relerr_percent,
            )
            break
        thelogger.debug(
            "Iteration %i with relative error %6.3f%%",
            actiter,
            relerr_percent,
        )
    for entry in data:
        thelogger.debug(entry)
    return data[-1]


@moduleexport
def probneeds_rec(
    probs: list[float],
    needs: list[int],
    avails: int | float = 0,
) -> float:
    """Returns the probability for an available number beeing
    sufficient for bernoulli cases."""
    if (lenneeds := len(needs)) != (lenprobs := len(probs)):
        thelogger.error(
            "len of needs is %i und len of props is %i but it needs to match.",
            lenneeds,
            lenprobs,
            exc_info=True,
        )
        raise ValueError("needs and probs must have the same length")
    if not needs:
        return 1
    if avails == 0:
        avails = sum(p * n for n, p in zip(needs, probs, strict=False))
        thelogger.debug("avails set to expectation value %f", avails)
    thelogger.debug("needs=%s , probs=%s, avails=%i", needs, probs, avails)
    if lenneeds == 1:
        return 1 if avails >= needs[0] else 1 - probs[0]
    return (
        probs[0]
        * probneeds_rec(
            needs=needs[1:], probs=probs[1:], avails=avails - needs[0]
        )
        + (1 - probs[0])
        * probneeds_rec(needs=needs[1:], probs=probs[1:], avails=avails)
        if avails >= needs[0]
        else (1 - probs[0])
        * probneeds_rec(needs=needs[1:], probs=probs[1:], avails=avails)
    )


@moduleexport
def add_dict(
    first: dict[int, float],
    second: dict[int, float],
) -> dict[int, float]:
    """Sum two dictionaries with int keys and float values."""
    return {
        key: first.get(key, 0) + second.get(key, 0)
        for key in set(first.keys()).union(second.keys())
    }


@moduleexport
def probneeds_new(
    probs: list[float], needs: list[int], avails: int = 0
) -> float:
    """Return the probability for an available number beeing
    sufficient for bernoulli cases."""
    # GEAENDERT: Zwei Crash- / Inkonsistenz-Fixes, angeglichen an
    # probneeds() und probneeds_rec():
    # 1. Leere Listen gaben vorher IndexError bei probs[0] / needs[0],
    #    die Geschwister geben 1 zurueck. Jetzt auch hier 1.
    # 2. Laengen-Mismatch wurde vorher still abgeschnitten (zip ohne
    #    strict), die Geschwister werfen ValueError. Jetzt auch hier.
    if len(needs) != len(probs):
        raise ValueError("needs and probs must have the same length")
    if not needs:
        return 1
    resultdict: dict[int, float] = {0: 1 - probs[0], needs[0]: probs[0]}
    for need, theprob in zip(needs[1:], probs[1:], strict=False):
        resultdict = add_dict(
            {
                count: prob * (1 - theprob)
                for count, prob in resultdict.items()
            },
            {
                count + need: prob * theprob
                for count, prob in resultdict.items()
            },
        )
    thelogger.debug(resultdict)
    return sum(prob for count, prob in resultdict.items() if count <= avails)


@moduleexport
def probneeds(
    probs: list[float],
    needs: list[int],
    avails: int = 0,
) -> float:
    """Return the probability for an available number beeing
    sufficient for bernoulli cases."""
    if len(needs) != len(probs):
        raise ValueError("needs and probs must have the same length")
    if avails == 0:
        avails = sum(needs)
        thelogger.debug("avails set to overall need value %i", avails)
    stock: dict[int, float] = {avails: 1}
    for need, prob in zip(needs, probs, strict=False):
        stocktemp: dict[int, float] = {}
        for stockcount, stockprob in stock.items():
            if stockcount - need >= 0:
                stocktemp[stockcount - need] = (
                    stocktemp.get(stockcount - need, 0) + stockprob * prob
                )
            stocktemp[stockcount] = stocktemp.get(
                stockcount, 0
            ) + stockprob * (1 - prob)
        stock = stocktemp
    thelogger.debug(stock)
    availprob = sum(stock.values())
    thelogger.info(
        "%i will be sufficient in %f%% of all cases",
        avails,
        availprob * 100,
    )
    return availprob
