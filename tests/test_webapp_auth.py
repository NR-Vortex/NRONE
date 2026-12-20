import time
import urllib.parse
import hashlib
import hmac

import pytest

from backend.services.webapp_auth import validate_telegram_init_data


def make_init_data(monkeypatch, auth_date=None, user_id=123):
    token = "123456:TEST_TOKEN"
    monkeypatch.setattr("backend.services.webapp_auth.settings.BOT_TOKEN", token)
    values = {"auth_date": str(auth_date or int(time.time())), "user": '{"id": %d}' % user_id, "query_id": "q"}
    check = "\n".join(f"{key}={values[key]}" for key in sorted(values))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    values["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(values)


def test_valid_init_data(monkeypatch):
    assert validate_telegram_init_data(make_init_data(monkeypatch)) == 123


def test_invalid_signature(monkeypatch):
    with pytest.raises(ValueError):
        validate_telegram_init_data(make_init_data(monkeypatch) + "x")


def test_expired_init_data(monkeypatch):
    with pytest.raises(ValueError):
        validate_telegram_init_data(make_init_data(monkeypatch, int(time.time()) - 301))


def test_future_init_data(monkeypatch):
    with pytest.raises(ValueError):
        validate_telegram_init_data(make_init_data(monkeypatch, int(time.time()) + 31))
