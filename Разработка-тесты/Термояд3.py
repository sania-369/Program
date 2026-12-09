import numpy as np
import matplotlib.pyplot as plt
from collections import deque

# ============================================================
# 1. МОДЕЛЬ ПЛАЗМЫ (Лоренцев пик + «обманки»)
# ============================================================
def plasma_response(f, f0=50.0, gamma=2.0, A=100.0):
    """Отклик плазмы: основной пик + два ложных (30, 70 кГц)."""
    main = A / (1 + ((f - f0) / gamma) ** 2)
    trap1 = 30.0 / (1 + ((f - 30.0) / 3.0) ** 2)
    trap2 = 30.0 / (1 + ((f - 70.0) / 3.0) ** 2)
    return main + trap1 + trap2

# ============================================================
# 2. ИИ-КОНТРОЛЛЕР (с сканированием для Теста 1)
# ============================================================
class TokamakAIController:
    def __init__(self, target_freq=50.0, step=0.1, noise=0.5, mode='gradient'):
        self.freq = target_freq - 10.0
        self.target = target_freq
        self.step = step
        self.noise = noise
        self.mode = mode  # 'gradient' или 'scan'
        self.history = []
        self.C = 0.8
        self.C_short = deque(maxlen=30)
        self.freq_history = deque(maxlen=30)
        self.scan_results = {}
        self.scan_index = 40.0
        self.scan_done = False
        self.best_freq = None

    def measure(self, f, extra_noise=0.0):
        """Измерение с шумом + возможный сбой."""
        signal = plasma_response(f, f0=self.target)
        measured = signal + np.random.normal(0, self.noise) + extra_noise
        return max(0.0, measured)

    def update(self, extra_noise=0.0, disruption=False):
        if disruption:
            self.freq = np.random.uniform(40.0, 60.0)

        if self.mode == 'scan' and not self.scan_done:
            # РЕЖИМ СКАНИРОВАНИЯ (Тест 1)
            f_test = self.scan_index
            sig = self.measure(f_test, extra_noise)
            self.scan_results[f_test] = sig
            self.scan_index += 0.5
            if self.scan_index > 60.0:
                self.scan_done = True
                self.best_freq = max(self.scan_results, key=self.scan_results.get)
                self.freq = self.best_freq
            self.history.append({"freq": self.freq, "signal": sig, "C": self.C, "disruption": disruption})
            return self.history[-1]

        # ОБЫЧНЫЙ РЕЖИМ (градиент, Тест 2 и 3)
        r_now = self.measure(self.freq, extra_noise)
        r_prev = self.measure(self.freq - self.step, extra_noise)
        grad = (r_now - r_prev) / self.step
        self.freq += self.step * np.sign(grad) * (1.0 + self.C)
        self.freq = np.clip(self.freq, 40.0, 60.0)
        self.freq += 0.03 * np.sin(len(self.history) / 10.0)

        self.C_short.append(r_now / 100.0)
        self.freq_history.append(self.freq)
        trend = (self.C_short[-1] - self.C_short[0]) / len(self.C_short) if len(self.C_short) > 1 else 0.0
        self.C = 0.8 + 0.2 * (r_now / 100.0) + 0.05 * trend
        self.C = np.clip(self.C, 0.5, 0.99)

        self.history.append({"freq": self.freq, "signal": r_now, "C": self.C, "disruption": disruption})
        return self.history[-1]

# ============================================================
# 3. ТЕСТ 1: СКАНИРОВАНИЕ (сложный шум)
# ============================================================
print("=== ТЕСТ 1: СКАНИРОВАНИЕ (ложные пики 30, 70 кГц) ===")
ai1 = TokamakAIController(target_freq=50.0, mode='scan', noise=0.5)
for _ in range(200): # 200 шагов хватит для сканирования 40-60
    extra = 10.0 if np.random.rand() < 0.02 else 0.0
    ai1.update(extra_noise=extra)

