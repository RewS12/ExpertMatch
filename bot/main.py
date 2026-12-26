"""Private Telegram conversations for ExpertMatch. The API owns identity and access."""
import asyncio
import logging
import os
from contextlib import suppress
from urllib.parse import urlparse

import aiohttp
from aiogram import Bot, Dispatcher, F, Router
from aiogram.exceptions import TelegramAPIError, TelegramRetryAfter
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import SimpleEventIsolation
from aiogram.types import (
    BotCommand, CallbackQuery, InlineKeyboardButton as Button,
    InlineKeyboardMarkup, Message, WebAppInfo,
)

log = logging.getLogger("expertmatch")
router = Router()
router.message.filter(F.chat.type == "private")
router.callback_query.filter(F.message.chat.type == "private")


class ServiceError(Exception):
    pass


class API:
    def __init__(self, session, url, secret, mini):
        self.session = session
        self.url = url.rstrip("/")
        self.secret = secret
        self.mini = mini

    async def request(self, path, uid=None, method="GET", **extra):
        headers = {"X-ExpertMatch": "1", "X-Bot-Secret": self.secret}
        if uid is not None:
            headers["X-Telegram-Id"] = str(uid)
        try:
            async with self.session.request(
                method, self.url + path, headers=headers, allow_redirects=False, **extra
            ) as response:
                data = await response.json()
                if 200 <= response.status < 300:
                    return data
                if isinstance(data, dict) and isinstance(data.get("detail"), str):
                    raise ServiceError(data["detail"])
        except (aiohttp.ClientError, TimeoutError, ValueError):
            pass
        raise ServiceError("Нет ответа от ExpertMatch. Попробуйте ещё раз через минуту.")

    async def data(self, uid, q=""):
        return await self.request("/data", uid, params={"q": q, "free": "true"})


def btn(text, key):
    return Button(text=text, callback_data=key)


def keyboard(api, *rows):
    if not api.mini:
        return InlineKeyboardMarkup(inline_keyboard=list(rows))
    app = Button(text="Открыть ExpertMatch", web_app=WebAppInfo(url=api.mini))
    return InlineKeyboardMarkup(inline_keyboard=[*rows, [app]])


def navigation():
    return [btn("Найти эксперта", "search"), btn("Мои встречи", "meet")]


def decisions(i):
    return [btn("Принять", f"accepted:{i}"), btn("Отклонить", f"declined:{i}")]


def pager(prefix, index, total):
    row = []
    if index:
        row.append(btn("← Назад", f"{prefix}:{index - 1}"))
    if index + 1 < total:
        row.append(btn("Далее →", f"{prefix}:{index + 1}"))
    return [row] if row else []


def expert_card(api, data, index):
    items = data["rows"]
    if not items:
        return "Свободных экспертов не найдено. Опишите задачу другими словами.", keyboard(api, navigation())
    index = min(index, len(items) - 1)
    e = items[index]
    text = (f"Эксперт {index + 1} из {len(items)}\n\n{e['name']}\n{e['role'][:200]}\n\n"
            f"{e['bio']}\n\n" + " · ".join(e["tags"]))
    rows = pager("page", index, len(items))
    if not data["user"]:
        text += "\n\nЧтобы пригласить эксперта, войдите как стартап в мини-приложении." if api.mini else "\n\nДля приглашения привяжите кабинет стартапа командой /link."
    elif data["user"]["kind"] == "startup":
        rows.insert(0, [btn("Пригласить", f"ask:{e['id']}")])
    return text, keyboard(api, *rows, navigation())


LABELS = {
    "pending": "Ожидает ответа", "accepted": "Согласована", "done": "Завершена",
    "cancelled": "Запрос отменён", "declined": "Запрос отклонён",
}


