"""Journalisation JSON, une ligne par événement (lue par journalctl). Jamais de secret dans un log."""

from __future__ import annotations

import json
import logging
import sys


class FormatJSON(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        donnees = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "niveau": record.levelname,
            "module": record.name,
            "message": record.getMessage(),
        }
        extra = getattr(record, "donnees", None)
        if extra:
            donnees["donnees"] = extra
        if record.exc_info:
            donnees["exception"] = self.formatException(record.exc_info)
        return json.dumps(donnees, ensure_ascii=False, default=str)


def configurer(niveau: int = logging.INFO) -> None:
    h = logging.StreamHandler(sys.stdout)
    h.setFormatter(FormatJSON())
    logging.basicConfig(level=niveau, handlers=[h], force=True)
    # httpx journalise les URL : rien de secret, mais trop bavard au niveau INFO.
    logging.getLogger("httpx").setLevel(logging.WARNING)