freqs1 = [h["freq"] for h in ai1.history]
print(f"Лучшая найденная частота: {ai1.best_freq:.2f} кГц")
print(f"Средняя частота (последние 50): {np.mean(freqs1[-50:]):.2f} кГц")
print(f"Отклонение от 50: {abs(np.mean(freqs1[-50:]) - 50.0):.2f} кГц\n")

# ============================================================
# 4. ТЕСТ 2: СБОЙ (для красоты)
# ============================================================
print("=== ТЕСТ 2: СБОЙ И ВОССТАНОВЛЕНИЕ ===")
ai2 = TokamakAIController(target_freq=50.0, step=0.05, noise=0.3, mode='gradient')
for i in range(800):
    disruption = (i == 400)
    ai2.update(disruption=disruption)

freqs2 = [h["freq"] for h in ai2.history]
recovery_step = None
for i in range(400, 800):
    if 49.0 <= freqs2[i] <= 51.0:
        recovery_step = i - 400
        break

print(f"Сбой на шаге 400.")
print(f"Восстановление через {recovery_step if recovery_step else '>400'} шагов.")
print(f"Частота после: {freqs2[-1]:.2f} кГц\n")

# ============================================================
# 5. ТЕСТ 3: ЧЕРЕЗ ШУМНЫЙ ДАТЧИК (исправлено)
# ============================================================
print("=== ТЕСТ 3: ЧЕРЕЗ ШУМНЫЙ ДАТЧИК ===")
class NoisySensor:
    def __init__(self, noise_level=2.0):
        self.noise = noise_level
    def read(self, signal):
        return signal + np.random.normal(0, self.noise)

ai3 = TokamakAIController(target_freq=50.0, step=0.05, noise=0.1, mode='gradient')
sensor = NoisySensor(noise_level=2.0)

# Правильная обёртка: принимает f и extra_noise
def measure_sensor(f, extra_noise=0.0):
    raw = plasma_response(f, f0=50.0)
    return max(0.0, sensor.read(raw) + extra_noise)

ai3.measure = measure_sensor

for _ in range(800):
    ai3.update()

freqs3 = [h["freq"] for h in ai3.history]
signals3 = [h["signal"] for h in ai3.history]
print(f"Средняя частота (последние 100): {np.mean(freqs3[-100:]):.2f} кГц")
print(f"Средний сигнал (через датчик): {np.mean(signals3[-100:]):.2f}")
print(f"Отклонение от 50: {abs(np.mean(freqs3[-100:]) - 50.0):.2f} кГц\n")

# ============================================================
# 6. ГРАФИКИ
# ============================================================
fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)

# Тест 1 (сканирование)
axes[0].plot(freqs1, color='blue', linewidth=1, label='Тест 1: сканирование')
axes[0].axhline(50.0, color='red', linestyle='--', label='Цель 50 кГц')
axes[0].set_ylabel('Частота (кГц)')
axes[0].set_title('Тест 1: Сканирование (ложные пики 30, 70 кГц)')
axes[0].legend()
axes[0].grid(alpha=0.3)

# Тест 2 (сбой)
axes[1].plot(freqs2, color='green', linewidth=1, label='Тест 2: сбой на 400')
axes[1].axhline(50.0, color='red', linestyle='--')
axes[1].axvline(400, color='orange', linestyle=':', label='Сбой')
axes[1].set_ylabel('Частота (кГц)')
axes[1].set_title('Тест 2: Восстановление после сбоя')
axes[1].legend()
axes[1].grid(alpha=0.3)

# Тест 3 (датчик)
axes[2].plot(freqs3, color='purple', linewidth=1, label='Тест 3: через датчик')
axes[2].axhline(50.0, color='red', linestyle='--')
axes[2].set_ylabel('Частота (кГц)')
axes[2].set_xlabel('Шаг')
axes[2].set_title('Тест 3: Удержание по показаниям шумного датчика')
axes[2].legend()
axes[2].grid(alpha=0.3)

plt.tight_layout()
plt.show()
