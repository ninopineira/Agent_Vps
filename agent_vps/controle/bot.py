"""Couche Telegram du bot Contrôle (python-telegram-bot 22, asynchrone, polling)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import httpx
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, LinkPreviewOptions, Update
from telegram.error import TelegramError
from telegram.ext import Application, CallbackQueryHandler, ContextTypes, MessageHandler, filters

from .service import Reponse, ServiceControle

log = logging.getLogger(__name__)
SANS_APERCU = LinkPreviewOptions(is_disabled=True)


class ClientBudgetHTTP:
    """Lit l'état du proxy de budget et change son mode (jeton d'administration)."""

    def __init__(self, base: str, jeton_admin: str) -> None:
        self.base, self.jeton = base, jeton_admin

    def etat(self) -> dict[str, Any]:
        r = httpx.get(f"{self.base}/budget", timeout=5)
        r.raise_for_status()
        return r.json()

    def forcer_local(self, actif: bool) -> dict[str, Any]:
        r = httpx.post(
            f"{self.base}/mode",
            json={"force_local": actif},
            headers={"x-api-key": self.jeton},
            timeout=5,
        )
        r.raise_for_status()
        return r.json()


def clavier(boutons: list[list[tuple[str, str]]]) -> InlineKeyboardMarkup | None:
    if not boutons:
        return None
    return InlineKeyboardMarkup(
        [[InlineKeyboardButton(t, callback_data=d) for t, d in ligne] for ligne in boutons]
    )


def construire(token: str, service: ServiceControle) -> Application:
    app = Application.builder().token(token).build()

    async def sur_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        msg, u, chat = update.effective_message, update.effective_user, update.effective_chat
        if msg is None or not msg.text:
            return
        if not service.autoriser(u.id if u else None, chat.type if chat else None):
            return  # aucune réponse aux inconnus
        nom, *args = msg.text.split()
        r: Reponse = (
            service.commande(nom, args)
            if nom.startswith("/")
            else Reponse("Je ne comprends que les commandes. /aide")
        )
        await msg.reply_text(
            r.texte, reply_markup=clavier(r.boutons), link_preview_options=SANS_APERCU
        )

    async def sur_bouton(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        q, u, chat = update.callback_query, update.effective_user, update.effective_chat
        if q is None or not service.autoriser(u.id if u else None, chat.type if chat else None):
            return
        await q.answer()
        r = service.bouton(q.data or "")
        await q.edit_message_text(r.texte, link_preview_options=SANS_APERCU)

    async def tic(ctx: ContextTypes.DEFAULT_TYPE) -> None:
        for n in service.notifications():
            try:
                if n.editer:
                    await ctx.bot.edit_message_text(
                        n.texte,
                        chat_id=service.chat_id,
                        message_id=n.editer,
                        link_preview_options=SANS_APERCU,
                    )
                    service.notifie(n, None)
                else:
                    m = await ctx.bot.send_message(
                        service.chat_id,
                        n.texte,
                        reply_markup=clavier(n.boutons),
                        link_preview_options=SANS_APERCU,
                    )
                    service.notifie(n, m.message_id)
                    for k, video in enumerate(n.videos, 1):  # une vidéo par partie, dans l'ordre
                        await envoyer_video(ctx, n.tache_id, Path(video), k, len(n.videos))
            except TelegramError as e:
                log.warning(
                    "envoi Telegram impossible",
                    extra={"donnees": {"tache": n.tache_id, "erreur": str(e)}},
                )
                if n.editer:  # message trop ancien ou supprimé : on n'insiste pas
                    service.notifie(n, None)

    async def envoyer_video(
        ctx: ContextTypes.DEFAULT_TYPE, tache: int, chemin: Path, partie: int, parties: int
    ) -> None:
        """Une seule tentative : envoyée, la copie est supprimée ; sinon elle reste sur le VPS."""
        suite = f" — partie {partie}/{parties}" if parties > 1 else ""
        try:
            with chemin.open("rb") as f:
                await ctx.bot.send_video(
                    service.chat_id,
                    f,
                    caption=f"🎬 Vidéo de la tâche n°{tache}{suite}",
                    supports_streaming=True,
                    read_timeout=600,
                    write_timeout=600,
                )
            chemin.unlink(missing_ok=True)
        except (TelegramError, OSError) as e:
            log.warning("vidéo non envoyée", extra={"donnees": {"tache": tache, "erreur": str(e)}})
            await ctx.bot.send_message(
                service.chat_id,
                f"⚠️ Vidéo de la tâche n°{tache}{suite} non envoyée ({e}). Elle reste sur le VPS : {chemin}",
            )

    async def tic_budget(ctx: ContextTypes.DEFAULT_TYPE) -> None:
        for texte in service.alertes_budget():
            await ctx.bot.send_message(service.chat_id, texte)

    app.add_handler(CallbackQueryHandler(sur_bouton))
    app.add_handler(MessageHandler(filters.TEXT, sur_message))
    assert app.job_queue is not None, "installer python-telegram-bot[job-queue]"
    app.job_queue.run_repeating(tic, interval=service.s.controle.intervalle_s, first=5)
    app.job_queue.run_repeating(
        tic_budget, interval=service.s.controle.intervalle_budget_s, first=30
    )
    return app


def main() -> int:
    from .. import db
    from ..config import charger, secret
    from ..journal import configurer

    configurer()
    s = charger()
    conn = db.connecter(s.chemins.base_agent, db.SCHEMA_AGENT)
    budget = ClientBudgetHTTP(
        f"http://{s.budget.hote}:{s.budget.port}", secret("AGENT_PROXY_ADMIN_TOKEN")
    )
    service = ServiceControle(s, conn, int(secret("TELEGRAM_CHAT_ID")), budget)
    log.info("bot Contrôle démarré")
    construire(secret("TELEGRAM_CONTROLE_TOKEN"), service).run_polling(
        allowed_updates=Update.ALL_TYPES
    )
    return 0
