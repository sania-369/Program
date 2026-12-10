import numpy as np
import matplotlib.pyplot as plt
from collections import deque

# ============================================================
# 1. МОДЕЛЬ ПЛАЗМЫ (резонансный синтез, не «нагрев»)
# ============================================================
def plasma_response(f, P_ext, C, f0=50.0, gamma=2.0, A=100.0, P_threshold=43.0):
    """Отклик плазмы (частота + мощность). C — когерентность."""
    freq_part = A / (1 + ((f - f0) / gamma) ** 2)
    power_factor = min(1.0, P_ext / P_threshold)
    # C усиливает отклик (резонанс)
    c_factor = 1.0 + 0.5 * (C - 0.8)  # при C=0.965 → 1.08
    return freq_part * power_factor * c_factor

def fusion_power_resonant(T, n, V, C, sigma_v=1e-22):
    """
    Мощность синтеза с учётом резонанса (C).
    C > C_резонанс → барьер прозрачен → синтез идёт.
    """
    E_fusion = 17.6e6 * 1.6e-19  # Дж
    sigma_v_eff = sigma_v * (T / 10.0) ** 2 if T > 10.0 else 0.0
    # Резонансный множитель: при C→1 синтез усиливается
    resonance_factor = np.exp(5 * (C - 0.8))  # при C=0.965 → ~2.3
    return n**2 * sigma_v_eff * E_fusion * V * resonance_factor

def alpha_heating(P_fusion, C, efficiency=0.2):
    """Альфа-нагрев: при высоком C альфа-частицы остаются в плазме."""
    # При C→1 альфа-частицы удерживаются (греют)
    retention = 1.0 - np.exp(-10 * C)  # при C=0.965 → ~0.999
    return P_fusion * efficiency * retention

# ============================================================
# 2. ИИ-КОНТРОЛЛЕР (с резонансом)
# ============================================================
class TokamakAIController:
    def __init__(self, target_freq=50.0, step=0.1, sensor_noise=2.0, avg_window=10):
        self.freq = target_freq - 10.0
        self.target = target_freq
        self.step = step
        self.sensor_noise = sensor_noise
        self.avg_window = avg_window
        self.history = []
        self.C = 0.8
        self.C_short = deque(maxlen=30)
        self.measure_buffer = deque(maxlen=avg_window)
        
        self.P_ext = 20.0
        self.P_threshold = 43.0
        self.P_max = 73.0
        
        self.T = 10.0
        self.n = 1.0
        self.V = 1.0
        self.P_fusion = 0.0
        self.P_alpha = 0.0
        self.Q = 0.0
        self.T_max = 150.0

    def measure_avg(self, f, P, C):
        self.measure_buffer.clear()
        for _ in range(self.avg_window):
            raw = plasma_response(f, P, C, f0=self.target)
            noisy = raw + np.random.normal(0, self.sensor_noise)
            self.measure_buffer.append(noisy)
        return np.mean(self.measure_buffer)

    def update(self):
        # 1. Ищем частоту (градиент)
        r_now = self.measure_avg(self.freq, self.P_ext, self.C)
        r_prev = self.measure_avg(self.freq - self.step, self.P_ext, self.C)
        grad = (r_now - r_prev) / self.step
        self.freq += self.step * np.sign(grad) * (1.0 + self.C)
        self.freq = np.clip(self.freq, 40.0, 60.0)
        self.freq += 0.03 * np.sin(len(self.history) / 10.0)

        # 2. Управляем мощностью: держим выше порога
        if r_now < 95.0:
            self.P_ext += 0.5
        else:
            self.P_ext -= 0.1
        self.P_ext = np.clip(self.P_ext, 0.0, self.P_max)

        # 3. Считаем синтез (с учётом C)
        self.P_fusion = fusion_power_resonant(self.T, self.n, self.V, self.C)
        self.P_alpha = alpha_heating(self.P_fusion, self.C)

        # 4. Баланс мощности
        P_loss = 10.0 * (1.0 - self.C)
        P_net = self.P_ext + self.P_alpha - P_loss

        # 5. Температура
        if P_net > 0:
            self.T += 0.1 * (P_net / 10.0)
        else:
            self.T -= 0.1 * abs(P_net) / 10.0
        self.T = np.clip(self.T, 1.0, self.T_max)

        # 6. Q
        if self.P_ext > 0:
            self.Q = self.P_fusion / self.P_ext
        else:
            self.Q = 0.0

        # 7. C растёт при высоком сигнале и Q
        self.C_short.append(r_now / 100.0)
        trend = (self.C_short[-1] - self.C_short[0]) / len(self.C_short) if len(self.C_short) > 1 else 0.0
        self.C = 0.8 + 0.2 * (r_now / 100.0) + 0.05 * trend
        self.C = np.clip(self.C, 0.5, 0.99)

        self.history.append({
            "freq": self.freq,
            "P_ext": self.P_ext,
            "P_fusion": self.P_fusion,
            "P_alpha": self.P_alpha,
            "T": self.T,
            "Q": self.Q,
            "signal": r_now,
            "C": self.C
        })
        return self.history[-1]

