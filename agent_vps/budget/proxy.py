"""Proxy compatible Messages API, entre Hermes et l'API Claude, plafonné en euros par mois.

- Tant que la dépense du mois est sous le plafond : la requête part vers l'API Claude (vraie clé,
  connue du proxy seul), l'usage renvoyé est converti en coût et enregistré.
- Au-delà (ou crédit épuisé, ou /local on) : la requête est adaptée puis envoyée au modèle local
  (Ollama, point d'accès compatible Anthropic /v1/messages), sans coût.
- Seuls les modèles listés dans `budget.tarifs` peuvent passer par l'API (pas d'Opus par erreur).

Écoute uniquement sur 127.0.0.1. Hermes s'authentifie avec AGENT_PROXY_TOKEN ; le bot Contrôle
change le mode avec AGENT_PROXY_ADMIN_TOKEN (Hermes ne le connaît pas).
"""

from __future__ import annotations

import codecs
import copy
import hmac
import json
import logging
from typing import Any

import httpx
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response, StreamingResponse
from starlette.routing import Route

from ..config import Budget, Tarif
from .compteur import Compteur
from .tarifs import cout_usd, tokens

log = logging.getLogger(__name__)

# Champs que le point d'accès d'Ollama ne gère pas (doc Ollama « Anthropic compatibility »)
# ou qui n'ont de sens que chez Anthropic.
CHAMPS_RETIRES_LOCAL = {
    "thinking",
    "output_config",
    "metadata",
    "tool_choice",
    "context_management",
    "service_tier",
    "container",
    "mcp_servers",
    "cache_control",
    "speed",
    "inference_geo",
    "fallbacks",
    "diagnostics",
    "thread",
}
BLOCS_GARDES_LOCAL = {"text", "image", "tool_use", "tool_result"}
CHAMPS_OUTIL_RETIRES = {
    "cache_control",
    "strict",
    "eager_input_streaming",
    "defer_loading",
    "allowed_callers",
}
STATUTS_REPLI = {402, 429, 500, 502, 503, 504, 529}


def erreur(statut: int, type_: str, message: str) -> JSONResponse:
    """Erreur au format de l'API Claude, pour qu'Hermes l'affiche proprement."""
    return JSONResponse(
        {"type": "error", "error": {"type": type_, "message": message}}, status_code=statut
    )


def jeton_valide(request: Request, attendu: str) -> bool:
    fourni = request.headers.get("x-api-key", "")
    auth = request.headers.get("authorization", "")
    if not fourni and auth.lower().startswith("bearer "):
        fourni = auth[7:].strip()
    return bool(attendu) and hmac.compare_digest(fourni.encode(), attendu.encode())


# --------------------------------------------------------------------------- adaptation au local
def _nettoyer_bloc(bloc: Any) -> Any | None:
    if not isinstance(bloc, dict):
        return bloc
    type_ = bloc.get("type")
    if type_ not in BLOCS_GARDES_LOCAL:
        return None  # réflexion, outils serveur, etc. : inconnus du modèle local
    b = {k: v for k, v in bloc.items() if k != "cache_control"}
    if type_ == "image" and (b.get("source") or {}).get("type") != "base64":
        return {"type": "text", "text": "[image non transmise au modèle local]"}
    if type_ == "tool_result" and isinstance(b.get("content"), list):
        contenu = [c for c in (_nettoyer_bloc(x) for x in b["content"]) if c is not None]
        b["content"] = contenu or [{"type": "text", "text": "(vide)"}]
    return b


