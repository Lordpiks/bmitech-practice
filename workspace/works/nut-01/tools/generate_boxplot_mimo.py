"""Строит boxplot DeepSeek vs MiMo по ошибкам калорий (MAE %) для презентации.

Данные берутся из out/metrics.json и out/metrics_mimo.json, которые считает
calculate_metrics.py. Скрипт повторяет оформление generate_boxplot.py
(DeepSeek vs Big Pickle), чтобы слайды выглядели одинаково.

Запуск из корня репозитория:
    python workspace/works/nut-01/tools/generate_boxplot_mimo.py
"""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

BASE = Path(__file__).resolve().parent.parent
OUT_DIR = BASE / "out"
REPORT_DIR = BASE / "report"

with open(OUT_DIR / "metrics.json", "r", encoding="utf-8") as f:
    deepseek = json.load(f)
with open(OUT_DIR / "metrics_mimo.json", "r", encoding="utf-8") as f:
    mimo = json.load(f)

deepseek_errors = [d["errors_percent"]["kcal"] for d in deepseek["dishes"]]
mimo_errors = [
    d["errors_percent"]["kcal"] for d in mimo["dishes"] if d["status"] == "ok"
]

fig, ax = plt.subplots(figsize=(10.24, 6.03))
data = [deepseek_errors, mimo_errors]
labels = ["DeepSeek V4.1 Flash Free", "MiMo-V2.6-Flash"]
bp = ax.boxplot(data, tick_labels=labels, patch_artist=True, widths=0.5)

colors = ["#3498db", "#e74c3c"]
for patch, color in zip(bp["boxes"], colors):
    patch.set_facecolor(color)
    patch.set_alpha(0.7)

for i, d in enumerate(data):
    x = np.random.normal(i + 1, 0.04, size=len(d))
    ax.scatter(x, d, alpha=0.5, color="black", s=15)

ax.set_ylabel("Ошибка по калориям (MAE %)")
ax.set_title("Сравнение ошибок по калориям: DeepSeek vs MiMo")
ax.grid(axis="y", linestyle="--", alpha=0.7)
ax.axhline(y=15, color="green", linestyle="--", label="Порог 15%")
ax.legend()

plt.tight_layout()
out_path = REPORT_DIR / "boxplot_mimo.png"
plt.savefig(out_path, dpi=200)
print(f"Boxplot сохранен: {out_path}")
