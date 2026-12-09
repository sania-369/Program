import numpy as np
import matplotlib.pyplot as plt
from collections import deque

# ============================================================
# 1. МОДЕЛЬ «ОТКЛИКА ПЛАЗМЫ» (Лоренцев пик на 50 кГц)
# ============================================================
def plasma_response(f, f0=50.0, gamma=2.0, A=100.0):
    """Отклик плазмы: чем ближе к f0, тем выше сигнал."""
    return A / (1 + ((f - f0) / gamma) ** 2)

# ============================================================
# 2. ИИ-КОНТРОЛЛЕР (ищет и держит резонанс)
# ============================================================
class TokamakAIController:
    def __init__(self, target_freq=50.0, step=0.1, noise=0.5):
        self.freq = target_freq - 5.0 # начинаем «в стороне»
        self.target = target_freq
        self.step = step
        self.noise = noise
        self.history = []
        self.C = 0.8 # начальная когерентность

    def measure(self, f):
        """Измеряем отклик с шумом (как в реальном эксперименте)."""
        signal = plasma_response(f, f0=self.target)
        measured = signal + np.random.normal(0, self.noise)
        return max(0.0, measured)

    def update(self):
        """Один шаг: градиентный подъём к резонансу."""
        r_now = self.measure(self.freq)
        r_prev = self.measure(self.freq - self.step)
        grad = (r_now - r_prev) / self.step

        # Шаг к резонансу (с адаптацией по C)
        self.freq += self.step * np.sign(grad) * (1.0 + self.C)
        self.freq = np.clip(self.freq, 40.0, 60.0)

        # «Дыхание» (микроколебания, чтобы не залипнуть)
        self.freq += 0.05 * np.sin(len(self.history) / 10.0)

        # C растёт, если сигнал высокий (резонанс)
        self.C = 0.8 + 0.2 * (r_now / 100.0)
        self.C = np.clip(self.C, 0.5, 0.99)

        self.history.append({
            "freq": self.freq,
            "signal": r_now,
            "C": self.C
        })
        return self.history[-1]

# ============================================================
# 3. ЗАПУСК
# ============================================================
ai = TokamakAIController(target_freq=50.0, step=0.05, noise=0.3)

for _ in range(500):
    ai.update()

# ============================================================
# 4. РЕЗУЛЬТАТЫ
# ============================================================
freqs = [h["freq"] for h in ai.history]
signals = [h["signal"] for h in ai.history]
Cs = [h["C"] for h in ai.history]

print("=== РЕЗУЛЬТАТЫ УДЕРЖАНИЯ ===")
print(f"Средняя частота (последние 100): {np.mean(freqs[-100:]):.2f} кГц")
print(f"Средний сигнал (последние 100): {np.mean(signals[-100:]):.2f}")
print(f"Средняя C (последние 100): {np.mean(Cs[-100:]):.2f}")
print(f"Отклонение от 50 кГц: {abs(np.mean(freqs[-100:]) - 50.0):.2f} кГц")

# ============================================================
# 5. ГРАФИК
# ============================================================
fig, axes = plt.subplots(3, 1, figsize=(12, 8), sharex=True)

axes[0].plot(freqs, color='blue', linewidth=1)
axes[0].axhline(50.0, color='red', linestyle='--', label='Цель (50 кГц)')
axes[0].set_ylabel('Частота (кГц)')
axes[0].set_title('ИИ ищет и держит резонанс (40–60 кГц)')
axes[0].legend()
axes[0].grid(alpha=0.3)

axes[1].plot(signals, color='green', linewidth=1)
axes[1].set_ylabel('Сигнал (отклик плазмы)')
axes[1].set_title('Отклик плазмы (чем выше, тем ближе к резонансу)')
axes[1].grid(alpha=0.3)

axes[2].plot(Cs, color='purple', linewidth=1)
axes[2].axhline(0.99, color='orange', linestyle='--', label='C_max')
axes[2].set_ylabel('C (когерентность)')
axes[2].set_xlabel('Шаг')
axes[2].set_title('Когерентность C растёт при резонансе')
axes[2].legend()
axes[2].grid(alpha=0.3)

plt.tight_layout()
plt.show()
