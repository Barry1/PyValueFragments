#!/usr/bin/env -S poetry run pytest
"""Test functions for decorators module."""

__lazy_modules__: list[str] = ["time", "valuefragments.decorators"]
import time
from asyncio import run as asyncrun
from asyncio import sleep as asyncsleep
from logging import WARNING as logging_WARNING
from time import monotonic
from time import sleep as timesleep
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from valuefragments.decorators import memoize, retry


def test_memoize() -> None:
    """Pytest routine - memoize for sleep of empty file."""
    memsleep = memoize(timesleep)
    start: float = time.monotonic()
    memsleep(1)
    assert time.monotonic() >= 1 + start
    start = time.monotonic()
    memsleep(1)
    assert time.monotonic() < 1 + start


def test_ungueltige_parameter_werfen_value_error() -> None:
    """Prüft, dass ungültige Startwerte sofort beim Dekorieren abgefangen werden."""
    with pytest.raises(ValueError, match="max_versuche"):
        retry(max_versuche=0)

    with pytest.raises(ValueError, match="wartezeit"):
        retry(wartezeit=-0.5)


def test_funktions_metadaten_bleiben_erhalten() -> None:
    """Prüft, ob @wraps Name und Docstring der ursprünglichen Funktion bewahrt."""

    @retry
    def meine_funktion() -> None:
        """Mein Docstring."""

    assert meine_funktion.__name__ == "meine_funktion"
    assert meine_funktion.__doc__ == "Mein Docstring."


def test_sync_erfolg_beim_ersten_versuch() -> None:
    """Bei sofortigem Erfolg darf weder wiederholt noch gewartet werden."""
    mock_arbeit = MagicMock(return_value="ok")

    @retry
    def aufgabe() -> str:
        return mock_arbeit()

    with patch("time.sleep") as mock_sleep:
        ergebnis = aufgabe()
    assert ergebnis == "ok"
    assert mock_arbeit.call_count == 1
    mock_sleep.assert_not_called()


def test_sync_retry_bis_zum_erfolg() -> None:
    """Schlägt zweimal fehl und gelingt beim dritten Versuch."""
    mock_arbeit = MagicMock(
        side_effect=[ConnectionError("1"), ConnectionError("2"), "geschafft"]
    )

    @retry(max_versuche=4, wartezeit=0.5)
    def aufgabe() -> str:
        return mock_arbeit()

    with patch("time.sleep") as mock_sleep:
        ergebnis = aufgabe()

    assert ergebnis == "geschafft"
    assert mock_arbeit.call_count == 3
    # Nach Versuch 1 und Versuch 2 wurde jeweils 0.5s gewartet
    assert mock_sleep.call_args_list == [((0.5,),), ((0.5,),)]


def test_sync_alle_versuche_schlagen_fehl(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Nach Ausschöpfen von max_versuche wird die letzte Exception weitergereicht."""
    mock_arbeit = MagicMock(side_effect=TimeoutError("Zeitüberschreitung"))

    @retry(max_versuche=3, wartezeit=1.0)
    def aufgabe() -> None:
        mock_arbeit()

    with (
        patch("time.sleep") as mock_sleep,
        caplog.at_level(logging_WARNING),
        pytest.raises(TimeoutError, match="Zeitüberschreitung"),
    ):
        aufgabe()

    assert mock_arbeit.call_count == 3
    # Bei 3 Versuchen wird nur 2x dazwischen gewartet (nicht nach dem letzten Versuch)
    assert mock_sleep.call_count == 2
    assert "Alle 3 Versuche fehlgeschlagen" in caplog.text


def test_sync_ignoriert_nicht_konfigurierte_exceptions() -> None:
    """Exceptions außerhalb von `exceptions` müssen sofort durchschlagen."""
    mock_arbeit = MagicMock(side_effect=ValueError("Falscher Wert"))

    @retry(max_versuche=3, exceptions=(TimeoutError, ConnectionError))
    def aufgabe() -> None:
        mock_arbeit()

    with patch("time.sleep") as mock_sleep, pytest.raises(ValueError):
        aufgabe()

    assert mock_arbeit.call_count == 1
    mock_sleep.assert_not_called()


def test_async_retry_ohne_klammern_bis_zum_erfolg() -> None:
    """Testet @retry ohne Klammern auf einer async-Funktion."""
    mock_arbeit = AsyncMock(side_effect=[RuntimeError("Fehler"), "async_ok"])

    @retry
    async def async_aufgabe() -> str:
        return await mock_arbeit()

    with patch("asyncio.sleep", new_callable=AsyncMock) as mock_async_sleep:
        ergebnis = asyncrun(async_aufgabe())

    assert ergebnis == "async_ok"
    assert mock_arbeit.call_count == 2
    mock_async_sleep.assert_awaited_once_with(1.0)


def test_async_alle_versuche_schlagen_fehl() -> None:
    """Prüft den Abbruch nach max_versuche bei einer Coroutine."""
    mock_arbeit = AsyncMock(side_effect=ConnectionError("Offline"))

    @retry(max_versuche=3, wartezeit=0.2)
    async def async_aufgabe() -> None:
        await mock_arbeit()

    with (
        patch("asyncio.sleep", new_callable=AsyncMock) as mock_async_sleep,
        pytest.raises(ConnectionError, match="Offline"),
    ):
        asyncrun(async_aufgabe())

    assert mock_arbeit.call_count == 3
    assert mock_async_sleep.await_count == 2


def test_exponentielle_wartezeiten_sync() -> None:
    """Prüft die Verdopplungsfolge: 1s -> 2s -> 4s -> 8s bei 5 Versuchen."""
    mock_arbeit = MagicMock(side_effect=OSError("Temporär"))

    @retry(max_versuche=5, wartezeit=1.0, exponentiell=True)
    def aufgabe() -> None:
        mock_arbeit()

    with patch("time.sleep") as mock_sleep, pytest.raises(OSError):
        aufgabe()

    übergebene_pausen = [call.args[0] for call in mock_sleep.call_args_list]
    assert übergebene_pausen == [1.0, 2.0, 4.0, 8.0]


def test_exponentielle_wartezeiten_async() -> None:
    """Prüft die Verdopplungsfolge auch im asynchronen Pfad."""
    mock_arbeit = AsyncMock(side_effect=OSError("Temporär"))

    @retry(max_versuche=4, wartezeit=0.5, exponentiell=True)
    async def async_aufgabe() -> None:
        await mock_arbeit()

    with (
        patch("asyncio.sleep", new_callable=AsyncMock) as mock_async_sleep,
        pytest.raises(OSError),
    ):
        asyncrun(async_aufgabe())

    übergebene_pausen = [
        call.args[0] for call in mock_async_sleep.await_args_list
    ]
    assert übergebene_pausen == [0.5, 1.0, 2.0]
