import unittest
from unittest.mock import AsyncMock, MagicMock

from main import expert_card, meeting_card, deliver, typed


class ChatTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.api = MagicMock(mini='https://example.org/mini', request=AsyncMock())
        self.rows = [dict(id=i, role="ML", name="Илья", bio="Камеры", tags=["ИИ"]) for i in [3,5]]

    def test_guest(self):
        text, ui = expert_card(self.api, dict(user=None, rows=self.rows), 0)
        self.assertIn("войдите", text)
        self.assertEqual(ui.inline_keyboard[0][0].callback_data,"page:1")
        self.assertEqual(ui.inline_keyboard[-1][0].web_app.url,self.api.mini)

    def test_without_domain(self):
        self.api.mini = ''
        text, ui = expert_card(self.api, dict(user=None, rows=self.rows), 0)
        self.assertIn('/link', text)
        self.assertFalse(any(b.web_app for row in ui.inline_keyboard for b in row))

    def test_search(self):
        text, ui = expert_card(self.api, dict(user=dict(kind="startup"), rows=self.rows), 1)
        self.assertIn("2 из 2", text)
        self.assertEqual(ui.inline_keyboard[0][0].callback_data,"ask:5")

    def test_roles(self):
        for kind, status, expected in [('expert','pending','accepted:4'),('startup','pending','cancelled:4'),('startup','accepted','finish:4')]:
            _, ui = meeting_card(self.api, dict(user=dict(kind=kind), invites=[
                dict(id=4, name='Илья', project='Оптика',task='Камеры',status=status)]))
            self.assertEqual(ui.inline_keyboard[0][0].callback_data, expected)

    async def test_send(self):
        state=AsyncMock()
        state.get_data.return_value={'ask':5}
        message=MagicMock(text="Подготовить пилот",answer=AsyncMock())
        message.from_user.id=123
        await typed(message,state,self.api)
        self.api.request.assert_awaited_once_with('/invites',123,'POST',json={'expert':5,'task':message.text})
        state.clear.assert_awaited_once()

    async def test_delivery(self):
        bot=AsyncMock()
        self.api.request.side_effect=[[dict(id=8,invite_id=4,status='pending',text='Запрос',chat_id=123)],True]
        await deliver(bot,self.api)
        self.assertEqual(bot.send_message.await_args.args,(123,'Запрос'))
        self.api.request.assert_awaited_with('/telegram/outbox/8/ack',method='POST',json={})
