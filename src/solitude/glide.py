#!/usr/bin/env python3
"""Gleit-Animation für Schwebekarten.

Ein Glide bewegt ein Widget (die schwebende Karte bzw. Kartenfolge)
per GTK-Frame-Callback mit Ease-out von einer Start- an eine
Zielposition. Die Animationsmechanik (Frame-Zeiten, Easing,
Callback-Lebenszyklus) liegt in dieser Klasse; das Fenster entscheidet
nur noch, wann ein Gleiten startet, abgeschlossen oder abgebrochen wird.
"""

from __future__ import annotations

from typing import Callable

import gi

gi.require_version('Gtk', '4.0')

from gi.repository import Gtk  # noqa: E402  (gi.require_version geht voraus)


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
            duration_ms: int,
            on_done: Callable[[], None] | None = None,
    ) -> None:
        """Bereitet das Gleiten von (from_px, from_py) nach (to_px, to_py) vor."""
        self.ghost = ghost
        self._board = board
        self._from_px = from_px
        self._from_py = from_py
        self._to_px = to_px
        self._to_py = to_py
        self._duration_ms = duration_ms
        self._on_done = on_done
        self._start_us = 0  # Frame-Zeit des ersten Ticks (0 = noch nicht gelaufen)
        self._tick_id = 0   # 0 = kein Tick-Callback registriert
        self._finished = False

    @property
    def finished(self) -> bool:
        """True, sobald das Gleiten abgeschlossen oder abgebrochen ist."""
        return self._finished

    def start(self) -> None:
        """Startet das Gleiten als Frame-Animation.

        Bei Dauer 0 oder zusammenfallenden Positionen wird stattdessen
        synchron abgeschlossen (Abschluss-Aktion inklusive, ohne
        Frame-Callback) — Tests nutzen das für ein deterministisches
        Verhalten.
        """
        if (self._from_px, self._from_py) == (self._to_px, self._to_py) \
                or self._duration_ms <= 0:
            self.finish()
            return
        self._tick_id = self._board.add_tick_callback(self._on_tick)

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
        if self._tick_id:
            self._board.remove_tick_callback(self._tick_id)
            self._tick_id = 0

    def _on_tick(self, _board, frame_clock) -> bool:
        """Frame-Callback: bewegt die Schwebekarte mit Ease-out aufs Ziel."""
        now = frame_clock.get_frame_time()
        if self._start_us == 0:
            self._start_us = now  # erste Frame-Zeit ist der Startpunkt
        progress = (now - self._start_us) / max(self._duration_ms * 1000, 1)
        if progress >= 1.0:
            self.finish()
            return False  # Callback abmelden
        eased = 1.0 - (1.0 - progress) ** 3  # ease-out: sanftes Ankommen
        px = self._from_px + (self._to_px - self._from_px) * eased
        py = self._from_py + (self._to_py - self._from_py) * eased
        self._board.move(self.ghost, round(px), round(py))
        return True