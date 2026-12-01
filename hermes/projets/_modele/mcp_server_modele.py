"""Modèle de serveur MCP pour un nouveau projet (SDK officiel `mcp` 2.x).

À copier dans le projet, lancer sous l'utilisateur Linux DU PROJET (jamais `hermes`), sur 127.0.0.1.
Règles : outils en lecture d'abord ; tout effet réel passe par une PROPOSITION confirmée hors d'Hermes.
Lancement : PROJET_MCP_TOKEN=... PROJET_MCP_PORT=9102 python mcp_server_modele.py
"""

from __future__ import annotations

import hmac
import json
import os

from mcp.server.mcpserver import MCPServer

mcp = MCPServer(
    name="projet",
    instructions="Serveur du projet <nom>. Données en lecture ; propositions seulement.",
)


@mcp.tool(description="État général du projet.")
def statut() -> str:
    return json.dumps({"etat": "ok"})  # remplacer par une lecture en lecture seule


@mcp.tool(
    description="PROPOSE une action ; aucun effet sans confirmation de l'utilisateur hors d'Hermes."
)
def proposer_action(description: str, justification: str) -> str:
    # Enregistrer la proposition (statut « en attente ») là où l'utilisateur la confirmera.
    return json.dumps({"statut": "pending"})


class JetonBearer:
    """Refuse toute requête sans `Authorization: Bearer <jeton>` (comparaison à temps constant)."""

    def __init__(self, app, jeton: str) -> None:
        if len(jeton) < 32:
            raise SystemExit("jeton trop court : openssl rand -hex 32")
        self.app, self.attendu = app, f"Bearer {jeton}".encode()

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "http" and not hmac.compare_digest(
            dict(scope["headers"]).get(b"authorization", b""), self.attendu
        ):
            await send({"type": "http.response.start", "status": 401, "headers": []})
            await send({"type": "http.response.body", "body": b""})
            return
        await self.app(scope, receive, send)


if __name__ == "__main__":
    import uvicorn

    app = JetonBearer(
        mcp.streamable_http_app(stateless_http=True, json_response=True, host="127.0.0.1"),
        os.environ["PROJET_MCP_TOKEN"],
    )
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PROJET_MCP_PORT", "9102")))
