import numpy as np
import matplotlib.pyplot as plt
from collections import deque

# ============================================================
# 1. ТВОИ КЛАССЫ (встроены)
# ============================================================
class ETVEDynamicResonance:
    def __init__(self, target=0.965, chaos_buffer=0.015):
        self.target = target
        self.buffer = chaos_buffer
        self.current_coherence = target
        self.iteration = 0
    def get_coherence(self, external_entropy=0):
        self.iteration += 1
        breathing = np.sin(self.iteration / 20.0) * self.buffer
        adaptation = external_entropy * 0.02
        new_coh = self.target + breathing + adaptation
        self.current_coherence = np.clip(new_coh, 0.92, 0.985)
        return self.current_coherence

class ETVEAutoPilotV11:
    def __init__(self, target_kcf=1.2):
        self.target_kcf = target_kcf
        self.ai_op_coherence = 0.95
        self.system_entropy = 0.5
    def update(self):
        current_kcf = (self.ai_op_coherence * 2.0) - self.system_entropy
        error = self.target_kcf - current_kcf
        self.ai_op_coherence += error * 0.1
        self.system_entropy *= 0.95
        return current_kcf, self.ai_op_coherence, self.system_entropy

def evaluate_etve_v12(target_coherence):
    base_kcf = 1.0
    kcf = base_kcf + (target_coherence ** 2) * 0.8
    stability = 1.0 - (1.0 - target_coherence) / 2
    chaos_factor = (1.0 - target_coherence) * 0.5
    return {"kcf": kcf, "stability": stability, "chaos": chaos_factor}

# ============================================================
# 2. МОДЕЛЬ ПЛАЗМЫ (частота + мощность)
# ============================================================
def plasma_response(f, P, f0=50.0, gamma=2.0, A=100.0, P_threshold=43.0):
    freq_part = A / (1 + ((f - f0) / gamma) ** 2)
    power_factor = min(1.0, P / P_threshold)
    return freq_part * power_factor

# ============================================================
# 3. ИНТЕГРИРОВАННЫЙ КОНТРОЛЛЕР (все три компонента)
# ============================================================
class TokamakAIController:
    def __init__(self, target_freq=50.0, step=0.05, sensor_noise=2.0, avg_window=10):
        self.freq = target_freq - 10.0
        self.target = target_freq
        self.step = step
        self.sensor_noise = sensor_noise
        self.avg_window = avg_window
        self.history = []
        self.P = 20.0
        self.P_threshold = 43.0
        self.P_max = 73.0
        
        # Твои компоненты
        self.dynamic = ETVEDynamicResonance(target=0.965, chaos_buffer=0.015)
        self.autopilot = ETVEAutoPilotV11(target_kcf=1.2)
        self.measure_buffer = deque(maxlen=avg_window)

    def measure_avg(self, f, P):
        self.measure_buffer.clear()
        for _ in range(self.avg_window):
            raw = plasma_response(f, P, f0=self.target)
            noisy = raw + np.random.normal(0, self.sensor_noise)
            self.measure_buffer.append(noisy)
        return np.mean(self.measure_buffer)

    def update(self):
        # 1. Автопилот v1.1: управляет C через Kcf
        current_kcf, C_auto, entropy = self.autopilot.update()
        
        # 2. Dynamic Resonance: «дыхание» и Z-принцип
        C_dynamic = self.dynamic.get_coherence(external_entropy=entropy)
        
        # 3. Итоговая C (среднее между автопилотом и дыханием)
        C_final = 0.5 * C_auto + 0.5 * C_dynamic
        
        # 4. Оценка v1.2: Kcf, stability, chaos
        eval_v12 = evaluate_etve_v12(C_final)
        
        # 5. Поиск частоты (градиент)
        r_now = self.measure_avg(self.freq, self.P)
        r_prev = self.measure_avg(self.freq - self.step, self.P)
        grad = (r_now - r_prev) / self.step
        self.freq += self.step * np.sign(grad) * (1.0 + C_final)
        self.freq = np.clip(self.freq, 40.0, 60.0)
        self.freq += 0.03 * np.sin(len(self.history) / 10.0)
        
        # 6. Мощность: держим выше порога, если сигнал < 95
        if r_now < 95.0:
            self.P += 0.5
        else:
            self.P -= 0.1
        self.P = np.clip(self.P, 0.0, self.P_max)
        
        # 7. Запись
        self.history.append({
            "freq": self.freq,
            "P": self.P,
            "signal": r_now,
            "C_auto": C_auto,
            "C_dynamic": C_dynamic,
            "C_final": C_final,
            "kcf": current_kcf,
            "stability": eval_v12["stability"],
            "chaos": eval_v12["chaos"]
        })
        return self.history[-1]

