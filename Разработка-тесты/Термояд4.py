import numpy as np
import matplotlib.pyplot as plt
from collections import deque

# ============================================================
# 1. МОДЕЛЬ ПЛАЗМЫ
# ============================================================
def plasma_response(f, f0=50.0, gamma=2.0, A=100.0):
    return A / (1 + ((f - f0) / gamma) ** 2)

# ============================================================
# 2. ШУМНЫЙ ДАТЧИК (как в Тесте 3)
# ============================================================
class NoisySensor:
    def __init__(self, noise_level=2.0):
        self.noise = noise_level
    def read(self, signal):
        return signal + np.random.normal(0, self.noise)

# ============================================================
# 3. ИИ С НАКОПЛЕНИЕМ (усреднение по времени)
# ============================================================
class TokamakAIController:
    def __init__(self, target_freq=50.0, step=0.1, sensor_noise=2.0, avg_window=10):
        self.freq = target_freq - 10.0
        self.target = target_freq
        self.step = step
        self.sensor = NoisySensor(noise_level=sensor_noise)
        self.avg_window = avg_window  # окно усреднения (накопление)
        self.history = []
        self.C = 0.8
        self.C_short = deque(maxlen=30)
        self.freq_history = deque(maxlen=30)
        self.measure_buffer = deque(maxlen=avg_window) # буфер для усреднения

    def measure_avg(self, f, extra_noise=0.0):
        """Измерение с накоплением (усреднение по времени)."""
        self.measure_buffer.clear()
        for _ in range(self.avg_window):
            raw = plasma_response(f, f0=self.target)
            noisy = self.sensor.read(raw) + extra_noise
            self.measure_buffer.append(noisy)
        return np.mean(self.measure_buffer)

    def update(self):
        # Ищем градиент с усреднением
        r_now = self.measure_avg(self.freq)
        r_prev = self.measure_avg(self.freq - self.step)
        grad = (r_now - r_prev) / self.step

        self.freq += self.step * np.sign(grad) * (1.0 + self.C)
        self.freq = np.clip(self.freq, 40.0, 60.0)
        self.freq += 0.03 * np.sin(len(self.history) / 10.0)

        self.C_short.append(r_now / 100.0)
        self.freq_history.append(self.freq)
        trend = (self.C_short[-1] - self.C_short[0]) / len(self.C_short) if len(self.C_short) > 1 else 0.0
        self.C = 0.8 + 0.2 * (r_now / 100.0) + 0.05 * trend
        self.C = np.clip(self.C, 0.5, 0.99)

        self.history.append({"freq": self.freq, "signal": r_now, "C": self.C})
        return self.history[-1]

# ============================================================
# 4. ЗАПУСК (Тест 3 с накоплением)
# ============================================================
print("=== ТЕСТ 3: ЧЕРЕЗ ШУМНЫЙ ДАТЧИК + НАКОПЛЕНИЕ ===")
ai = TokamakAIController(target_freq=50.0, step=0.05, sensor_noise=2.0, avg_window=10)

for _ in range(800):
    ai.update()

freqs = [h["freq"] for h in ai.history]
signals = [h["signal"] for h in ai.history]
print(f"Средняя частота (последние 100): {np.mean(freqs[-100:]):.2f} кГц")
print(f"Средний сигнал (последние 100): {np.mean(signals[-100:]):.2f}")
print(f"Отклонение от 50: {abs(np.mean(freqs[-100:]) - 50.0):.2f} кГц")

# ============================================================
# 5. ГРАФИК
# ============================================================
fig, ax = plt.subplots(figsize=(12, 6))
ax.plot(freqs, color='purple', linewidth=1, label='Тест 3: с накоплением')
ax.axhline(50.0, color='red', linestyle='--', label='Цель 50 кГц')
ax.set_ylabel('Частота (кГц)')
ax.set_xlabel('Шаг')
ax.set_title('Тест 3: Удержание через шумный датчик (с накоплением)')
ax.legend()
ax.grid(alpha=0.3)
plt.tight_layout()
plt.show()