def meeting_card(api, data, index=0):
    user = data["user"]
    if not user:
        return ("Войдите в мини-приложении." if api.mini else "Привяжите кабинет командой /link."), keyboard(api, navigation())
    items = data["invites"]
    if not items:
        return "Пока нет приглашений.", keyboard(api, navigation())
    index = min(index, len(items) - 1)
    item = items[index]
    i, status = item["id"], item["status"]
    body = (f"Встреча №{i} • {LABELS[status]}\n\n{item['project']} → {item['name']}"
            f"\n\n{item['task']}")
    if item.get("contact"):
        body += "\n\nСвязаться: " + item["contact"][:300]
    if item.get("result"):
        body += "\n\nИтог: " + item["result"]
    rows = pager("history", index, len(items))
    if status == "pending":
        rows.insert(0, decisions(i) if user["kind"] == "expert"
                    else [btn("Отменить запрос", f"cancelled:{i}")])
    elif status == "accepted" and user["kind"] == "startup":
        rows.insert(0, [btn("Записать итог", f"finish:{i}")])
    return body, keyboard(api, *rows, navigation())


WELCOME = ("ExpertMatch  /  ОСП МФТИ\n\nНапишите, с чем нужна помощь. Например, "
           "«Как организовать пилот на заводе?»\n\n"
           "В мини-приложении можно войти, создать проект или заполнить анкету эксперта.")


@router.message(Command("start", "help", "search", "cancel"))
async def start(message: Message, state: FSMContext, api: API):
    await state.clear()
    text = WELCOME if api.mini else WELCOME.split("В мини-приложении")[0] + "Для встреч свяжите аккаунт с помощью /link."
    await message.answer(text, reply_markup=keyboard(api, navigation()))


@router.message(Command("link"))
async def link(message: Message, state: FSMContext, api: API):
    await state.clear()
    parts = message.text.split()
    if len(parts) != 2 or len(parts[1]) != 20:
        return await message.answer("На компьютере откройте ExpertMatch → Мой кабинет → Подключить Telegram. Скопируйте команду с кодом и отправьте её сюда.")
    try:
        result = await api.request("/telegram/pair", message.from_user.id, "POST", json={"code":parts[1]})
        await message.answer(f"Подключён профиль «{result['name']}».", reply_markup=keyboard(api, navigation()))
    except ServiceError as exc:
        await message.answer(str(exc))


@router.message(Command("meetings"))
async def meetings(message: Message, state: FSMContext, api: API):
    await state.clear()
    try:
        body, markup = meeting_card(api, await api.data(message.from_user.id))
        await message.answer(body, reply_markup=markup)
    except ServiceError as exc:
        await message.answer(str(exc), reply_markup=keyboard(api, navigation()))


@router.message(F.text)
async def typed(message: Message, state: FSMContext, api: API):
    uid = message.from_user.id
    text = message.text.strip()
    pending = await state.get_data()
    limit = 600 if "ask" in pending or "finish" in pending else 500
    if text.startswith("/") or not 2 <= len(text) <= limit:
        return await message.answer(f"Введите от 2 до {limit} символов. Для отмены отправьте /cancel.")
    try:
        if "ask" in pending:
            await api.request("/invites", uid, "POST", json={"expert": pending["ask"], "task": text})
            await state.clear()
            return await message.answer("Приглашение отправлено.", reply_markup=keyboard(api, navigation()))
        if "finish" in pending:
            await api.request(f"/invites/{pending['finish']}", uid, "PATCH", json={"status": "done", "result": text})
            await state.clear()
            return await message.answer("Итог сохранён.", reply_markup=keyboard(api, navigation()))
        data = await api.data(uid, text)
        body, markup = expert_card(api, data, 0)
        sent = await message.answer(body, reply_markup=markup)
        await state.set_data({"q": text, "mid": sent.message_id})
    except ServiceError as exc:
        await state.clear()
        await message.answer(str(exc), reply_markup=keyboard(api, navigation()))


