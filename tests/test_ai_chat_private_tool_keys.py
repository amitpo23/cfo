"""Keys starting with "_" are the server's, never the model's.

Tool functions take private keyword arguments (`_user_id`, `_channel`,
`_channel_external_id`) that the chat service injects from the authenticated
session. The model's tool input is untrusted: every `_`-prefixed key it carries
is dropped before the call, on the live turn and when a confirmed pending
action is replayed, so it can neither set a private argument the server leaves
unset nor collide with one the server sets.
"""
import asyncio
from types import SimpleNamespace

from cfo.database import SessionLocal
from cfo.models import ChatMessage, User
from cfo.services import ai_chat_service
from cfo.services.ai_chat_service import AIChatService
from cfo.services.ai_chat_tools import TOOLS, ChatTool

_SPOOFED = {"_today": "2020-01-01", "_user_id": "x", "_channel": "telegram", "_channel_external_id": "999"}


def _recording_tool(name, *, category="read", needs_user=False, needs_channel=False, policy_action=None):
    seen: list[dict] = []

    async def fn(db, org_id, **kwargs):
        seen.append(kwargs)
        return {"status": "ok"}

    tool = ChatTool(
        name=name, description="כלי בדיקה", input_schema={"type": "object", "properties": {}},
        category=category, fn=fn, needs_user=needs_user, needs_channel=needs_channel,
        policy_action=policy_action,
    )
    return tool, seen


class _FakeMessages:
    def __init__(self, responses):
        self._responses = list(responses)

    async def create(self, **kwargs):
        return self._responses.pop(0)


def _run_live_turn(monkeypatch, org_id, tool_name, tool_input, **service_kwargs):
    responses = [
        SimpleNamespace(stop_reason="tool_use", usage=None, content=[
            SimpleNamespace(type="tool_use", id="t1", name=tool_name, input=tool_input),
        ]),
        SimpleNamespace(stop_reason="end_turn", usage=None, content=[SimpleNamespace(type="text", text="ok")]),
    ]
    fake = SimpleNamespace(messages=_FakeMessages(responses))
    monkeypatch.setattr(AIChatService, "_make_client", lambda self: fake)
    with SessionLocal() as db:
        user_id = db.query(User.id).filter(User.organization_id == org_id).scalar()
        asyncio.run(AIChatService(db, org_id, user_id, **service_kwargs).send_message("s-private", "שאלה"))
    return user_id


def test_live_turn_drops_model_private_keys_for_a_plain_tool(monkeypatch, fresh_org):
    tool, seen = _recording_tool("zz_plain_probe")
    monkeypatch.setitem(TOOLS, tool.name, tool)
    _run_live_turn(monkeypatch, fresh_org()["org_id"], tool.name, {"query": "q", **_SPOOFED})
    assert seen == [{"query": "q"}]


def test_live_turn_keeps_server_injected_identity(monkeypatch, fresh_org):
    tool, seen = _recording_tool("zz_user_probe", needs_user=True)
    monkeypatch.setitem(TOOLS, tool.name, tool)
    user_id = _run_live_turn(monkeypatch, fresh_org()["org_id"], tool.name, {"query": "q", **_SPOOFED})
    assert seen == [{"query": "q", "_user_id": user_id}]


def test_live_turn_keeps_server_injected_channel(monkeypatch, fresh_org):
    tool, seen = _recording_tool("zz_channel_probe", needs_user=True, needs_channel=True)
    monkeypatch.setitem(TOOLS, tool.name, tool)
    user_id = _run_live_turn(
        monkeypatch, fresh_org()["org_id"], tool.name, dict(_SPOOFED),
        channel="whatsapp", channel_external_id="97250000001",
    )
    assert seen == [{"_user_id": user_id, "_channel": "whatsapp", "_channel_external_id": "97250000001"}]


def _confirm_pending(monkeypatch, org_id, tool, tool_input):
    monkeypatch.setattr(AIChatService, "_tool_policy_decision", lambda self, *a, **k: None)
    with SessionLocal() as db:
        user_id = db.query(User.id).filter(User.organization_id == org_id).scalar()
        msg = ChatMessage(
            organization_id=org_id, user_id=user_id, session_id="s-private-replay",
            role="assistant", content="לאשר?", action_status="pending",
            pending_action=ai_chat_service._pending_action_envelope(tool, tool_input),
        )
        db.add(msg)
        db.commit()
        asyncio.run(AIChatService(db, org_id, user_id).confirm_action(msg.id))
    return user_id


def test_pending_replay_drops_model_private_keys(monkeypatch, fresh_org):
    tool, seen = _recording_tool("zz_plain_write_probe", category="write",
                                 policy_action="expenses.manage_categories")
    monkeypatch.setitem(TOOLS, tool.name, tool)
    _confirm_pending(monkeypatch, fresh_org()["org_id"], tool, {"key": "office", **_SPOOFED})
    assert seen == [{"key": "office"}]


def test_pending_replay_keeps_server_injected_identity(monkeypatch, fresh_org):
    tool, seen = _recording_tool("zz_user_write_probe", category="write", needs_user=True,
                                 policy_action="expenses.manage_categories")
    monkeypatch.setitem(TOOLS, tool.name, tool)
    user_id = _confirm_pending(monkeypatch, fresh_org()["org_id"], tool, {"key": "office", **_SPOOFED})
    assert seen == [{"key": "office", "_user_id": user_id, "_channel": "web"}]


def test_cash_forecast_clock_is_not_a_tool_argument():
    import inspect

    params = inspect.signature(TOOLS["get_cash_forecast"].fn).parameters
    assert "_today" not in params
