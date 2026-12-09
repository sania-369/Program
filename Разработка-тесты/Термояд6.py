import numpy as np
import matplotlib.pyplot as plt
from collections import deque

# ============================================================
# 1. МОДЕЛЬ ПЛАЗМЫ (частота + порог мощности)
# ============================================================
def plasma_response(f, P, f0=50.0, gamma=2.0, A=100.0, P_threshold=43.0):
    """
    f — частота (кГц)
    P — мощность (МВт)
    P_threshold — порог мощности (EPFL: 43 МВт для ITER)
    """
    freq_part = A / (1 + ((f - f0) / gamma) ** 2)
    power_factor = min(1.0, P / P_threshold)  # 0..1
    return freq_part * power_factor

# ============================================================
# 2. ИИ-КОНТРОЛЛЕР (максимизирует сигнал, не «экономит»)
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
        
        # Мощность
        self.P = 20.0  # начальная мощность (МВт)
        self.P_threshold = 43.0  # порог (ITER, EPFL)
        self.P_max = 73.0  # ITER: макс 73 МВт

    def measure_avg(self, f, P):
        self.measure_buffer.clear()
        for _ in range(self.avg_window):
            raw = plasma_response(f, P, f0=self.target)
            noisy = raw + np.random.normal(0, self.sensor_noise)
            self.measure_buffer.append(noisy)
        return np.mean(self.measure_buffer)

    def update(self):
        # 1. Ищем частоту (градиент)
        r_now = self.measure_avg(self.freq, self.P)
        r_prev = self.measure_avg(self.freq - self.step, self.P)
        grad = (r_now - r_prev) / self.step
        self.freq += self.step * np.sign(grad) * (1.0 + self.C)
        self.freq = np.clip(self.freq, 40.0, 60.0)
        self.freq += 0.03 * np.sin(len(self.history) / 10.0)

        # 2. Управляем мощностью: держим выше порога, стремимся к максимуму сигнала
        if r_now < 95.0:  # если сигнал ещё не максимален
            self.P += 0.5  # добавляем мощность
        else:
            self.P -= 0.1  # если сигнал максимален, чуть снижаем (чтобы не перегреть)
        self.P = np.clip(self.P, 0.0, self.P_max)

        # 3. C растёт при высоком сигнале
        self.C_short.append(r_now / 100.0)
        trend = (self.C_short[-1] - self.C_short[0]) / len(self.C_short) if len(self.C_short) > 1 else 0.0
        self.C = 0.8 + 0.2 * (r_now / 100.0) + 0.05 * trend
        self.C = np.clip(self.C, 0.5, 0.99)

        self.history.append({
            "freq": self.freq,
            "P": self.P,
            "signal": r_now,
            "C": self.C
        })
        return self.history[-1]

# ============================================================
# 3. ЗАПУСК
# ============================================================
print("=== ТЕСТ: МАКСИМИЗАЦИЯ СИГНАЛА (мощность выше порога) ===")
ai = TokamakAIController(target_freq=50.0, step=0.05, sensor_noise=2.0, avg_window=10)

for i in range(1500):
    ai.update()

freqs = [h["freq"] for h in ai.history]
powers = [h["P"] for h in ai.history]
signals = [h["signal"] for h in ai.history]
Cs = [h["C"] for h in ai.history]

print(f"Средняя частота (последние 100): {np.mean(freqs[-100:]):.2f} кГц")
print(f"Средняя мощность (последние 100): {np.mean(powers[-100:]):.2f} МВт")
print(f"Средний сигнал (последние 100): {np.mean(signals[-100:]):.2f}")
print(f"Средняя C (последние 100): {np.mean(Cs[-100:]):.2f}")
print(f"Отклонение от 50: {abs(np.mean(freqs[-100:]) - 50.0):.2f} кГц")

# ============================================================
# 4. ГРАФИКИ
# ============================================================
fig, axes = plt.subplots(4, 1, figsize=(12, 12), sharex=True)

axes[0].plot(freqs, color='blue', linewidth=1)
axes[0].axhline(50.0, color='red', linestyle='--', label='Цель 50 кГц')
axes[0].set_ylabel('Частота (кГц)')
axes[0].set_title('ИИ ищет и держит резонанс (40–60 кГц)')
axes[0].legend()
axes[0].grid(alpha=0.3)

axes[1].plot(powers, color='orange', linewidth=1)
axes[1].axhline(43.0, color='red', linestyle='--', label='Порог 43 МВт (EPFL, ITER)')
axes[1].axhline(73.0, color='green', linestyle=':', label='Макс 73 МВт (ITER)')
axes[1].set_ylabel('Мощность (МВт)')
axes[1].set_title('ИИ держит мощность выше порога')
axes[1].legend()
axes[1].grid(alpha=0.3)

axes[2].plot(signals, color='green', linewidth=1)
axes[2].set_ylabel('Сигнал (отклик)')
axes[2].set_title('Отклик плазмы (максимизируется)')
axes[2].grid(alpha=0.3)

axes[3].plot(Cs, color='purple', linewidth=1)
axes[3].axhline(0.99, color='orange', linestyle='--', label='C_max')
axes[3].set_ylabel('C')
axes[3].set_xlabel('Шаг')
axes[3].set_title('Когерентность C')
axes[3].legend()
axes[3].grid(alpha=0.3)

plt.tight_layout()
plt.show()
