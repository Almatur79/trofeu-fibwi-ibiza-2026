"""Operational login codes carry an identity and its high-entropy Auth password."""
from collections import deque
import base64
import binascii
import json
import re
import threading
import time

OPERATIONAL = frozenset({'admin', 'field_operator'})
EMAIL = re.compile(r'[A-Za-z0-9._%+-]{1,120}@[A-Za-z0-9.-]{1,120}')
PASSWORD = re.compile(r'[A-Za-z0-9_-]{32,100}')


def encode(email, password):
    if not EMAIL.fullmatch(email) or not PASSWORD.fullmatch(password):
        raise ValueError('La cuenta no tiene un formato apto para código personal.')
    selector = base64.urlsafe_b64encode(email.encode()).decode().rstrip('=')
    return f'T1.{selector}.{password}'


def decode(code):
    if not isinstance(code, str) or len(code) > 450:
        raise ValueError('Código inválido.')
    try:
        version, selector, password = code.strip().split('.')
        email = base64.urlsafe_b64decode(selector + '=' * (-len(selector) % 4)).decode('ascii')
        if version != 'T1' or encode(email, password) != code.strip():
            raise ValueError
        return email, password
    except (ValueError, UnicodeError, binascii.Error):
        raise ValueError('Código inválido.') from None


def revocation_until(token, now):
    """The token has already been validated by Auth before this is called."""
    try:
        payload = token.split('.')[1]
        claims = json.loads(base64.urlsafe_b64decode(payload + '=' * (-len(payload) % 4)))
        expiry = claims['exp']
        if type(expiry) is int:
            return max(now + 900, expiry + 60)
    except (IndexError, ValueError, UnicodeError, KeyError, TypeError):
        pass
    return now + 86400


class LoginAttempts:
    """Bound unsuccessful attempts per account. Supabase also limits token requests."""

    def __init__(self):
        self.lock = threading.Lock()
        self.windows = {}
        self.admitted = deque()

    def admit(self, account, now=None):
        now = time.monotonic() if now is None else now
        with self.lock:
            while self.admitted and self.admitted[0] <= now - 60:
                self.admitted.popleft()
            if len(self.admitted) >= 90:
                return False
            self.windows = {key: value for key, value in self.windows.items() if value[0] > now}
            if account not in self.windows and len(self.windows) >= 1024:
                return False
            until, count = self.windows.get(account, (now + 60, 0))
            if count >= 5:
                return False
            self.windows[account] = until, count + 1
            self.admitted.append(now)
            return True

    def success(self, account):
        with self.lock:
            self.windows.pop(account, None)
