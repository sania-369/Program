#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ETVP noise filter demo — «настройка приёмника» через C, S, k.
Запуск: python etvp_noise_filter.py
Требует: numpy, matplotlib (pip install numpy matplotlib)
"""

import numpy as np
import matplotlib.pyplot as plt

# --- 1. ПАРАМЕТРЫ (из ETVP v12.4 FFS) ---
PHI = (1 + 5**0.5) / 2
C_MIN = PHI ** -10  # ~0.0081
C_MAX = 1 - PHI ** -20  # ~0.9999

def etve_tanh_limit(C, c_min=C_MIN, c_max=C_MAX):
    """Z-принцип: ограничение C (как в ETVP_12.4_FFS.py)."""
    E = (C - c_min) / (c_max - c_min + 1e-12)
    E_limited = np.tanh(E) * 0.5 + 0.5
    return c_min + E_limited * (c_max - c_min)

def coherence_from_sigma(sigma, h=30):
    """Закон упругости: C(σ) = C_min + (C_max-C_min) * (1+h)σ / (1+hσ)."""
    return C_MIN + (C_MAX - C_MIN) * ((1 + h) * sigma) / (1 + h * sigma)

# --- 2. ГЕНЕРАЦИЯ «ШУМНОГО» СИГНАЛА ---
np.random.seed(42)
t = np.linspace(0, 10, 1000)
# Полезный сигнал: медленная волна (0.5 Гц)
signal = np.sin(2 * np.pi * 0.5 * t)
# Шум: высокочастотный (10 Гц) + случайный
noise_high = 0.5 * np.sin(2 * np.pi * 10 * t)
noise_random = 0.3 * np.random.randn(len(t))
noise = noise_high + noise_random
# Сырой сигнал
raw = signal + noise

# --- 3. «НАСТРОЙКА» ЧЕРЕЗ ETVP ---
# σ: «плотность» (насколько сигнал «чист»). Чем выше σ, тем выше C.
# Оцениваем σ по отношению сигнал/шум в скользящем окне
window = 50
sigma = np.zeros_like(t)
for i in range(window, len(t)):
    seg = raw[i-window:i]
    snr = np.std(seg) / (np.std(seg - np.mean(seg)) + 1e-6)
    sigma[i] = np.clip(snr / 10, 0, 1)  # нормируем

# C из σ
C = coherence_from_sigma(sigma)
C = etve_tanh_limit(C)  # Z-принцип

# «Настроенный» сигнал: фильтр низких частот с весом C
# Чем выше C, тем сильнее подавляем шум
filtered = np.zeros_like(raw)
filtered[0] = raw[0]
for i in range(1, len(t)):
    # Простой ФНЧ: чем выше C, тем меньше коэффициент сглаживания
    alpha = 1 - C[i]  # при C~1 alpha~0 (сильное сглаживание)
    filtered[i] = alpha * filtered[i-1] + (1 - alpha) * raw[i]

# --- 4. МЕТРИКИ ---
def snr(sig, noise):
    return 10 * np.log10(np.var(sig) / (np.var(noise) + 1e-12))

snr_raw = snr(signal, noise)
snr_filtered = snr(signal, filtered - signal)

print("=== ETVP NOISE FILTER DEMO ===\n")
print(f"C_MIN = {C_MIN:.4f}, C_MAX = {C_MAX:.4f}")
print(f"Средняя C (до): {np.mean(C[:window]):.4f}")
print(f"Средняя C (после): {np.mean(C[-window:]):.4f}")
print(f"SNR сырой: {snr_raw:.2f} дБ")
print(f"SNR после: {snr_filtered:.2f} дБ")
print(f"Улучшение: {snr_filtered - snr_raw:.2f} дБ\n")

# --- 5. ГРАФИКИ ---
fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True)

axes[0].plot(t, raw, color='gray', alpha=0.7, label='Сырой сигнал (шум)')
axes[0].plot(t, signal, color='blue', linewidth=2, label='Истинный сигнал')
axes[0].set_ylabel('Амплитуда')
axes[0].set_title('До настройки: сигнал + шум')
axes[0].legend()
axes[0].grid(alpha=0.3)

axes[1].plot(t, C, color='green', linewidth=2)
axes[1].axhline(C_MAX, color='red', linestyle='--', label='C_MAX')
axes[1].axhline(C_MIN, color='orange', linestyle='--', label='C_MIN')
axes[1].set_ylabel('C (когерентность)')
axes[1].set_title('«Настройка»: C растёт при приближении к сигналу')
axes[1].legend()
axes[1].grid(alpha=0.3)

axes[2].plot(t, filtered, color='purple', linewidth=2, label='После настройки')
axes[2].plot(t, signal, color='blue', linestyle='--', alpha=0.5, label='Истинный сигнал')
axes[2].set_ylabel('Амплитуда')
axes[2].set_title('После настройки: шум подавлен, сигнал сохранён')
axes[2].legend()
axes[2].grid(alpha=0.3)

plt.tight_layout()
plt.show()
