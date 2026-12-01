"""Point d'entrée des services : python -m agent_vps budget|mcp|controle|executeur."""

from __future__ import annotations

import argparse


def main() -> int:
    p = argparse.ArgumentParser(description="Agent du VPS")
    p.add_argument("service", choices=["budget", "mcp", "controle", "executeur"])
    args = p.parse_args()
    if args.service == "budget":
        from .budget.proxy import main as m
    elif args.service == "mcp":
        from .taches.mcp_serveur import main as m
    elif args.service == "controle":
        from .controle.bot import main as m
    else:
        from .taches.executeur import main as m
    return m()


if __name__ == "__main__":
    raise SystemExit(main())
