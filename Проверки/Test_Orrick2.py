import numpy as np
import matplotlib.pyplot as plt
import importlib.util
import sys

# ============================================================
# 1. ИМПОРТ ТВОЕГО КЛАССА
# ============================================================
# Предполагаем, что файл лежит в той же папке
module_name = "ETVP_13.3_Hyperbolic_mod_alpha-e8"
file_path = "ETVP_13.3_Hyperbolic_mod_alpha-e8.py"

spec = importlib.util.spec_from_file_location(module_name, file_path)
etvp_module = importlib.util.module_from_spec(spec)
sys.modules[module_name] = etvp_module
spec.loader.exec_module(etvp_module)

# Теперь у нас есть доступ к классу и константам
ETVEComplexCoreV133Hyperbolic = etvp_module.ETVEComplexCoreV133Hyperbolic
GLOBAL_C_MIN = etvp_module.GLOBAL_C_MIN
GLOBAL_C_MAX = etvp_module.GLOBAL_C_MAX

# ============================================================
# 2. ЧИСЛА ORRICK (Complex Mechanics)
# ============================================================
orrick_numbers = {
    "alpha_inv": 137.035821,
    "mass_top_GeV": 172.6108,   # не используется напрямую в v13.3, но для справки
    "WZ_ratio": 0.8814022,      # не используется напрямую в v13.3
}
codata_alpha = 137.035999084

# ============================================================
# 3. ФУНКЦИЯ ПРОГОНА ДЛЯ КОНКРЕТНОГО C
# ============================================================
def run_at_C(target_C, steps=2000):
    """Запускает модель при заданном C и возвращает средние значения."""
    model = ETVEComplexCoreV133Hyperbolic(memory_depth=100)
    
    # Принудительно ставим C и S
    model.C = target_C
    model.S = 0.15
    
    # Прогон
    for i in range(steps):
        # Без шума, чтобы увидеть чистый эффект C
        model.evolve(entropy_flux=0.0, time_step=1.0)
    
    # Средние за последние 200 шагов
    n = 200
    alpha_mean = np.mean(model.history["alpha"][-n:])
    mass_mean = np.mean(model.history["mass_ratio"][-n:])
    G_mean = np.mean(model.history["G"][-n:])
    
    return alpha_mean, mass_mean, G_mean

# ============================================================
# 4. СКАНИРОВАНИЕ ПО C
# ============================================================
print("=== ПРОВЕРКА: ПРИ КАКОМ C МОДЕЛЬ ДАЁТ ЧИСЛА ORRICK? ===\n")

C_values = np.linspace(0.80, 0.99, 20)  # диапазон C
results = []

for C in C_values:
    alpha, mass, G = run_at_C(C, steps=1000)
    diff_orrick = abs(alpha - orrick_numbers["alpha_inv"]) / orrick_numbers["alpha_inv"] * 100
    diff_codata = abs(alpha - codata_alpha) / codata_alpha * 100
    results.append({
        "C": C,
        "alpha": alpha,
        "diff_orrick": diff_orrick,
        "diff_codata": diff_codata,
        "mass": mass,
        "G": G
    })
    print(f"C = {C:.3f} | 1/α = {alpha:.4f} | Δ(Orrick) = {diff_orrick:.4f}% | Δ(CODATA) = {diff_codata:.4f}%")

# ============================================================
# 5. НАХОДИМ ЛУЧШИЙ C ДЛЯ ORRICK
# ============================================================
best = min(results, key=lambda x: x["diff_orrick"])
print("\n--- ЛУЧШИЙ C ДЛЯ ORRICK ---")
print(f"C = {best['C']:.4f}")
print(f"1/α = {best['alpha']:.6f}")
print(f"Orrick: {orrick_numbers['alpha_inv']}")
print(f"Отклонение: {best['diff_orrick']:.4f}%")
print(f"(CODATA: {codata_alpha}, отклонение {best['diff_codata']:.4f}%)")

# ============================================================
# 6. ГРАФИК
# ============================================================
fig, ax1 = plt.subplots(figsize=(10, 6))

Cs = [r["C"] for r in results]
alphas = [r["alpha"] for r in results]
diffs_orrick = [r["diff_orrick"] for r in results]

color = 'tab:blue'
ax1.set_xlabel('C (когерентность)')
ax1.set_ylabel('1/α', color=color)
ax1.plot(Cs, alphas, color=color, marker='o', label='1/α (ETVP)')
ax1.axhline(orrick_numbers["alpha_inv"], color='red', linestyle='--', label='Orrick (137.035821)')
ax1.axhline(codata_alpha, color='green', linestyle=':', label='CODATA (137.035999)')
ax1.tick_params(axis='y', labelcolor=color)
ax1.legend(loc='upper left')
ax1.grid(True, alpha=0.3)

ax2 = ax1.twinx()
color = 'tab:orange'
ax2.set_ylabel('Отклонение от Orrick, %', color=color)
ax2.plot(Cs, diffs_orrick, color=color, marker='s', linestyle='--', label='Δ(Orrick)')
ax2.tick_params(axis='y', labelcolor=color)
ax2.legend(loc='upper right')

plt.title('Проверка Orrick методом ЕТВП (v13.3 Hyperbolic)')
plt.tight_layout()
plt.show()
