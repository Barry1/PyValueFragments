"""Continued fraction methods."""

from math import ceil, e, floor, pi, tau

__all__: list[str] = [
    "ContinuedFraction",
    "continued_fraction",
    "continued_fraction_interval",
    "continued_fraction_show",
    "continued_fraction_val",
]


def continued_fraction_val(chain: list[int]) -> float:
    """Returns the value of a continued fraction."""
    result: float = float(chain[-1])
    for x in reversed(chain[:-1]):
        result = x + 1 / result
    return result


def continued_fraction(initialvalue: float, maxlen: int = 8) -> list[int]:
    """Returns the continued fraction representation of a number."""
    # GEAENDERT: Guard fuer unsinniges maxlen - vorher lief
    # maxlen <= 0 still durch und gab trotzdem was zurueck.
    if maxlen < 1:
        raise ValueError(f"maxlen muss >= 1 sein, got {maxlen}")
    result: list[int] = [floor(initialvalue)]
    # GEAENDERT: Bei maxlen == 1 darf kein zweites Element
    # dazukommen - vorher hat der Abschluss-append trotzdem
    # ein zweites Element angehaengt, obwohl maxlen == 1 war.
    if maxlen == 1:
        return result
    residuum: float = initialvalue - result[-1]
    while len(result) < maxlen - 1 and residuum:
        residuum = 1 / residuum
        result.append(floor(residuum))
        residuum -= result[-1]
    if residuum:
        result.append(round(1 / residuum))
    return result


def continued_fraction_interval(
    initialvalue: float, maxlen: int = 8
) -> list[int | tuple[int, int]]:
    """Returns the continued fraction representation of a number."""
    # GEAENDERT: Guard fuer unsinniges maxlen, wie oben.
    if maxlen < 1:
        raise ValueError(f"maxlen muss >= 1 sein, got {maxlen}")
    result: list[int | tuple[int, int]] = []
    residuum: float = initialvalue
    while len(result) < maxlen - 1 and residuum != 0:
        _x = floor(residuum)
        result.append(_x)
        frac: float = residuum - _x
        # GEAENDERT: DER FIX - vorher: residuum = 1 / (residuum - _x)
        # ohne Pruefung. Bei exakten Werten (ganze Zahlen, Brueche
        # wie 1/345) ist frac == 0 und es gab ZeroDivisionError.
        # Jetzt: exakter Wert -> kein Intervall noetig, direkt zurueck.
        if frac == 0:
            return result
        residuum = 1 / frac
    # Hier ist der Wert nicht exakt, oder es war 0 als Eingabe.
    # 0 ist exakt, braucht aber trotzdem sein [0] als Ergebnis.
    if residuum == 0:
        return result if result else [0]
    result.append((floor(residuum), ceil(residuum)))
    return result


def continued_fraction_show(initialvalue: float, maxlen: int = 8) -> None:
    print(initialvalue, "\t=>", end=" ")
    chainfracresult: list[int] = continued_fraction(initialvalue, maxlen)
    print(chainfracresult, "\t~", end=" ")
    chainvalresult: float = continued_fraction_val(chainfracresult)
    print(chainvalresult, "\t(Residuum=", end=" ")
    print(initialvalue - chainvalresult, ")")


class ContinuedFraction:
    """Class for continued fraction representation of a number.
    <https://mathworld.wolfram.com/RegularContinuedFraction.html>
    """

    def __init__(self, initialvalue: float, maxlen: int = 8) -> None:
        self.precision: int = maxlen
        self.initialvalue: float = initialvalue
        self.chain: list[int] = continued_fraction(initialvalue, maxlen)
        self.value: float = continued_fraction_val(self.chain)

    @property
    def interval(self) -> list[int | tuple[int, int]]:
        return continued_fraction_interval(self.value, len(self.chain))

    @property
    def residuum(self) -> float:
        return self.initialvalue - self.value


if __name__ == "__main__":
    continued_fraction_show(e, 3)
    print(continued_fraction_interval(e, 3))
    continued_fraction_show(pi, 3)
    print(continued_fraction_interval(pi, 3))
    continued_fraction_show(-pi, 3)
    print(continued_fraction_interval(-pi, 3))
    continued_fraction_show(tau, 3)
    print(continued_fraction_interval(tau, 3))
