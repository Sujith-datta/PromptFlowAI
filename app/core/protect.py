"""Protect private strings with user-scoped Windows DPAPI. No secrets or keys in source."""

import os, base64


def protect(text):
    if os.name != "nt" or not text:
        return text
    import win32crypt

    data = win32crypt.CryptProtectData(
        text.encode(), "PromptFlowAI", None, None, None, 1
    )
    return "dpapi:" + base64.b64encode(data).decode("ascii")


def reveal(text):
    if os.name != "nt" or not text.startswith("dpapi:"):
        return text
    import win32crypt

    return win32crypt.CryptUnprotectData(
        base64.b64decode(text[6:]), None, None, None, 1
    )[1].decode()
