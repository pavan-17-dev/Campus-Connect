"""
Thin wrapper around the official Google Gen AI SDK (google-genai).

* The API key comes only from settings.GEMINI_API_KEY (an environment variable)
  and never leaves the server.
* Every SDK / network failure is translated into one of the API exceptions in
  ai_features.exceptions, so views return a helpful JSON error instead of a 500.
"""
import logging
import time
from functools import lru_cache

import httpx
from django.conf import settings
from google import genai
from google.genai import errors, types

from .exceptions import AIEmptyResponse, AIRateLimited, AIServiceUnavailable, AITimeout

logger = logging.getLogger(__name__)


def is_configured():
    return bool(settings.GEMINI_API_KEY)


@lru_cache(maxsize=2)
def _client(api_key, timeout_seconds):
    return genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=timeout_seconds * 1000))


def _config(system_instruction, temperature, max_output_tokens, response_schema, use_thinking=True, model=None):
    kwargs = {
        "system_instruction": system_instruction,
        "temperature": temperature,
        "max_output_tokens": max_output_tokens,
    }
    thinking = _thinking_config(model) if use_thinking else None
    if thinking is not None:
        kwargs["thinking_config"] = thinking
    if response_schema is not None:
        kwargs["response_mime_type"] = "application/json"
        kwargs["response_schema"] = response_schema
    return types.GenerateContentConfig(**kwargs)


THINKING_LEVELS = {"MINIMAL", "LOW", "MEDIUM", "HIGH"}


def _thinking_config(model=None):
    """Gemini 2.x takes a thinking *budget* (tokens); Gemini 3+ takes a thinking *level*."""
    model = (model or settings.GEMINI_MODEL).lower().removeprefix("models/")
    if model.startswith(("gemini-1", "gemini-2")):
        budget = str(settings.GEMINI_THINKING_BUDGET).strip().lower()
        if budget in ("", "none"):
            return None
        return types.ThinkingConfig(thinking_budget=int(budget))
    level = str(getattr(settings, "GEMINI_THINKING_LEVEL", "")).strip().upper()
    return types.ThinkingConfig(thinking_level=level) if level in THINKING_LEVELS else None


def _scrub(text):
    """Never let the API key appear in logs or responses."""
    text = str(text or "")
    return text.replace(settings.GEMINI_API_KEY, "***") if settings.GEMINI_API_KEY else text


def describe_error(exc):
    """(short reason, how to fix it) for a Gemini/network error – used by views and check_gemini."""
    if isinstance(exc, errors.APIError):
        message = _scrub(getattr(exc, "message", "") or exc)
        status = getattr(exc, "status", "") or ""
        reason = f"{exc.code} {status}: {message}".strip()
        lower = message.lower()
        if "api key" in lower and ("invalid" in lower or "not valid" in lower or "expired" in lower):
            fix = ("The API key is wrong or expired. Create a new key at https://aistudio.google.com/apikey and "
                   "paste it into backend/.env as GEMINI_API_KEY=... (no quotes or spaces), then restart.")
        elif "location" in lower and "not supported" in lower:
            fix = "The Gemini API is not available in this region/account. Try another Google account or network."
        elif exc.code == 403:
            fix = ("This key is not allowed to use the Gemini API (restricted key or API disabled in its Google "
                   "Cloud project). Create a new key in Google AI Studio.")
        elif exc.code == 404:
            fix = (f"The model '{settings.GEMINI_MODEL}' is not available to your key. Run "
                   "'python manage.py check_gemini --list-models' and set GEMINI_MODEL in backend/.env to one of "
                   "the listed models, then restart.")
        elif exc.code == 429:
            fix = "Free-tier rate limit or quota reached. Wait a minute, or check usage in Google AI Studio."
        elif "thinking" in lower:
            fix = ("This model does not accept the thinking setting. Put GEMINI_THINKING_LEVEL= and "
                   "GEMINI_THINKING_BUDGET= (both empty) in backend/.env.")
        elif exc.code == 503:
            fix = ("Google's servers for this model are overloaded right now (temporary). Try again shortly, or "
                   "use another model: set GEMINI_MODEL or GEMINI_FALLBACK_MODELS in backend/.env.")
        elif exc.code and exc.code >= 500:
            fix = "Google's service had a temporary problem. Try again in a few minutes."
        else:
            fix = "See the message from Google above."
        return reason, fix
    if isinstance(exc, httpx.TimeoutException):
        return (f"timed out after {settings.GEMINI_TIMEOUT_SECONDS}s",
                "Slow or blocked connection. Check your internet, or raise GEMINI_TIMEOUT_SECONDS.")
    if isinstance(exc, httpx.HTTPError):
        return (f"network error: {_scrub(exc)}",
                "The server could not reach generativelanguage.googleapis.com. Check the internet connection, "
                "proxy, VPN, firewall or antivirus web protection.")
    return _scrub(exc), "Unexpected error – see the server log."


