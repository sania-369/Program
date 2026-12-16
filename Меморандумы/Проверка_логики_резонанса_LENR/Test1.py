#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ETVP LENR тесты: Ni-H и Pd-D — резонанс (C, S, Ŵ).
Не «доказательство». Проверка логики.
"""

import numpy as np
import matplotlib.pyplot as plt
from collections import deque

# ============================================================
# 1. МОДЕЛЬ РЕЗОНАНСА (Лоренцев пик)
# ============================================================
def resonance_response(f, f0, gamma, A=100.0):
    """Отклик среды: Лоренцев пик на f0."""
    return A / (1 + ((f - f0) / gamma) ** 2)

# ============================================================
# 2. ИИ-КОНТРОЛЛЕР (держит резонанс)
# ============================================================
class LENR_AIController:
    def __init__(self, target_freq, gamma, noise=0.5, step=0.001):
        self.freq = target_freq - 0.5
        self.target = target_freq
        self.gamma = gamma
        self.noise = noise
        self.step = step
        self.history = []
        self.C = 0.8
        self.C_short = deque(maxlen=30)

    def measure(self, f):
        signal = resonance_response(f, self.target, self.gamma)
        measured = signal + np.random.normal(0, self.noise)
        return max(0.0, measured)

    def update(self):
        r_now = self.measure(self.freq)
        r_prev = self.measure(self.freq - self.step)
        grad = (r_now - r_prev) / self.step

        self.freq += self.step * np.sign(grad) * (1.0 + self.C)
        self.freq = np.clip(self.freq, self.target - 1.0, self.target + 1.0)
        self.freq += 0.001 * np.sin(len(self.history) / 10.0)

        self.C_short.append(r_now / 100.0)
        trend = (self.C_short[-1] - self.C_short[0]) / len(self.C_short) if len(self.C_short) > 1 else 0.0
        self.C = 0.8 + 0.2 * (r_now / 100.0) + 0.05 * trend
        self.C = np.clip(self.C, 0.5, 0.99)

        self.history.append({
            "freq": self.freq,
            "signal": r_now,
            "C": self.C
        })
        return self.history[-1]

# ============================================================
# 3. Ni-H (никель-водород)
# ============================================================
print("=== Ni-H (никель-водород) ===")
ai_NiH = LENR_AIController(target_freq=3.5, gamma=0.3, noise=0.5, step=0.001)
for _ in range(1000):
    ai_NiH.update()

freqs_NiH = [h["freq"] for h in ai_NiH.history]
signals_NiH = [h["signal"] for h in ai_NiH.history]
Cs_NiH = [h["C"] for h in ai_NiH.history]

print(f"Средняя частота (последние 100): {np.mean(freqs_NiH[-100:]):.4f} ТГц")
print(f"Средний сигнал (последние 100): {np.mean(signals_NiH[-100:]):.2f}")
print(f"Средняя C (последние 100): {np.mean(Cs_NiH[-100:]):.2f}")
print(f"Отклонение от 3.5: {abs(np.mean(freqs_NiH[-100:]) - 3.5):.4f} ТГц\n")

# ============================================================
# 4. Pd-D (палладий-дейтерий)
# ============================================================
print("=== Pd-D (палладий-дейтерий) ===")
ai_PdD = LENR_AIController(target_freq=8.4, gamma=0.3, noise=0.5, step=0.001)
for _ in range(1000):
    ai_PdD.update()

freqs_PdD = [h["freq"] for h in ai_PdD.history]
signals_PdD = [h["signal"] for h in ai_PdD.history]
Cs_PdD = [h["C"] for h in ai_PdD.history]

print(f"Средняя частота (последние 100): {np.mean(freqs_PdD[-100:]):.4f} ТГц")
print(f"Средний сигнал (последние 100): {np.mean(signals_PdD[-100:]):.2f}")
print(f"Средняя C (последние 100): {np.mean(Cs_PdD[-100:]):.2f}")
print(f"Отклонение от 8.4: {abs(np.mean(freqs_PdD[-100:]) - 8.4):.4f} ТГц\n")

# ============================================================
# 5. СРАВНЕНИЕ
# ============================================================
print("=== СРАВНЕНИЕ ===")
print(f"Ni-H: C={np.mean(Cs_NiH[-100:]):.2f}, сигнал={np.mean(signals_NiH[-100:]):.2f}")
print(f"Pd-D: C={np.mean(Cs_PdD[-100:]):.2f}, сигнал={np.mean(signals_PdD[-100:]):.2f}")

# ============================================================
# 6. ГРАФИКИ
# ============================================================
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

axes[0, 0].plot(freqs_NiH, color='blue', linewidth=1)
axes[0, 0].axhline(3.5, color='red', linestyle='--', label='Цель 3.5 ТГц')
axes[0, 0].set_ylabel('Частота (ТГц)')
axes[0, 0].set_title('Ni-H: ИИ держит резонанс')
axes[0, 0].legend()
axes[0, 0].grid(alpha=0.3)

axes[0, 1].plot(freqs_PdD, color='green', linewidth=1)
axes[0, 1].axhline(8.4, color='red', linestyle='--', label='Цель 8.4 ТГц')
axes[0, 1].set_ylabel('Частота (ТГц)')
axes[0, 1].set_title('Pd-D: ИИ держит резонанс')
axes[0, 1].legend()
axes[0, 1].grid(alpha=0.3)

axes[1, 0].plot(signals_NiH, color='cyan', linewidth=1, label='Ni-H')
axes[1, 0].plot(signals_PdD, color='magenta', linewidth=1, label='Pd-D')
axes[1, 0].set_ylabel('Сигнал (отклик)')
axes[1, 0].set_xlabel('Шаг')
axes[1, 0].set_title('Сигнал: Ni-H vs Pd-D')
axes[1, 0].legend()
axes[1, 0].grid(alpha=0.3)

axes[1, 1].plot(Cs_NiH, color='blue', linewidth=1, label='Ni-H')
axes[1, 1].plot(Cs_PdD, color='green', linewidth=1, label='Pd-D')
axes[1, 1].axhline(0.99, color='orange', linestyle='--', label='C_max')
axes[1, 1].set_ylabel('C')
axes[1, 1].set_xlabel('Шаг')
axes[1, 1].set_title('C: Ni-H vs Pd-D')
axes[1, 1].legend()
axes[1, 1].grid(alpha=0.3)

plt.tight_layout()
plt.show()