def vers_local(corps: dict[str, Any], modele_local: str) -> dict[str, Any]:
    """Copie de la requête compréhensible par Ollama (le modèle demandé est remplacé)."""
    c = {k: copy.deepcopy(v) for k, v in corps.items() if k not in CHAMPS_RETIRES_LOCAL}
    c["model"] = modele_local
    if isinstance(c.get("system"), list):
        c["system"] = [
            {k: v for k, v in b.items() if k != "cache_control"} if isinstance(b, dict) else b
            for b in c["system"]
        ]
    if isinstance(c.get("tools"), list):
        c["tools"] = [
            {k: v for k, v in t.items() if k not in CHAMPS_OUTIL_RETIRES}
            for t in c["tools"]
            if isinstance(t, dict) and "input_schema" in t  # outils serveur d'Anthropic retirés
        ]
        if not c["tools"]:
            del c["tools"]
    messages = []
    for m in c.get("messages") or []:
        if isinstance(m, dict) and isinstance(m.get("content"), list):
            blocs = [b for b in (_nettoyer_bloc(x) for x in m["content"]) if b is not None]
            m = {**m, "content": blocs or [{"type": "text", "text": "(vide)"}]}
        messages.append(m)
    c["messages"] = messages
    return c


# --------------------------------------------------------------------------- suivi du flux SSE
class SuiviSSE:
    """Lit les événements `message_start` / `message_delta` au passage pour récupérer l'usage."""

    def __init__(self) -> None:
        self._decodeur = codecs.getincrementaldecoder("utf-8")(errors="replace")
        self._tampon = ""
        self.usage: dict[str, Any] = {}

    def nourrir(self, morceau: bytes) -> None:
        self._tampon += self._decodeur.decode(morceau)
        while "\n" in self._tampon:
            ligne, self._tampon = self._tampon.split("\n", 1)
            ligne = ligne.strip()
            if not ligne.startswith("data:"):
                continue
            try:
                ev = json.loads(ligne[5:].strip())
            except ValueError:
                continue
            if not isinstance(ev, dict):
                continue
            if ev.get("type") == "message_start":
                self.usage.update((ev.get("message") or {}).get("usage") or {})
            elif ev.get("type") == "message_delta":
                self.usage.update(
                    {k: v for k, v in (ev.get("usage") or {}).items() if v is not None}
                )


def _message_erreur(contenu: bytes) -> tuple[str, str]:
    try:
        e = json.loads(contenu).get("error") or {}
        return str(e.get("type", "")), str(e.get("message", ""))
    except (ValueError, AttributeError):
        return "", contenu[:200].decode("utf-8", "replace")


def est_erreur_facturation(statut: int, contenu: bytes) -> bool:
    type_, message = _message_erreur(contenu)
    return statut in (400, 402, 403) and (
        type_ == "billing_error" or "credit" in message.lower() or "billing" in message.lower()
    )