@router.callback_query(F.data)
async def clicked(call: CallbackQuery, state: FSMContext, api: API):
    m = call.message
    if not isinstance(m, Message) or m.chat.id != call.from_user.id:
        return
    await call.answer()
    uid = call.from_user.id
    action, _, value = call.data.partition(":")
    if value and not (value.isascii() and value.isdigit() and len(value) <= 10):
        return
    i = int(value or 0)
    old = await state.get_data()
    try:
        if action == "page":
            if m.message_id != old.get("mid"):
                return await m.answer("Повторите поиск, чтобы обновить эту подборку.")
            body, markup = expert_card(api, await api.data(uid, old["q"]), i)
            return await m.edit_text(body, reply_markup=markup)
        await state.clear()
        if action == "search":
            return await m.answer("Напишите задачу, например «Подготовить заявку на грант».")
        if action in ("meet", "history"):
            body, markup = meeting_card(api, await api.data(uid), i)
            if action == "history":
                return await m.edit_text(body, reply_markup=markup)
            return await m.answer(body, reply_markup=markup)
        if action in ("ask", "finish"):
            data = await api.data(uid)
            if (data["user"] or {}).get("kind") != "startup":
                raise ServiceError("Приглашения доступны стартапам. Для привязки используйте /link.")
            if action == "ask":
                target = next((e for e in data["rows"] if e["id"] == i), None)
                if not target:
                    raise ServiceError("Эксперт сейчас недоступен.")
                prompt = f"Эксперт — {target['name']}. Отправьте текст приглашения одним сообщением."
            else:
                if not any(x["id"] == i and x["status"] == "accepted" for x in data["invites"]):
                    raise ServiceError("Проверьте статус встречи.")
                prompt = f"Встреча №{i}. О чём вы договорились? Итог увидят эксперт и ОСП."
            await state.set_data({action: i})
            return await m.answer(prompt + "\n\nДля отмены отправьте /cancel.")
        if action in ("accepted", "declined", "cancelled"):
            await api.request(f"/invites/{i}", uid, "PATCH", json={"status": action})
            await m.edit_reply_markup(reply_markup=keyboard(api, navigation()))
            return await m.answer(f"Встреча №{i} • {LABELS[action]}", reply_markup=keyboard(api, navigation()))
    except ServiceError as exc:
        await m.answer(str(exc), reply_markup=keyboard(api, navigation()))


async def deliver(bot, api):
    for item in await api.request("/telegram/outbox/claim", method="POST", json={}):
        if item["chat_id"] <= 0:
            continue
        rows = [navigation()]
        if item.get("invite_id") and item["status"] == "pending":
            rows.insert(0, decisions(item["invite_id"]))
        try:
            await bot.send_message(item["chat_id"], item["text"][:4000], reply_markup=keyboard(api, *rows))
        except TelegramRetryAfter as exc:
            await asyncio.sleep(exc.retry_after)
            break
        except TelegramAPIError as exc:
            log.warning("Notification deferred: %s", type(exc).__name__)
            continue
        await api.request(f"/telegram/outbox/{item['id']}/ack", method="POST", json={})


async def notifications(bot, api):
    while True:
        try:
            await deliver(bot, api)
        except ServiceError:
            log.warning("Outbox unavailable")
        await asyncio.sleep(4)


async def main():
    mini = os.environ.get("MINI_APP_URL", "").strip()
    secret = os.environ.get("BOT_API_SECRET", "").strip()
    token = os.environ.get("BOT_TOKEN", "").strip()
    if len(secret)<32 or not token or (mini and (urlparse(mini).scheme != "https" or not urlparse(mini).hostname)):
        raise SystemExit("Set BOT_TOKEN and BOT_API_SECRET (32+ characters). Optional MINI_APP_URL requires HTTPS")
    dp = Dispatcher(events_isolation=SimpleEventIsolation())
    dp.include_router(router)
    async with Bot(token) as bot, aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as session:
        api = API(session, os.environ.get("API_URL", "http://api:8000"), secret, mini)
        await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in (
            ("start", "Открыть ExpertMatch"), ("search", "Найти эксперта"),
            ("link", "Связать кабинет"), ("meetings", "Мои встречи"), ("cancel", "Отменить ввод"))])
        worker = asyncio.create_task(notifications(bot, api))
        try:
            await dp.start_polling(bot, api=api, close_bot_session=False)
        finally:
            worker.cancel()
            with suppress(asyncio.CancelledError):
                await worker


if __name__ == "__main__":
    asyncio.run(main())

