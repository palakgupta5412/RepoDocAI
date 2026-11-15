"""LLM provider layer: Gemini (default) or Groq, with automatic API-key fallback.

Environment (backend/.env):
  LLM_PROVIDER   gemini | groq                 (default gemini, so existing behaviour is unchanged)
  GEMINI_API_KEY / GEMINI_API_KEYS             one key, or comma-separated list
  GROQ_API_KEYS  (or GROQ_API_KEY)             comma-separated list; tried in order
  LLM_MODEL      overrides the default model of the chosen provider
  LLM_TPM        per-key tokens-per-minute budget used for pacing (default 8000 for groq, unlimited for gemini)
  LLM_MAX_TOKENS caps the output tokens requested per call (Groq counts the requested cap against TPM)
"""
import os
import threading
import time

DEFAULT_MODELS = {'gemini': 'gemini-2.5-flash', 'groq': 'llama-3.3-70b-versatile'}
QUOTA_MARKERS = ('429', 'RESOURCE_EXHAUSTED', 'rate_limit', 'Rate limit', 'quota', 'Quota', 'tokens per', 'TPD', 'TPM', 'over capacity', '503')
_lock = threading.Lock()
_next_free = {}  # (provider, key index) -> monotonic time when that key's per-minute token budget has room
_cursor = {}  # provider -> index of the key currently preferred (sticky until it is rate-limited)


def provider():
    return os.getenv('LLM_PROVIDER', 'gemini').strip().lower()


def model_name(prov=None, override=None):
    prov = prov or provider()
    return override or os.getenv('LLM_MODEL') or DEFAULT_MODELS[prov]


def api_keys(prov=None):
    prov = prov or provider()
    raw = []
    for var in (('GEMINI_API_KEYS', 'GEMINI_API_KEY') if prov == 'gemini' else ('GROQ_API_KEYS', 'GROQ_API_KEY')):
        raw += (os.getenv(var) or '').split(',')
    keys = []
    for k in (x.strip() for x in raw):
        if k and k not in keys:
            keys.append(k)
    return keys


def _build(prov, key, model, temperature, max_tokens, timeout):
    if prov == 'groq':
        from langchain_groq import ChatGroq
        return ChatGroq(model=model, api_key=key, temperature=temperature, max_tokens=max_tokens, timeout=timeout, max_retries=0)
    from langchain_google_genai import ChatGoogleGenerativeAI
    return ChatGoogleGenerativeAI(model=model, google_api_key=key, temperature=temperature,
                                  max_output_tokens=max_tokens, timeout=timeout, max_retries=0)


class FallbackLLM:
    """invoke() tries each configured key in order; moves on when a key is rate-limited/exhausted."""

    def __init__(self, prov=None, model=None, temperature=0.3, max_tokens=4096, timeout=90):
        self.prov = prov or provider()
        self.model = model_name(self.prov, model)
        self.keys = api_keys(self.prov)
        if not self.keys:
            raise ValueError('GEMINI_API_KEY is not set in environment variables.' if self.prov == 'gemini'
                             else 'GROQ_API_KEYS is not set in environment variables.')
        cap = int(os.getenv('LLM_MAX_TOKENS') or max_tokens)
        self.cfg = (temperature, min(max_tokens, cap), timeout)
        self.tpm = int(os.getenv('LLM_TPM') or (8000 if self.prov == 'groq' else 0))
        self.last_key_index = None
        self.wait_s = 0.0  # time spent waiting for rate-limit headroom (excluded from latency metrics)

    def _reserve(self, prompt):
        """Pick the key that frees up first and wait for it, so per-minute token limits are not hit."""
        if not self.tpm:
            with _lock:
                return _cursor.get(self.prov, 0) % len(self.keys)
        text = prompt if isinstance(prompt, str) else str(getattr(prompt, 'to_string', lambda: prompt)())
        need = len(text) / 3.2 + self.cfg[1]  # conservative input estimate + requested output cap
        with _lock:
            now = time.monotonic()
            idx = min(range(len(self.keys)), key=lambda i: _next_free.get((self.prov, i), 0))
            wait = max(0.0, _next_free.get((self.prov, idx), 0) - now)
            _next_free[(self.prov, idx)] = max(now, _next_free.get((self.prov, idx), 0)) + 60.0 * need / self.tpm
        self.wait_s += wait
        if wait:
            time.sleep(wait)
        return idx

    def invoke(self, prompt):
        start = self._reserve(prompt)
        last_exc = None
        for step in range(len(self.keys)):
            idx = (start + step) % len(self.keys)
            try:
                result = _build(self.prov, self.keys[idx], self.model, *self.cfg).invoke(prompt)
                with _lock:
                    _cursor[self.prov] = idx
                self.last_key_index = idx
                return result
            except Exception as exc:  # noqa: BLE001 - only quota-type errors trigger fallback
                last_exc = exc
                if not any(m in str(exc) for m in QUOTA_MARKERS):
                    raise
        raise last_exc
