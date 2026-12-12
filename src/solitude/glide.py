#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Fabian Grote
# SPDX-License-Identifier: GPL-3.0-or-later
"""Gleit-Animation für Schwebekarten.

Ein Glide bewegt ein Widget (die schwebende Karte bzw. Kartenfolge) per
Zeitgeber mit konstanter Geschwindigkeit von einer Start- an eine
Zielposition — die Dauer ergibt sich aus der zurückzulegenden Entfernung.
Die Animationsmechanik (Zeitgeber, Distanz-Rechnung, Callback-Lebenszyklus)
liegt in dieser Klasse; das Fenster entscheidet nur noch, wann ein Gleiten
startet, abgeschlossen oder abgebrochen wird.

Bewusst ein GLib-Zeitgeber statt eines Frame-Callbacks: Der Frame-Clock
eines Widgets läuft nur, solange der Compositor Frames liefert — ist das
Fenster verdeckt oder das System ausgelastet, stockt die Animation und
Karten blieben mitten im Flug stehen. Der Zeitgeber läuft unabhängig davon;
gezeichnet wird ohnehin frame-weise, das Bild bleibt also flüssig.
"""

from __future__ import annotations

import math
from typing import Callable

import gi

gi.require_version('Gtk', '4.0')

from gi.repository import GLib, Gtk  # noqa: E402  (require_version geht voraus)

TICK_INTERVAL_MS = 16  # Zeitgeber-Takt: ein Tick je typischem Frame


class Glide:
    """Ein Gleiten: Schwebekarte wandert per Frame-Callback zum Ziel."""

    def __init__(
            self,
            board: Gtk.Fixed,
            ghost: Gtk.Widget,
            from_px: int,
            from_py: int,
            to_px: int,
            to_py: int,
            speed_px_s: float,
            on_done: Callable[[], None] | None = None,
    ) -> None:
        """Bereitet das Gleiten von (from_px, from_py) nach (to_px, to_py) vor.

        Die Dauer ergibt sich aus der zurückzulegenden Entfernung und der
        Geschwindigkeit `speed_px_s` (Pixel je Sekunde) — kurze Wege sind
        schneller, alle Karten gleiten gleich schnell.
        """
        self.ghost = ghost
        self._board = board
        self._from_px = from_px
        self._from_py = from_py
        self._to_px = to_px
        self._to_py = to_py
        distance = math.hypot(to_px - from_px, to_py - from_py)
        self._duration_us = int(distance / speed_px_s * 1_000_000) \
            if speed_px_s > 0 else 0
        self._on_done = on_done
        self._start_us = 0  # Startzeit des ersten Ticks (0 = noch nicht gelaufen)
        self._timeout_id = 0  # 0 = kein Zeitgeber registriert
        self._finished = False

    @property
    def finished(self) -> bool:
        """True, sobald das Gleiten abgeschlossen oder abgebrochen ist."""
        return self._finished

    def start(self) -> None:
        """Startet das Gleiten als Zeitgeber-Animation.

        Bei Geschwindigkeit 0 oder zusammenfallenden Positionen (Dauer 0)
        wird stattdessen synchron abgeschlossen (Abschluss-Aktion
        inklusive, ohne Zeitgeber) — Tests nutzen das für ein
        deterministisches Verhalten.
        """
        if self._duration_us <= 0:
            self.finish()
            return
        self._timeout_id = GLib.timeout_add(TICK_INTERVAL_MS, self._on_tick)

    def finish(self) -> None:
        """Gleiten abschließen: Schwebekarte entfernen, Abschluss-Aktion ausführen.

        Idempotent: ein bereits beendetes Gleiten bleibt ohne Wirkung.
        """
        if self._finished:
            return
        self._finished = True
        self._unregister_tick()
        if self.ghost.get_parent() is not None:
            self._board.remove(self.ghost)
        if self._on_done is not None:
            self._on_done()

    def cancel(self) -> None:
        """Gleiten ohne Abschluss-Aktion abbrechen (z. B. bei Neuaufbau).

        Idempotent: ein bereits beendetes Gleiten bleibt ohne Wirkung.
        """
        if self._finished:
            return
        self._finished = True
        self._unregister_tick()
        if self.ghost.get_parent() is not None:
            self._board.remove(self.ghost)

    def _unregister_tick(self) -> None:
        if self._timeout_id:
            GLib.source_remove(self._timeout_id)
            self._timeout_id = 0

    def _on_tick(self) -> bool:
        """Zeitgeber-Tick: bewegt die Schwebekarte linear aufs Ziel."""
        now = GLib.get_monotonic_time()
        if self._start_us == 0:
            self._start_us = now  # erster Tick ist der Startpunkt
        progress = (now - self._start_us) / max(self._duration_us, 1)
        if progress >= 1.0:
            self._timeout_id = 0  # Quelle endet mit diesem Tick
            self.finish()
            return GLib.SOURCE_REMOVE
        px = self._from_px + (self._to_px - self._from_px) * progress
        py = self._from_py + (self._to_py - self._from_py) * progress
        self._board.move(self.ghost, round(px), round(py))
        # Neuzeichnen anfordern: bewegt sich die Schwebekarte, muss das
        # Brett neu gemalt werden — sonst bliebe die Karte stehen.
        self._board.queue_draw()
        return GLib.SOURCE_CONTINUE

