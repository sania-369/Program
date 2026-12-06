import numpy as np
import matplotlib.pyplot as plt
import importlib.util
import sys

# ============================================================
# 1. ИМПОРТ ТВОЕГО КЛАССА (исправленный путь)
# ============================================================
module_name = "ETVP_13.3_Hyperbolic_mod_alpha-e8"
# Полный путь к файлу на твоём ПК:
file_path = r"C:\Users\sania\Desktop\Etvp\ETVP_13.3_Hyperbolic_mod_alpha-e8.py"

spec = importlib.util.spec_from_file_location(module_name, file_path)
if spec is None:
    print(f"❌ Не могу найти файл: {file_path}")
    print("Проверь, что файл лежит именно там.")
    sys.exit(1)

etvp_module = importlib.util.module_from_spec(spec)
sys.modules[module_name] = etvp_module
spec.loader.exec_module(etvp_module)

# Теперь у нас есть доступ к классу
ETVEComplexCoreV133Hyperbolic = etvp_module.ETVEComplexCoreV133Hyperbolic
GLOBAL_C_MIN = etvp_module.GLOBAL_C_MIN
GLOBAL_C_MAX = etvp_module.GLOBAL_C_MAX

# ============================================================
# 2. ЧИСЛА ORRICK
# ============================================================
orrick_alpha = 137.035821
codata_alpha = 137.035999084

# ============================================================
# 3. ФУНКЦИЯ ПРОГОНА
# ============================================================
def run_at_C(target_C, steps=1000):
    model = ETVEComplexCoreV133Hyperbolic(memory_depth=100)
    model.C = target_C
    model.S = 0.15
    for i in range(steps):
        model.evolve(entropy_flux=0.0, time_step=1.0)
    
    n = 200
    alpha_mean = np.mean(model.history["alpha"][-n:])
    return alpha_mean

# ============================================================
# 4. СКАНИРОВАНИЕ
# ============================================================
print("=== ПРОВЕРКА ORRICK МЕТОДОМ ЕТВП (v13.3) ===\n")
C_values = np.linspace(0.80, 0.99, 15)
results = []

for C in C_values:
    alpha = run_at_C(C, steps=500) # 500 шагов для скорости
    diff_orrick = abs(alpha - orrick_alpha) / orrick_alpha * 100
    diff_codata = abs(alpha - codata_alpha) / codata_alpha * 100
    results.append({"C": C, "alpha": alpha, "diff_orrick": diff_orrick})
    print(f"C = {C:.3f} | 1/α = {alpha:.4f} | Δ(Orrick) = {diff_orrick:.4f}% | Δ(CODATA) = {diff_codata:.4f}%")

# ============================================================
# 5. ЛУЧШИЙ C
# ============================================================
best = min(results, key=lambda x: x["diff_orrick"])
print("\n--- ЛУЧШИЙ C ДЛЯ ORRICK ---")
print(f"C = {best['C']:.4f}")
print(f"1/α = {best['alpha']:.6f}")
print(f"Orrick: {orrick_alpha}")
print(f"Отклонение: {best['diff_orrick']:.4f}%")

# ============================================================
# 6. ГРАФИК
# ============================================================
fig, ax1 = plt.subplots(figsize=(10, 6))
Cs = [r["C"] for r in results]
alphas = [r["alpha"] for r in results]
ax1.plot(Cs, alphas, color='blue', marker='o', label='1/α (ETVP)')
ax1.axhline(orrick_alpha, color='red', linestyle='--', label='Orrick')
ax1.axhline(codata_alpha, color='green', linestyle=':', label='CODATA')
ax1.set_xlabel('C')
ax1.set_ylabel('1/α')
ax1.legend()
ax1.grid(True, alpha=0.3)
plt.title('Проверка Orrick методом ЕТВП')
plt.show()