# ============================================================
# 4. ЗАПУСК
# ============================================================
print("=== ТЕСТ: ИНТЕГРАЦИЯ ВСЕХ КОМПОНЕНТОВ (v1.1 + v1.2 + Dynamic) ===")
ai = TokamakAIController(target_freq=50.0, step=0.05, sensor_noise=2.0, avg_window=10)

for i in range(1500):
    ai.update()

freqs = [h["freq"] for h in ai.history]
powers = [h["P"] for h in ai.history]
signals = [h["signal"] for h in ai.history]
C_finals = [h["C_final"] for h in ai.history]
kcfs = [h["kcf"] for h in ai.history]

print(f"Средняя частота (последние 100): {np.mean(freqs[-100:]):.2f} кГц")
print(f"Средняя мощность (последние 100): {np.mean(powers[-100:]):.2f} МВт")
print(f"Средний сигнал (последние 100): {np.mean(signals[-100:]):.2f}")
print(f"Средняя C_final (последние 100): {np.mean(C_finals[-100:]):.4f}")
print(f"Средний Kcf (последние 100): {np.mean(kcfs[-100:]):.4f}")
print(f"Отклонение от 50: {abs(np.mean(freqs[-100:]) - 50.0):.2f} кГц")

# ============================================================
# 5. ГРАФИКИ
# ============================================================
fig, axes = plt.subplots(5, 1, figsize=(12, 14), sharex=True)

axes[0].plot(freqs, color='blue', linewidth=1)
axes[0].axhline(50.0, color='red', linestyle='--', label='Цель 50 кГц')
axes[0].set_ylabel('Частота (кГц)')
axes[0].set_title('Частота (ИИ ищет резонанс)')
axes[0].legend()
axes[0].grid(alpha=0.3)

axes[1].plot(powers, color='orange', linewidth=1)
axes[1].axhline(43.0, color='red', linestyle='--', label='Порог 43 МВт')
axes[1].set_ylabel('Мощность (МВт)')
axes[1].set_title('Мощность (держим выше порога)')
axes[1].legend()
axes[1].grid(alpha=0.3)

axes[2].plot(signals, color='green', linewidth=1)
axes[2].set_ylabel('Сигнал')
axes[2].set_title('Отклик плазмы')
axes[2].grid(alpha=0.3)

axes[3].plot(C_finals, color='purple', linewidth=1, label='C_final')
axes[3].plot(kcfs, color='cyan', linewidth=1, alpha=0.5, label='Kcf')
axes[3].axhline(0.965, color='orange', linestyle='--', label='target C')
axes[3].set_ylabel('C / Kcf')
axes[3].set_title('Когерентность (Dynamic + AutoPilot)')
axes[3].legend()
axes[3].grid(alpha=0.3)

axes[4].plot([h["stability"] for h in ai.history], color='magenta', linewidth=1, label='stability')
axes[4].plot([h["chaos"] for h in ai.history], color='gray', linewidth=1, alpha=0.7, label='chaos')
axes[4].set_ylabel('Оценка v1.2')
axes[4].set_xlabel('Шаг')
axes[4].set_title('Оценка v1.2 (stability, chaos)')
axes[4].legend()
axes[4].grid(alpha=0.3)

plt.tight_layout()
plt.show()
