"""
python manage.py check_gemini [--list-models]

Tests the Gemini setup exactly the way the app uses it and explains any problem:
wrong key, model not available, rate limit, network blocked…
"""
import httpx
from django.conf import settings
from django.core.management.base import BaseCommand
from google.genai import errors

from ai_features import gemini


class Command(BaseCommand):
    help = "Check that GEMINI_API_KEY and GEMINI_MODEL work, and explain any problem."

    def add_arguments(self, parser):
        parser.add_argument("--list-models", action="store_true", help="List the models your key can use")
        parser.add_argument("--model", help="Test only this model (e.g. gemini-3.5-flash)")

    def handle(self, *args, list_models=False, model=None, **options):
        key = settings.GEMINI_API_KEY
        if not key:
            self.stdout.write(self.style.ERROR(
                "GEMINI_API_KEY is empty. Add it to backend/.env (GEMINI_API_KEY=AIza...) and run this again."
            ))
            return
        masked = f"{key[:4]}…{key[-4:]}" if len(key) > 10 else "(very short – probably incomplete)"
        self.stdout.write(f"Key:     {masked} ({len(key)} characters)")
        models = [model] if model else gemini.candidate_models()
        self.stdout.write(f"Model:   {models[0]}")
        if len(models) > 1:
            self.stdout.write(f"Backups: {', '.join(models[1:])}  (used automatically if the main model is busy)")
        thinking = gemini._thinking_config(models[0])
        thinking_text = "model default" if thinking is None else (
            f"level {thinking.thinking_level.value.lower()}" if thinking.thinking_level else f"budget {thinking.thinking_budget}"
        )
        self.stdout.write(f"Timeout: {settings.GEMINI_TIMEOUT_SECONDS}s   Thinking: {thinking_text}")
        self.stdout.write(f"If busy: retry up to {settings.GEMINI_RETRIES}× (waiting 2 s, 4 s, …), "
                          f"at most {settings.GEMINI_MAX_WAIT_SECONDS}s in total")
        if key != key.strip() or key.startswith(("'", '"')):
            self.stdout.write(self.style.WARNING("The key has spaces or quotes around it – remove them in backend/.env."))

        self.stdout.write("\nSending a test request…")
        problem = None
        try:
            reply, used = gemini.generate_with_model(
                "Reply with exactly the word OK.",
                system_instruction="You are a connectivity test.",
                temperature=0,
                max_output_tokens=256,
                models=models,
            )
            self.stdout.write(self.style.SUCCESS(f"✅ Gemini works! {used} replied: {reply[:60]!r}"))
            if used != models[0]:
                self.stdout.write(self.style.WARNING(
                    f"   The main model {models[0]} was busy or unavailable, so the backup {used} answered. "
                    "The app does this automatically."
                ))
        except Exception as exc:  # noqa: BLE001 – we want to explain every failure
            problem = exc.__cause__ or exc.__context__ or exc
            if not isinstance(problem, (errors.APIError, httpx.HTTPError)):
                problem = exc
            reason, fix = gemini.describe_error(problem)
            self.stdout.write(self.style.ERROR(f"❌ Gemini said: {reason}"))
            self.stdout.write(f"   How to fix: {fix}")

        if list_models or (isinstance(problem, errors.APIError) and problem.code == 404):
            self._list_models()

    def _list_models(self):
        self.stdout.write("\nModels your key can use for text generation:")
        try:
            client = gemini._client(settings.GEMINI_API_KEY, settings.GEMINI_TIMEOUT_SECONDS)
            names = [
                m.name.removeprefix("models/")
                for m in client.models.list()
                if "generateContent" in (m.supported_actions or [])
            ]
        except Exception as exc:  # noqa: BLE001
            self.stdout.write(self.style.ERROR(f"   Could not list models: {gemini.describe_error(exc)[0]}"))
            return
        flash = [n for n in names if "flash" in n]
        for name in (flash or names)[:25]:
            self.stdout.write(f"   - {name}")
        self.stdout.write("Put one of these in backend/.env, e.g.  GEMINI_MODEL=<name>  and restart the server.")
