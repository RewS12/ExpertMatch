"""Telegram identities and transactional notifications shared by the bot and Mini App."""
import hashlib
import hmac
import json
import os
import time
from urllib.parse import parse_qsl

from fastapi import HTTPException, Request


def migrate(c):
    c.execute("""
        ALTER TABLE accounts ADD COLUMN IF NOT EXISTS telegram_id bigint UNIQUE,
            ADD COLUMN IF NOT EXISTS contact text;
        CREATE TABLE IF NOT EXISTS telegram_codes(
            uid int PRIMARY KEY REFERENCES accounts ON DELETE CASCADE,
            digest text NOT NULL UNIQUE, expires timestamptz NOT NULL
        );
        CREATE TABLE IF NOT EXISTS telegram_outbox(
            id bigserial PRIMARY KEY, chat_id bigint NOT NULL, text text NOT NULL,
            invite_id int, status text NOT NULL, attempts int DEFAULT 0,
            available timestamptz DEFAULT now()
        )
    """)


def require_bot(request: Request):
    secret = os.getenv('BOT_API_SECRET', '')
    supplied = request.headers.get('x-bot-secret', '')
    if len(secret) < 32 or not hmac.compare_digest(secret.encode(), supplied.encode()):
        raise HTTPException(403, 'Только для сервиса бота')


def verify(raw: str, token: str) -> int:
    if not token:
        raise HTTPException(503, 'Telegram ещё не подключён')
    try:
        fields = parse_qsl(raw, strict_parsing=True, keep_blank_values=True, max_num_fields=32)
        params = dict(fields)
        if len(params) != len(fields):
            raise ValueError
        received = params.pop('hash')
        message = '\n'.join(f'{key}={params[key]}' for key in sorted(params))
        key = hmac.digest(b'WebAppData', token.encode(), 'sha256')
        expected = hmac.new(key, message.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, received):
            raise ValueError
        if not -30 <= time.time() - int(params['auth_date']) <= 3600:
            raise ValueError
        uid = json.loads(params['user'])['id']
        if type(uid) is not int or not 0 < uid < 2**63:
            raise ValueError
        return uid
    except (ValueError, TypeError, KeyError):
        raise HTTPException(401, 'Откройте приложение заново из Telegram') from None


def identity(r: Request):
    if 'x-bot-secret' in r.headers or 'x-telegram-id' in r.headers:
        require_bot(r)
        raw = r.headers.get('x-telegram-id', '')
        if not raw.isascii() or not raw.isdigit() or len(raw)>19 or not 0<int(raw)<2**63:
            raise HTTPException(400, 'Некорректный Telegram ID')
        return int(raw)
    if 'x-telegram-init-data' in r.headers:
        return verify(r.headers['x-telegram-init-data'], os.getenv('BOT_TOKEN',''))
    return None


def notice(c, invite_id, status):
    row = c.execute("""
        SELECT i.task, i.result, a.name AS project, a.telegram_id AS team,
               e.name, e.contact, x.telegram_id AS mentor
        FROM invites i JOIN accounts a ON a.id=i.owner
        JOIN experts e ON e.id=i.expert LEFT JOIN accounts x ON x.eid=e.id
        WHERE i.id=%s
    """, (invite_id,)).fetchone()
    recipient = row['team'] if status in ('accepted','declined') else row['mentor']
    if not recipient:
        return
    title = {
        'pending': f"Новая заявка от проекта «{row['project']}»",
        'accepted': f"{row['name']} принимает приглашение. Контакт для связи доступен во встречах.",
        'declined': f"{row['name']} отклоняет приглашение.",
        'cancelled': f"Проект «{row['project']}» отменил запрос.",
        'done': f"Итог встречи с проектом «{row['project']}» сохранён."
    }[status]
    c.execute('INSERT INTO telegram_outbox(chat_id,text,invite_id,status) VALUES(%s,%s,%s,%s)',
              (recipient, title+'\n\n'+row['task'][:500], invite_id, status))


def claim(c):
    return c.execute("""
        WITH batch AS (
            SELECT o.id FROM telegram_outbox o
            WHERE available<=now() AND attempts<8
            ORDER BY id LIMIT 10 FOR UPDATE SKIP LOCKED
        )
        UPDATE telegram_outbox o SET attempts=attempts+1,
            available=now()+interval '90 seconds'
        FROM batch WHERE o.id=batch.id
        RETURNING o.id, o.chat_id, o.text, o.invite_id, o.status
    """).fetchall()
