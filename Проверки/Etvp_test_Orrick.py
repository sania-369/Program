import numpy as np
import matplotlib.pyplot as plt

# ============================================================
# 1. ЧИСЛА ORRICK (из Complex Mechanics, ноябрь 2026)
# ============================================================
orrick_numbers = {
    "alpha_inv": 137.035821,      # 1/α (Orrick)
    "mass_top_GeV": 172.6108,     # m_t (Orrick)
    "mass_neutron_GeV": 0.939565, # m_n (Orrick, предсказание)
    "WZ_ratio": 0.8814022,        # m_W / m_Z (Orrick)
}

# CODATA (эксперимент)
codata = {
    "alpha_inv": 137.035999084,
    "mass_top_GeV": 172.60,       # ± 0.27
    "mass_neutron_GeV": 0.939565, # совпадает
    "WZ_ratio": 0.8812847,        # ± 0.0000866
}

# ============================================================
# 2. ЛОГИКА ЕТВП (C, S, k)
# ============================================================
PHI = (1 + 5**0.5) / 2
C_MIN = PHI ** -10
C_MAX = 1 - PHI ** -20
TARGET_C = 0.8695  # из твоей симуляции v13.4

def evtp_alpha(C, S=0.15):
    """1/α как функция C (из ETVP v13.4)."""
    delta_C = C - 0.87
    delta_S = S - 0.15
    return 137.036 * (1 + 0.1 * delta_C * (1 - S) + 0.05 * 0)  # без шума

def evtp_mass_top(C, S=0.15):
    """m_t как функция C (упрощённо, через массовый сектор)."""
    delta_C = C - 0.87
    return 172.60 * (1 + 0.05 * delta_C * (1 - S))

def evtp_mass_neutron(C, S=0.15):
    """m_n как функция C (упрощённо)."""
    delta_C = C - 0.87
    return 0.939565 * (1 + 0.02 * delta_C * (1 - S))

def evtp_WZ_ratio(C, S=0.15):
    """W/Z как функция C (упрощённо)."""
    delta_C = C - 0.87
    return 0.8812847 * (1 + 0.01 * delta_C * (1 - S))

# ============================================================
# 3. ПРОВЕРКА: ГДЕ C ДАЁТ ЧИСЛА ORRICK?
# ============================================================
C_range = np.linspace(C_MIN, C_MAX, 1000)
results = []

for C in C_range:
    alpha = evtp_alpha(C)
    m_t = evtp_mass_top(C)
    m_n = evtp_mass_neutron(C)
    wz = evtp_WZ_ratio(C)

    # Сравнение с Orrick
    diff_alpha = abs(alpha - orrick_numbers["alpha_inv"]) / orrick_numbers["alpha_inv"]
    diff_m_t = abs(m_t - orrick_numbers["mass_top_GeV"]) / orrick_numbers["mass_top_GeV"]
    diff_m_n = abs(m_n - orrick_numbers["mass_neutron_GeV"]) / orrick_numbers["mass_neutron_GeV"]
    diff_wz = abs(wz - orrick_numbers["WZ_ratio"]) / orrick_numbers["WZ_ratio"]

    results.append({
        "C": C,
        "diff_alpha": diff_alpha,
        "diff_m_t": diff_m_t,
        "diff_m_n": diff_m_n,
        "diff_wz": diff_wz,
    })

# ============================================================
# 4. ВЫВОД: ЛУЧШИЙ C ДЛЯ КАЖДОГО ЧИСЛА
# ============================================================
print("=== ПРОВЕРКА ORRICK МЕТОДОМ ЕТВП ===\n")
for key in ["alpha_inv", "mass_top_GeV", "mass_neutron_GeV", "WZ_ratio"]:
    best = min(results, key=lambda x: x[f"diff_{key.replace('_inv', '').replace('_GeV', '').replace('_ratio', '')}"])
    print(f"{key}:")
    print(f"  Orrick: {orrick_numbers[key]}")
    print(f"  Лучший C (ETVP): {best['C']:.4f}")
    print(f"  Отклонение: {best[f'diff_{key.replace('_inv', '').replace('_GeV', '').replace('_ratio', '')}']*100:.4f}%")
    print()

# ============================================================
# 5. ГРАФИК
# ============================================================
fig, axes = plt.subplots(2, 2, figsize=(12, 10))
axes = axes.flatten()

for i, key in enumerate(["alpha_inv", "mass_top_GeV", "mass_neutron_GeV", "WZ_ratio"]):
    diffs = [r[f"diff_{key.replace('_inv', '').replace('_GeV', '').replace('_ratio', '')}"] for r in results]
    axes[i].plot(C_range, diffs, color='blue')
    axes[i].axvline(TARGET_C, color='red', linestyle='--', label=f'C_target={TARGET_C}')
    axes[i].set_title(f'{key}: отклонение от Orrick')
    axes[i].set_xlabel('C')
    axes[i].set_ylabel('Отклонение')
    axes[i].legend()
    axes[i].grid(True, alpha=0.3)

plt.tight_layout()
plt.show()
