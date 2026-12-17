"""
C-контур: система вокруг LLM для удержания когерентности.
Не «умнее», но надёжнее. Не «быстрее», но стабильнее.
Статус: A (работает) для ансамбля/критика/валидации.
"""

import json
import hashlib
from typing import Any, Callable, Optional
from dataclasses import dataclass, field


@dataclass
class CoherenceResult:
    """Результат C-контура."""
    answer: str
    coherence: float          # 0..1 — насколько ответы согласованы
    critique: str             # что сказал критик
    validated: bool           # прошёл ли схему
    fallback_used: bool       # ушли ли в безопасный режим
    attempts: int             # сколько попыток


class CoherentLoop:
    """
    C-контур: генерация → ансамбль → критика → валидация → fallback.
    """

    def __init__(
        self,
        generate_fn: Callable[[str, float], str],
        critique_fn: Callable[[str, str], str],
        schema: Optional[dict] = None,
        fallback_fn: Optional[Callable[[str], str]] = None,
        n_samples: int = 3,
        temperatures: tuple = (0.2, 0.7, 1.0),
        coherence_threshold: float = 0.6,
    ):
        self.generate = generate_fn
        self.critique = critique_fn
        self.schema = schema
        self.fallback = fallback_fn
        self.n_samples = n_samples
        self.temperatures = temperatures
        self.coherence_threshold = coherence_threshold

    # ---------- 1. Ансамбль (self-consistency) ----------
    def _ensemble(self, prompt: str) -> tuple[list[str], float]:
        """Генерирует несколько ответов и считает когерентность."""
        answers = []
        for t in self.temperatures[:self.n_samples]:
            try:
                answers.append(self.generate(prompt, t))
            except Exception:
                continue

        if not answers:
            return [], 0.0

        # Когерентность: доля ответов, совпадающих с медианным (по хэшу)
        hashes = [hashlib.md5(a.strip().encode()).hexdigest() for a in answers]
        most_common = max(set(hashes), key=hashes.count)
        coherence = hashes.count(most_common) / len(hashes)

        # Возвращаем самый частый ответ (или первый, если все разные)
        idx = hashes.index(most_common)
        return answers, coherence, answers[idx]

    # ---------- 2. Критик (reflection) ----------
    def _reflect(self, prompt: str, answer: str) -> tuple[str, bool]:
        """Критик проверяет ответ. Возвращает (критика, ok?)."""
        critique_prompt = (
            f"Проверь этот ответ на фактические ошибки и логические противоречия.\n"
            f"Вопрос: {prompt}\n"
            f"Ответ: {answer}\n"
            f"Если есть ошибки — перечисли их. Если нет — скажи 'OK'."
        )
        try:
            critique = self.critique(critique_prompt, answer)
        except Exception:
            return "critique failed", False

        ok = "OK" in critique.upper() or "НЕТ ОШИБОК" in critique.upper()
        return critique, ok

    # ---------- 3. Валидация схемы ----------
    def _validate(self, answer: str) -> bool:
        """Проверяет, соответствует ли ответ схеме (если схема задана)."""
        if self.schema is None:
            return True
        try:
            data = json.loads(answer)
            return self._matches_schema(data, self.schema)
        except Exception:
            return False

    def _matches_schema(self, data: Any, schema: dict) -> bool:
        """Простая проверка схемы (типы и обязательные поля)."""
        if schema.get("type") == "object":
            if not isinstance(data, dict):
                return False
            for key, sub in schema.get("properties", {}).items():
                if key in schema.get("required", []) and key not in data:
                    return False
                if key in data and not self._matches_schema(data[key], sub):
                    return False
        elif schema.get("type") == "array":
            if not isinstance(data, list):
                return False
            if "items" in schema:
                return all(self._matches_schema(x, schema["items"]) for x in data)
        elif schema.get("type") == "number":
            if not isinstance(data, (int, float)):
                return False
        elif schema.get("type") == "string":
            if not isinstance(data, str):
                return False
        return True

    # ---------- 4. Основной цикл ----------
    def run(self, prompt: str, max_retries: int = 2) -> CoherenceResult:
        """Полный C-контур: ансамбль → критика → валидация → fallback."""
        attempts = 0
        last_answer = ""
        last_critique = ""
        last_coherence = 0.0

        for attempt in range(max_retries + 1):
            attempts = attempt + 1

            # 1. Ансамбль
            answers, coherence, best = self._ensemble(prompt)
            last_coherence = coherence
            last_answer = best

            if not answers:
                continue

            # 2. Критик
            critique, ok = self._reflect(prompt, best)
            last_critique = critique

            # 3. Валидация
            validated = self._validate(best)

            # 4. Решение
            if coherence >= self.coherence_threshold and ok and validated:
                return CoherenceResult(
                    answer=best,
                    coherence=coherence,
                    critique=critique,
                    validated=True,
                    fallback_used=False,
                    attempts=attempts,
                )

            # Если не прошло — пробуем ещё раз (с тем же промптом, но новой генерацией)

        # 5. Fallback: если не прошло — безопасный режим
        if self.fallback:
            safe = self.fallback(prompt)
            return CoherenceResult(
                answer=safe,
                coherence=last_coherence,
                critique=last_critique,
                validated=False,
                fallback_used=True,
                attempts=attempts,
            )

        # Если fallback нет — возвращаем последний ответ с пометкой
        return CoherenceResult(
            answer=last_answer,
            coherence=last_coherence,
            critique=last_critique,
            validated=False,
            fallback_used=True,
            attempts=attempts,
        )


# ---------- Пример использования ----------
if __name__ == "__main__":
    # Заглушки (в реальности — вызовы LLM)
    def fake_generate(prompt: str, temperature: float) -> str:
        # Здесь был бы вызов LLM
        return f"Ответ на: {prompt[:30]}..."

    def fake_critique(prompt: str, answer: str) -> str:
        return "OK"

    def fake_fallback(prompt: str) -> str:
        return "Извините, не могу дать надёжный ответ. Уточните вопрос."

    schema = {
        "type": "object",
        "properties": {
            "answer": {"type": "string"},
            "confidence": {"type": "number"},
        },
        "required": ["answer"],
    }

    loop = CoherentLoop(
        generate_fn=fake_generate,
        critique_fn=fake_critique,
        schema=None,  # для текста — None; для JSON — схема
        fallback_fn=fake_fallback,
    )

    result = loop.run("Что такое когерентность?")
    print(f"Ответ: {result.answer}")
    print(f"Когерентность: {result.coherence:.2f}")
    print(f"Критика: {result.critique}")
    print(f"Валидация: {result.validated}")
    print(f"Fallback: {result.fallback_used}")
    print(f"Попыток: {result.attempts}")