# ============================================================
# 3. ЗАПУСК
# ============================================================
print("=== ТЕСТ: РЕЗОНАНСНЫЙ СИНТЕЗ (C, не «нагрев») ===")
ai = TokamakAIController(target_freq=50.0, step=0.05, sensor_noise=2.0, avg_window=10)

for i in range(2000):
    ai.update()

freqs = [h["freq"] for h in ai.history]
P_exts = [h["P_ext"] for h in ai.history]
P_fusions = [h["P_fusion"] for h in ai.history]
P_alphas = [h["P_alpha"] for h in ai.history]
Ts = [h["T"] for h in ai.history]
Qs = [h["Q"] for h in ai.history]
Cs = [h["C"] for h in ai.history]

print(f"Средняя частота (последние 100): {np.mean(freqs[-100:]):.2f} кГц")
print(f"Средняя внешняя мощность: {np.mean(P_exts[-100:]):.2f} МВт")
print(f"Средняя P_fusion: {np.mean(P_fusions[-100:]):.2f} МВт")
print(f"Средняя P_alpha: {np.mean(P_alphas[-100:]):.2f} МВт")
print(f"Средняя T: {np.mean(Ts[-100:]):.2f} keV")
print(f"Средний Q: {np.mean(Qs[-100:]):.2f}")
print(f"Средняя C: {np.mean(Cs[-100:]):.2f}")

# ============================================================
# 4. ГРАФИКИ
# ============================================================
fig, axes = plt.subplots(5, 1, figsize=(12, 14), sharex=True)

axes[0].plot(freqs, color='blue', linewidth=1)
axes[0].axhline(50.0, color='red', linestyle='--', label='Цель 50 кГц')
axes[0].set_ylabel('Частота (кГц)')
axes[0].set_title('Частота (ИИ ищет резонанс)')
axes[0].legend()
axes[0].grid(alpha=0.3)

axes[1].plot(P_exts, color='orange', linewidth=1, label='P_ext')
axes[1].plot(P_alphas, color='red', linewidth=1, label='P_alpha')
axes[1].axhline(43.0, color='red', linestyle='--', label='Порог 43 МВт')
axes[1].set_ylabel('Мощность (МВт)')
axes[1].set_title('Мощность: внешняя + альфа-нагрев (резонанс)')
axes[1].legend()
axes[1].grid(alpha=0.3)

axes[2].plot(Ts, color='purple', linewidth=1)
axes[2].axhline(100.0, color='red', linestyle='--', label='Порог 100 млн °C')
axes[2].set_ylabel('T (keV)')
axes[2].set_title('Температура (растёт при P_net > 0)')
axes[2].legend()
axes[2].grid(alpha=0.3)

axes[3].plot(Qs, color='green', linewidth=1)
axes[3].axhline(1.0, color='red', linestyle='--', label='Q = 1 (самоподдержание)')
axes[3].set_ylabel('Q')
axes[3].set_title('Q (коэффициент усиления)')
axes[3].legend()
axes[3].grid(alpha=0.3)

axes[4].plot(Cs, color='magenta', linewidth=1)
axes[4].axhline(0.99, color='orange', linestyle='--', label='C_max')
axes[4].set_ylabel('C')
axes[4].set_xlabel('Шаг')
axes[4].set_title('Когерентность C (резонанс)')
axes[4].legend()
axes[4].grid(alpha=0.3)

plt.tight_layout()
plt.show()
