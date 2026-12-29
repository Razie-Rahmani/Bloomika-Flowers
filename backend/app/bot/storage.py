"""Keeps aiogram conversation state in the database."""
from aiogram.fsm.storage.base import BaseStorage

from ..orm import FsmState, Session


def _key(k) -> str:
    return f"{k.bot_id}:{k.chat_id}:{k.user_id}:{k.destiny}"


def _write(key, **values) -> None:
    with Session.begin() as s:
        row = s.get(FsmState, _key(key))
        if not row:
            row = FsmState(key=_key(key), data={})
            s.add(row)
        for name, value in values.items():
            setattr(row, name, value)


class DbStorage(BaseStorage):
    async def set_state(self, key, state=None):
        _write(key, state=getattr(state, "state", state))

    async def get_state(self, key):
        with Session() as s:
            row = s.get(FsmState, _key(key))
            return row.state if row else None

    async def set_data(self, key, data):
        _write(key, data=dict(data))

    async def get_data(self, key):
        with Session() as s:
            row = s.get(FsmState, _key(key))
            return dict(row.data) if row else {}

    async def close(self):
        pass
