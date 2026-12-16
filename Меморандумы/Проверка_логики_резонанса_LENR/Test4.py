#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ETVP LENR Full Test — тепло и срок службы.
Ni-H и Pd-D. Резонанс (C, S, Ŵ). Не «доказательство». Проверка логики.
"""

import numpy as np
import matplotlib.pyplot as plt
from collections import deque

# ============================================================
# 1. МОДЕЛЬ РЕЗОНАНСА
# ============================================================
def resonance_response(f, f0, gamma, A=100.0):
    return A / (1 + ((f - f0) / gamma) ** 2)

# ============================================================
# 2. ИИ-КОНТРОЛЛЕР
# ============================================================
class LENR_AIController:
    def __init__(self, target_freq, gamma, noise=0.1, step=0.001):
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

        self.history.append({"freq": self.freq, "signal": r_now, "C": self.C})
        return self.history[-1]

# ============================================================
# 3. ПАРАМЕТРЫ Ni-H и Pd-D
# ============================================================
params = {
    "Ni-H": {
        "f0": 3.5, "gamma": 0.3,
        "T_init": 300, "T_work": 1100,
        "H_Ni": 0.88,
        "material": "Ni 10-50 нм",
        "dopant": "5-8% Li",
        "pressure": "2-5 атм H2",
        "COP": 2.5,
        "P_in": 500.0,       # Вт (из меморандума: 100–500 Вт)
        "loading": 0.88,     # начальная загрузка
        "loading_threshold": 0.88,
        "consumption": 0.0001, # расход загрузки за шаг (условно)
    },
    "Pd-D": {
        "f0": 8.4, "gamma": 0.3,
        "T_init": 250, "T_work": 1100,
        "D_Pd": 0.9,
        "material": "Pd 20-100 нм",
        "dopant": "8-12% Rh",
        "pressure": "3-7 атм D2",
        "COP": 2.5,
        "P_in": 500.0,
        "loading": 0.90,
        "loading_threshold": 0.88,
        "consumption": 0.0001,
    },
}

# ============================================================
# 4. ЗАПУСК (шум 0.1, защитная коробка)
# ============================================================
results = {}

for name, p in params.items():
    print(f"=== {name} (шум 0.1, защитная коробка) ===")
    ai = LENR_AIController(target_freq=p["f0"], gamma=p["gamma"], noise=0.1, step=0.001)
    loading = p["loading"]
    steps = 1000
    for _ in range(steps):
        ai.update()
        loading -= p["consumption"]  # расход загрузки

    freqs = [h["freq"] for h in ai.history]
    signals = [h["signal"] for h in ai.history]
    Cs = [h["C"] for h in ai.history]

    mean_freq = np.mean(freqs[-100:])
    mean_signal = np.mean(signals[-100:])
    mean_C = np.mean(Cs[-100:])

    # Тепло
    P_out = p["P_in"] * p["COP"]  # Вт
    P_heat = P_out  # тепловая мощность (Вт)

    # Срок службы (условно)
    steps_to_threshold = (loading - p["loading_threshold"]) / p["consumption"]
    lifetime_hours = steps_to_threshold * 0.001  # условно, 1 шаг = 0.001 часа

    results[name] = {
        "freq": mean_freq,
        "signal": mean_signal,
        "C": mean_C,
        "P_out": P_out,
        "P_heat": P_heat,
        "lifetime_hours": lifetime_hours,
        "loading_end": loading,
        "params": p,
    }

    print(f"  Частота: {mean_freq:.4f} ТГц (цель: {p['f0']})")
    print(f"  Сигнал: {mean_signal:.2f}")
    print(f"  C: {mean_C:.2f}")
    print(f"  Тепловая мощность: {P_heat:.1f} Вт (COP={p['COP']}, P_in={p['P_in']} Вт)")
    print(f"  Загрузка в конце: {loading:.4f}")
    print(f"  Срок службы (условно): {lifetime_hours:.1f} часов")
    print(f"  Температура: {p['T_init']}–{p['T_work']} °C")
    print(f"  Материал: {p['material']}")
    print(f"  Добавки: {p['dopant']}")
    print(f"  Давление: {p['pressure']}")
    print()

# ============================================================
# 5. СРАВНЕНИЕ
# ============================================================
print("=== СРАВНЕНИЕ ===")
for name in results:
    r = results[name]
    print(f"{name}: C={r['C']:.2f}, сигнал={r['signal']:.2f}, тепло={r['P_heat']:.1f} Вт, срок={r['lifetime_hours']:.1f} ч")

# ============================================================
# 6. ГРАФИКИ
# ============================================================
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

for name in results:
    ai = LENR_AIController(target_freq=params[name]["f0"], gamma=params[name]["gamma"], noise=0.1, step=0.001)
    for _ in range(1000):
        ai.update()
    axes[0, 0].plot([h["freq"] for h in ai.history], label=name)
axes[0, 0].set_title("Частота (ТГц)")
axes[0, 0].set_ylabel("ТГц")
axes[0, 0].legend()
axes[0, 0].grid(alpha=0.3)

for name in results:
    ai = LENR_AIController(target_freq=params[name]["f0"], gamma=params[name]["gamma"], noise=0.1, step=0.001)
    for _ in range(1000):
        ai.update()
    axes[0, 1].plot([h["signal"] for h in ai.history], label=name)
axes[0, 1].set_title("Сигнал (отклик)")
axes[0, 1].legend()
axes[0, 1].grid(alpha=0.3)

for name in results:
    ai = LENR_AIController(target_freq=params[name]["f0"], gamma=params[name]["gamma"], noise=0.1, step=0.001)
    for _ in range(1000):
        ai.update()
    axes[1, 0].plot([h["C"] for h in ai.history], label=name)
axes[1, 0].set_title("Когерентность C")
axes[1, 0].set_ylabel("C")
axes[1, 0].legend()
axes[1, 0].grid(alpha=0.3)

axes[1, 1].axis("off")
table_data = []
for name in results:
    r = results[name]
    table_data.append([
        name,
        f"{r['P_heat']:.0f} Вт",
        f"{r['lifetime_hours']:.1f} ч",
        f"{r['loading_end']:.3f}",
        f"{r['params']['COP']}",
    ])
table = axes[1, 1].table(
    cellText=table_data,
    colLabels=["Система", "Тепло (Вт)", "Срок (ч)", "Загрузка (конец)", "COP"],
    loc="center",
    cellLoc="center",
)
table.auto_set_font_size(False)
table.set_fontsize(8)
table.scale(1, 1.5)
axes[1, 1].set_title("Тепло и срок службы")

plt.tight_layout()
plt.show()

# ============================================================
# 7. ВЫВОД
# ============================================================
print("\n=== ВЫВОД ===")
print("Ni-H и Pd-D — резонанс (C) держится.")
print("Тепло: P_out = P_in * COP.")
print("Срок: условно, по расходу загрузки.")
print("Не «доказательство». Проверка логики.")
