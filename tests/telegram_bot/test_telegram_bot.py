"""Tests for TelegramBot.send_message -- retries transient failures, never raises."""

from unittest.mock import MagicMock

import pytest
import requests

from telegram_bot import telegram_bot
from telegram_bot.telegram_bot import TelegramBot


@pytest.fixture
def bot(monkeypatch):
    monkeypatch.setattr(telegram_bot, "get_telegram_user_id", lambda: 42)
    monkeypatch.setattr(telegram_bot.time, "sleep", lambda s: None)
    return TelegramBot("token")


def _response(status, body=None):
    response = MagicMock(spec=requests.Response)
    response.status_code = status
    response.ok = status < 400
    response.text = str(body)
    response.json.return_value = body or {}
    return response


@pytest.fixture
def post(monkeypatch):
    """Queue up outcomes for successive POSTs: a status code, a Response, or an exception."""
    outcomes, calls = [], []

    def fake_post(url, json, timeout):
        calls.append(json)
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome if isinstance(outcome, MagicMock) else _response(outcome)

    monkeypatch.setattr(telegram_bot.requests, "post", fake_post)
    return outcomes, calls


def test_sends_once_on_success(bot, post):
    outcomes, calls = post
    outcomes.append(200)
    assert bot.send_message_to_me("hi") is True
    assert calls == [{"chat_id": 42, "text": "hi"}]


def test_retries_connection_reset(bot, post):
    outcomes, calls = post
    outcomes.extend([requests.ConnectionError("Connection reset by peer"), 200])
    assert bot.send_message_to_me("hi") is True
    assert len(calls) == 2


def test_retries_server_errors_and_rate_limits(bot, post, monkeypatch):
    slept = []
    monkeypatch.setattr(telegram_bot.time, "sleep", slept.append)
    outcomes, calls = post
    outcomes.extend([502, _response(429, {"parameters": {"retry_after": 3}}), 200])
    assert bot.send_message_to_me("hi") is True
    assert len(calls) == 3
    assert slept == [1.0, 3.0]


def test_gives_up_without_raising(bot, post):
    outcomes, calls = post
    outcomes.extend([requests.ConnectionError("down")] * telegram_bot.SEND_ATTEMPTS)
    assert bot.send_message_to_me("hi") is False
    assert len(calls) == telegram_bot.SEND_ATTEMPTS


def test_does_not_retry_client_errors(bot, post):
    outcomes, calls = post
    outcomes.append(400)
    assert bot.send_message_to_me("hi") is False
    assert len(calls) == 1
