"""Proxy de budget : coût, plafond mensuel, repli local, flux SSE, jetons."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
import pytest
from starlette.testclient import TestClient

from agent_vps import db
from agent_vps.budget.compteur import Compteur
from agent_vps.budget.proxy import Proxy, creer_app, vers_local
from agent_vps.budget.tarifs import cout_usd

JETON, ADMIN, CLE = "j" * 64, "a" * 64, "sk-ant-vraie-cle"


def test_cout_haiku_simple(settings):
    t = settings.budget.tarifs["claude-haiku-5-5"]
    # 100 000 tokens d'entrée (pas au-delà du seuil long) + 1 million de sortie = 0,01 + 0,50 $
    assert cout_usd(t, {"input_tokens": 100_000, "output_tokens": 1_000_000}) == pytest.approx(0.51)


def test_cout_cache_et_tarif_long(settings):
    t = settings.budget.tarifs["claude-haiku-5-5"]
    court = cout_usd(
        t,
        {
            "input_tokens": 1000,
            "output_tokens": 0,
            "cache_read_input_tokens": 50_000,
            "cache_creation_input_tokens": 10_000,
            "cache_creation": {"ephemeral_1h_input_tokens": 4_000},
        },
    )
    attendu = (1000 * 0.10 + 6000 * 0.10 * 1.25 + 4000 * 0.10 * 2 + 50_000 * 0.01) / 1e6
    assert court == pytest.approx(attendu)
    # Au-delà de 100 000 tokens de prompt : 0,50 $ / 2,50 $
    long = cout_usd(t, {"input_tokens": 200_000, "output_tokens": 1000})
    assert long == pytest.approx((200_000 * 0.50 + 1000 * 2.50) / 1e6)


class Amont:
    """Faux Anthropic + faux Ollama (httpx.MockTransport) qui enregistre les requêtes reçues."""

    def __init__(self) -> None:
        self.requetes: list[httpx.Request] = []
        self.reponse_api: httpx.Response | None = None

    def __call__(self, req: httpx.Request) -> httpx.Response:
        self.requetes.append(req)
        corps = json.loads(req.content)
        if req.url.host == "api.anthropic.com":
            if self.reponse_api is not None:
                return self.reponse_api
            if corps.get("stream"):
                sse = (
                    'event: message_start\ndata: {"type":"message_start","message":{"usage":'
                    '{"input_tokens":100000,"output_tokens":1}}}\n\n'
                    'event: content_block_delta\ndata: {"type":"content_block_delta","delta":{"type":"text_delta","text":"Bonjour"}}\n\n'
                    'event: message_delta\ndata: {"type":"message_delta","usage":{"output_tokens":1000000}}\n\n'
                    'event: message_stop\ndata: {"type":"message_stop"}\n\n'
                )
                return httpx.Response(
                    200, content=sse.encode(), headers={"content-type": "text/event-stream"}
                )
            return httpx.Response(
                200,
                json={
                    "content": [{"type": "text", "text": "ok"}],
                    "usage": {"input_tokens": 100_000, "output_tokens": 1_000_000},
                },
            )
        return httpx.Response(
            200,
            json={
                "content": [{"type": "text", "text": "local"}],
                "usage": {"input_tokens": 5, "output_tokens": 2},
            },
        )


@pytest.fixture
def banc(settings, horloge):
    conn = db.connecter(settings.chemins.base_budget, db.SCHEMA_BUDGET)
    compteur = Compteur(conn, settings.budget, horloge)
    amont = Amont()
    client = httpx.AsyncClient(transport=httpx.MockTransport(amont))
    app = creer_app(Proxy(settings.budget, compteur, client, JETON, ADMIN, CLE))
    with TestClient(app, base_url="http://127.0.0.1:9200") as tc:
        yield tc, compteur, amont
    conn.close()


def requete(modele="claude-haiku-5-5", **extra):
    return {
        "model": modele,
        "max_tokens": 100,
        "messages": [{"role": "user", "content": "salut"}],
        **extra,
    }


def test_jeton_obligatoire(banc):
    tc, _, amont = banc
    assert tc.post("/v1/messages", json=requete()).status_code == 401
    assert tc.post("/v1/messages", json=requete(), headers={"x-api-key": "faux"}).status_code == 401
    assert amont.requetes == []


def test_appel_api_compte_et_vraie_cle(banc):
    tc, compteur, amont = banc
    r = tc.post("/v1/messages", json=requete(), headers={"x-api-key": JETON})
    assert r.status_code == 200 and r.json()["content"][0]["text"] == "ok"
    envoye = amont.requetes[0]
    assert envoye.headers["x-api-key"] == CLE  # la vraie clé, connue du proxy seul
    assert JETON not in str(envoye.headers)  # le jeton d'Hermes ne part pas chez Anthropic
    assert compteur.depense_usd() == pytest.approx(0.51)


def test_chemin_sans_v1_accepte(banc):
    """Hermes peut appeler /messages ou /v1/messages selon sa construction d'URL."""
    tc, _, _ = banc
    assert (
        tc.post(
            "/messages", json=requete(), headers={"authorization": f"Bearer {JETON}"}
        ).status_code
        == 200
    )