def _unavailable(exc):
    """503 for the frontend. On your own computer (DEBUG=True) it also says *why*."""
    detail = AIServiceUnavailable.default_detail
    if settings.DEBUG:
        reason, fix = describe_error(exc)
        detail = f"{detail} [Debug info – Gemini said: {reason}. Fix: {fix}]"
    return AIServiceUnavailable(detail)


# Errors where trying another model makes sense: overloaded (503), quota for this
# model (429), model not available (404), Google-side errors (500/502).
FALLBACK_CODES = {404, 429, 500, 502, 503}
# Errors worth waiting for and asking the *same* model again.
RETRY_CODES = {500, 502, 503}


def candidate_models():
    """GEMINI_MODEL first, then GEMINI_FALLBACK_MODELS (no duplicates)."""
    models = []
    for name in [settings.GEMINI_MODEL, *getattr(settings, "GEMINI_FALLBACK_MODELS", [])]:
        name = name.strip()
        if name and name not in models:
            models.append(name)
    return models


def generate_with_model(contents, *, system_instruction, temperature=0.7, max_output_tokens=800,
                        response_schema=None, models=None):
    """Like generate(), but also returns which model answered: (text, model)."""
    if not is_configured():
        raise AIServiceUnavailable("AI features are not configured on the server (GEMINI_API_KEY is missing).")

    client = _client(settings.GEMINI_API_KEY, settings.GEMINI_TIMEOUT_SECONDS)
    models = models or candidate_models()

    def call(model, use_thinking=True):
        return client.models.generate_content(
            model=model,
            contents=contents,
            config=_config(system_instruction, temperature, max_output_tokens, response_schema, use_thinking, model),
        )

    def call_with_thinking_retry(model):
        try:
            return call(model)
        except errors.APIError as exc:
            # Some models reject the thinking setting – retry once without it instead of failing.
            if exc.code == 400 and "thinking" in str(getattr(exc, "message", "")).lower():
                logger.info("Gemini model %s rejected the thinking setting; retrying without it", model)
                return call(model, use_thinking=False)
            raise

    deadline = time.monotonic() + settings.GEMINI_MAX_WAIT_SECONDS

    def call_with_retries(model):
        """Busy model? Wait 2 s, 4 s, 8 s… and ask again (within the overall time limit)."""
        for attempt in range(settings.GEMINI_RETRIES + 1):
            try:
                return call_with_thinking_retry(model)
            except errors.APIError as exc:
                delay = 2 ** (attempt + 1)
                out_of_time = time.monotonic() + delay + settings.GEMINI_TIMEOUT_SECONDS / 2 > deadline
                if exc.code not in RETRY_CODES or attempt == settings.GEMINI_RETRIES or out_of_time:
                    raise
                logger.info("Gemini model %s is busy (%s) – waiting %ss and trying again (%s/%s)",
                            model, exc.code, delay, attempt + 1, settings.GEMINI_RETRIES)
                time.sleep(delay)

    for index, model in enumerate(models):
        has_backup = index < len(models) - 1
        try:
            response = call_with_retries(model)
        except errors.APIError as exc:
            reason, fix = describe_error(exc)
            if exc.code in FALLBACK_CODES and has_backup:
                logger.warning("Gemini model %s failed (%s) – trying backup model %s", model, reason, models[index + 1])
                continue
            logger.warning("Gemini API error (%s) – %s | Fix: %s", model, reason, fix)
            if exc.code == 429:
                raise AIRateLimited()
            if exc.code in (408, 504):
                raise AITimeout()
            raise _unavailable(exc)
        except httpx.TimeoutException as exc:
            # No fallback after a timeout: the student has already waited long enough.
            logger.warning("Gemini request to %s %s", model, describe_error(exc)[0])
            raise AITimeout()
        except httpx.HTTPError as exc:
            reason, fix = describe_error(exc)
            logger.warning("Gemini %s | Fix: %s", reason, fix)
            raise _unavailable(exc)

        text = (getattr(response, "text", None) or "").strip()
        if not text:  # e.g. blocked by safety filters
            raise AIEmptyResponse()
        if index:
            logger.info("Gemini answered with backup model %s", model)
        return text, model


def generate(contents, *, system_instruction, temperature=0.7, max_output_tokens=800, response_schema=None):
    """Call Gemini and return the response text. Raises ai_features.exceptions.* on failure."""
    text, _model = generate_with_model(
        contents, system_instruction=system_instruction, temperature=temperature,
        max_output_tokens=max_output_tokens, response_schema=response_schema,
    )
    return text