# --------------------------------------------------------------------------- application
class Proxy:
    def __init__(
        self,
        budget: Budget,
        compteur: Compteur,
        client: httpx.AsyncClient,
        jeton: str,
        jeton_admin: str,
        cle_anthropic: str,
    ) -> None:
        self.b, self.compteur, self.client = budget, compteur, client
        self.jeton, self.jeton_admin, self._cle = jeton, jeton_admin, cle_anthropic

    # ---------------------------------------------------------------- aiguillage
    async def aiguiller(self, request: Request) -> Response:
        chemin = "/" + request.path_params.get("chemin", "").strip("/")
        if request.method == "GET" and chemin == "/budget":
            return JSONResponse(self.compteur.etat())  # chiffres seulement, aucun secret
        if request.method == "POST" and chemin == "/mode":
            return await self.changer_mode(request)
        if not jeton_valide(request, self.jeton):
            return erreur(401, "authentication_error", "jeton du proxy invalide")
        if request.method == "POST" and chemin.endswith("/messages/count_tokens"):
            return await self.compter(request)
        if request.method == "POST" and chemin.endswith("/messages"):
            return await self.messages(request)
        if request.method == "GET" and chemin.endswith("/models"):
            ids = [*self.b.tarifs, self.b.local.modele]
            return JSONResponse(
                {
                    "data": [{"id": i, "type": "model", "display_name": i} for i in ids],
                    "has_more": False,
                }
            )
        return erreur(404, "not_found_error", f"chemin inconnu : {chemin}")

    async def changer_mode(self, request: Request) -> Response:
        if not jeton_valide(request, self.jeton_admin):
            return erreur(401, "authentication_error", "jeton d'administration invalide")
        try:
            corps = await request.json()
            actif = bool(corps["force_local"])
        except (ValueError, KeyError, TypeError):
            return erreur(400, "invalid_request_error", 'attendu : {"force_local": true|false}')
        self.compteur.forcer_local(actif)
        log.info("mode changé", extra={"donnees": {"force_local": actif}})
        return JSONResponse(self.compteur.etat())

    # ---------------------------------------------------------------- en-têtes
    def _entetes_api(self, request: Request) -> dict[str, str]:
        h = {
            "content-type": "application/json",
            "x-api-key": self._cle,
            "anthropic-version": request.headers.get("anthropic-version", self.b.anthropic_version),
        }
        if beta := request.headers.get("anthropic-beta"):
            h["anthropic-beta"] = beta
        return h

    def _entetes_local(self) -> dict[str, str]:
        return {
            "content-type": "application/json",
            "anthropic-version": self.b.anthropic_version,
            "x-api-key": "ollama",  # exigé par Ollama mais ignoré en local
        }

    # ---------------------------------------------------------------- /v1/messages
    async def _lire_corps(self, request: Request) -> dict[str, Any] | Response:
        try:
            corps = await request.json()
        except ValueError:
            return erreur(400, "invalid_request_error", "corps JSON invalide")
        if not isinstance(corps, dict):
            return erreur(400, "invalid_request_error", "corps JSON invalide")
        return corps

    async def messages(self, request: Request) -> Response:
        corps = await self._lire_corps(request)
        if isinstance(corps, Response):
            return corps
        modele = str(corps.get("model", ""))
        mode, raison = self.compteur.mode()
        if mode == "api":
            tarif = self.b.tarifs.get(modele)
            if tarif is None:
                return erreur(
                    400, "invalid_request_error", f"modèle non autorisé par le proxy : {modele}"
                )
            rep = await self._vers_api(request, corps, modele, tarif)
            if rep is not None:
                return rep
            raison = "repli après erreur de l'API"
        log.info("requête vers le modèle local", extra={"donnees": {"raison": raison}})
        return await self._vers_local(corps)

    async def _vers_api(
        self, request: Request, corps: dict[str, Any], modele: str, tarif: Tarif
    ) -> Response | None:
        """Réponse de l'API, ou None pour basculer sur le local (si `repli_sur_erreur`)."""
        flux = bool(corps.get("stream"))
        req = self.client.build_request(
            "POST",
            f"{self.b.anthropic_url}/v1/messages",
            json=corps,
            headers=self._entetes_api(request),
            timeout=self.b.timeout_s,
        )
        try:
            r = await self.client.send(req, stream=True)
        except httpx.HTTPError as e:
            log.warning("API injoignable", extra={"donnees": {"erreur": type(e).__name__}})
            self.compteur.enregistrer("api", modele, {}, 0.0, None)
            if self.b.repli_sur_erreur:
                return None
            return erreur(502, "api_error", "API Claude injoignable")
        if r.status_code != 200:
            contenu = await r.aread()
            await r.aclose()
            self.compteur.enregistrer("api", modele, {}, 0.0, r.status_code)
            facturation = est_erreur_facturation(r.status_code, contenu)
            if facturation:
                self.compteur.marquer_epuise()
            if self.b.repli_sur_erreur and (facturation or r.status_code in STATUTS_REPLI):
                log.warning(
                    "erreur de l'API, repli local", extra={"donnees": {"statut": r.status_code}}
                )
                return None
            return Response(contenu, status_code=r.status_code, media_type="application/json")
        if not flux:
            contenu = await r.aread()
            await r.aclose()
            try:
                usage = json.loads(contenu).get("usage") or {}
            except (ValueError, AttributeError):
                usage = {}
            self.compteur.enregistrer("api", modele, tokens(usage), cout_usd(tarif, usage), 200)
            return Response(contenu, status_code=200, media_type="application/json")
        suivi = SuiviSSE()

        async def relayer():
            try:
                async for morceau in r.aiter_bytes():
                    suivi.nourrir(morceau)
                    yield morceau
            finally:
                await r.aclose()
                self.compteur.enregistrer(
                    "api", modele, tokens(suivi.usage), cout_usd(tarif, suivi.usage), 200
                )

        return StreamingResponse(
            relayer(),
            status_code=200,
            media_type="text/event-stream",
            headers={"cache-control": "no-cache"},
        )

    async def _vers_local(self, corps: dict[str, Any]) -> Response:
        local = vers_local(corps, self.b.local.modele)
        flux = bool(local.get("stream"))
        req = self.client.build_request(
            "POST",
            f"{self.b.local.url}/v1/messages",
            json=local,
            headers=self._entetes_local(),
            timeout=self.b.timeout_s,
        )
        try:
            r = await self.client.send(req, stream=True)
        except httpx.HTTPError:
            self.compteur.enregistrer("local", self.b.local.modele, {}, 0.0, None)
            return erreur(
                503,
                "overloaded_error",
                "budget API atteint et modèle local injoignable (Ollama arrêté ?)",
            )
        if r.status_code != 200 or not flux:
            contenu = await r.aread()
            await r.aclose()
            try:
                usage = json.loads(contenu).get("usage") or {}
            except (ValueError, AttributeError):
                usage = {}
            self.compteur.enregistrer(
                "local", self.b.local.modele, tokens(usage), 0.0, r.status_code
            )
            return Response(contenu, status_code=r.status_code, media_type="application/json")
        suivi = SuiviSSE()

        async def relayer():
            try:
                async for morceau in r.aiter_bytes():
                    suivi.nourrir(morceau)
                    yield morceau
            finally:
                await r.aclose()
                self.compteur.enregistrer(
                    "local", self.b.local.modele, tokens(suivi.usage), 0.0, 200
                )

        return StreamingResponse(
            relayer(),
            status_code=200,
            media_type="text/event-stream",
            headers={"cache-control": "no-cache"},
        )

    # ---------------------------------------------------------------- count_tokens
    async def compter(self, request: Request) -> Response:
        corps = await self._lire_corps(request)
        if isinstance(corps, Response):
            return corps
        if self.compteur.mode()[0] == "api" and corps.get("model") in self.b.tarifs:
            try:
                r = await self.client.post(
                    f"{self.b.anthropic_url}/v1/messages/count_tokens",
                    json=corps,
                    headers=self._entetes_api(request),
                    timeout=30,
                )
                if r.status_code == 200:
                    return Response(r.content, status_code=200, media_type="application/json")
            except httpx.HTTPError:
                pass
        # Estimation grossière (≈ 4 caractères par token) : gratuit, suffisant pour Hermes.
        return JSONResponse({"input_tokens": len(json.dumps(corps, ensure_ascii=False)) // 4})


def creer_app(proxy: Proxy) -> Starlette:
    return Starlette(
        routes=[Route("/{chemin:path}", proxy.aiguiller, methods=["GET", "POST"])],
    )


def main() -> int:
    import uvicorn

    from .. import db
    from ..config import charger, secret
    from ..journal import configurer

    configurer()
    s = charger()
    if s.budget.hote not in ("127.0.0.1", "::1", "localhost"):
        raise SystemExit("le proxy de budget n'écoute que sur la boucle locale")
    conn = db.connecter(s.chemins.base_budget, db.SCHEMA_BUDGET)
    proxy = Proxy(
        s.budget,
        Compteur(conn, s.budget),
        httpx.AsyncClient(timeout=s.budget.timeout_s),
        secret("AGENT_PROXY_TOKEN"),
        secret("AGENT_PROXY_ADMIN_TOKEN"),
        secret("ANTHROPIC_API_KEY"),
    )
    log.info("proxy de budget démarré", extra={"donnees": {"port": s.budget.port}})
    uvicorn.run(creer_app(proxy), host=s.budget.hote, port=s.budget.port, log_level="warning")
    return 0