def test_modele_non_autorise(banc):
    tc, _, amont = banc
    r = tc.post("/v1/messages", json=requete("claude-opus-5-5"), headers={"x-api-key": JETON})
    assert r.status_code == 400 and "non autorisé" in r.json()["error"]["message"]
    assert amont.requetes == []


def test_flux_relaye_et_compte(banc):
    tc, compteur, _ = banc
    r = tc.post("/v1/messages", json=requete(stream=True), headers={"x-api-key": JETON})
    assert r.status_code == 200 and "Bonjour" in r.text and "message_stop" in r.text
    assert compteur.depense_usd() == pytest.approx(0.51)


def test_plafond_puis_local(banc, settings):
    tc, compteur, amont = banc
    # 0,51 $ par requête × 0,95 €/$ = 0,4845 € : 10 requêtes = 4,85 € (api), 11 = 5,33 € (local)
    for _ in range(10):
        tc.post("/v1/messages", json=requete(), headers={"x-api-key": JETON})
    assert compteur.mode()[0] == "api"
    for _ in range(1):
        tc.post("/v1/messages", json=requete(), headers={"x-api-key": JETON})
    assert compteur.mode()[0] == "local"
    amont.requetes.clear()
    corps = requete(
        thinking={"type": "adaptive"}, output_config={"effort": "low"}, tool_choice={"type": "auto"}
    )
    corps["messages"] = [
        {
            "role": "user",
            "content": [{"type": "text", "text": "a", "cache_control": {"type": "ephemeral"}}],
        },
        {
            "role": "assistant",
            "content": [
                {"type": "thinking", "thinking": "x", "signature": "s"},
                {"type": "text", "text": "b"},
            ],
        },
        {"role": "user", "content": "c"},
    ]
    r = tc.post("/v1/messages", json=corps, headers={"x-api-key": JETON})
    assert r.status_code == 200 and r.json()["content"][0]["text"] == "local"
    envoye = amont.requetes[0]
    assert envoye.url.host == "127.0.0.1" and envoye.url.port == 11434
    local = json.loads(envoye.content)
    assert local["model"] == settings.budget.local.modele
    assert not {"thinking", "output_config", "tool_choice"} & set(local)
    assert local["messages"][1]["content"] == [{"type": "text", "text": "b"}]
    assert "cache_control" not in local["messages"][0]["content"][0]
    assert CLE not in str(envoye.headers)


def test_nouveau_mois_retour_api(banc, horloge):
    tc, compteur, _ = banc
    for _ in range(11):
        tc.post("/v1/messages", json=requete(), headers={"x-api-key": JETON})
    assert compteur.mode()[0] == "local"
    horloge.dt = datetime(2027, 1, 1, 0, 5, tzinfo=UTC)
    assert compteur.mode()[0] == "api"


def test_credit_epuise_repli_local(banc):
    tc, compteur, amont = banc
    amont.reponse_api = httpx.Response(
        400,
        json={
            "type": "error",
            "error": {"type": "invalid_request_error", "message": "Your credit balance is too low"},
        },
    )
    r = tc.post("/v1/messages", json=requete(), headers={"x-api-key": JETON})
    assert r.json()["content"][0]["text"] == "local"
    assert compteur.mode() == ("local", "crédit Anthropic épuisé ce mois-ci")


def test_erreur_normale_renvoyee_telle_quelle(banc):
    tc, _, amont = banc
    amont.reponse_api = httpx.Response(
        400,
        json={
            "type": "error",
            "error": {"type": "invalid_request_error", "message": "max_tokens manquant"},
        },
    )
    r = tc.post("/v1/messages", json=requete(), headers={"x-api-key": JETON})
    assert r.status_code == 400 and r.json()["error"]["message"] == "max_tokens manquant"


def test_mode_reserve_a_l_admin(banc):
    tc, compteur, _ = banc
    assert (
        tc.post("/mode", json={"force_local": True}, headers={"x-api-key": JETON}).status_code
        == 401
    )
    r = tc.post("/mode", json={"force_local": True}, headers={"x-api-key": ADMIN})
    assert r.status_code == 200 and r.json()["mode"] == "local"
    assert compteur.mode()[0] == "local"
    tc.post("/mode", json={"force_local": False}, headers={"x-api-key": ADMIN})
    assert compteur.mode()[0] == "api"


def test_budget_lisible(banc):
    tc, _, _ = banc
    e = tc.get("/budget").json()
    assert e["plafond_eur"] == 5.0 and e["mode"] == "api" and e["mois"] == "2026-12"


def test_vers_local_retire_outils_serveur():
    corps = {
        "model": "claude-haiku-5-5",
        "messages": [],
        "tools": [
            {"type": "web_search_20260209", "name": "web_search"},
            {
                "name": "statut",
                "description": "d",
                "input_schema": {"type": "object"},
                "strict": True,
            },
        ],
    }
    local = vers_local(corps, "agent-local")
    assert local["tools"] == [
        {"name": "statut", "description": "d", "input_schema": {"type": "object"}}
    ]
