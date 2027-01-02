from urllib.parse import urlparse

PROVIDERS = [
    {
        "id": "perplexity",
        "name": "Perplexity",
        "url": "https://www.perplexity.ai",
        "allowed_hosts": ["www.perplexity.ai", "perplexity.ai"],
    },
    {
        "id": "chatgpt",
        "name": "ChatGPT",
        "url": "https://chatgpt.com",
        "allowed_hosts": ["chatgpt.com", "www.chatgpt.com", "chat.openai.com"],
    },
    {
        "id": "deepseek",
        "name": "DeepSeek",
        "url": "https://chat.deepseek.com",
        "allowed_hosts": ["chat.deepseek.com"],
    },
    {
        "id": "antigravity",
        "name": "Antigravity",
        "url": "https://antigravity.google.com",
        "allowed_hosts": ["antigravity.google.com", "antigravity.google"],
    },
    {
        "id": "grok",
        "name": "Grok",
        "url": "https://grok.com",
        "allowed_hosts": ["grok.com", "www.grok.com"],
    },
    {
        "id": "claude",
        "name": "Claude",
        "url": "https://claude.ai",
        "allowed_hosts": ["claude.ai", "www.claude.ai"],
    },
    {
        "id": "odysseus",
        "name": "Odysseus",
        "url": "http://localhost:7011",
        "allowed_hosts": ["localhost", "127.0.0.1"],
    },
]

BY_ID = {p["id"]: p for p in PROVIDERS}

AUTH_HOSTS = [
    "accounts.google.com",
    "accounts.youtube.com",
    "myaccount.google.com",
    "consent.google.com",
    "gds.google.com",
    "ogs.google.com",
    "appleid.apple.com",
    "idmsa.apple.com",
    "login.microsoftonline.com",
    "auth.openai.com",
    "auth0.openai.com",
]

AUTH_SUFFIXES = (
    "google.com",
    "apple.com",
    "microsoftonline.com",
    "openai.com",
)


def is_allowed_url(provider, url):
    if not isinstance(url, str):
        return False
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    allowed = [h.lower() for h in provider.get("allowed_hosts", [])]
    host = (parsed.hostname or "").lower()
    if host not in allowed:
        return False
    if parsed.scheme == "https":
        return True
    # allow http only for localhost / loopback providers (e.g. Odysseus)
    if parsed.scheme == "http" and host in ("localhost", "127.0.0.1"):
        return True
    return False


def is_auth_url(url, broad=False):
    if not isinstance(url, str):
        return False
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    if parsed.scheme != "https":
        return False
    host = (parsed.hostname or "").lower()
    if host in AUTH_HOSTS:
        return True
    if broad:
        for suffix in AUTH_SUFFIXES:
            if host == suffix or host.endswith("." + suffix):
                return True
    return False


def is_popup_url(provider, url, broad_auth=False):
    if not url or url == "about:blank":
        return True
    return is_allowed_url(provider, url) or is_auth_url(url, broad=broad_auth)