#!/usr/bin/env python3
"""
build_notebook.py — собирает отчётный ноутбук NUT-01 из out/metrics*.json.

Скрипт не считает метрики заново: он берёт готовые JSON от calculate_metrics.py
и раскладывает их в читаемый .ipynb (сводка, нутриенты, блюда, критерии приёмки).

Использование:
    python build_notebook.py
    python build_notebook.py --metrics out/metrics.json out/metrics_bigpickle.json
    python build_notebook.py --out report/nut01_report.ipynb
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

# scripts/build_notebook.py -> scripts -> nut01-notebook -> skills -> .opencode -> workspace
SKILL_DIR = Path(__file__).resolve().parent.parent
WORKSPACE_DIR = SKILL_DIR.parent.parent.parent
DEFAULT_NUT_DIR = WORKSPACE_DIR / "works" / "nut-01"
DEFAULT_OUT = DEFAULT_NUT_DIR / "report" / "nut01_report.ipynb"

NUTRIENT_ORDER = ("kcal", "protein", "fat", "carbs")
NUTRIENT_RU = {
    "kcal": "Калории",
    "protein": "Белки",
    "fat": "Жиры",
    "carbs": "Углеводы",
}


def fmt(value: Any, digits: int = 2) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "да" if value else "нет"
    if isinstance(value, (int, float)):
        return f"{value:.{digits}f}"
    return str(value)


def esc(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def table(header: Iterable[str], rows: Iterable[Iterable[Any]]) -> str:
    header = list(header)
    lines = [
        "| " + " | ".join(esc(h) for h in header) + " |",
        "|" + "|".join("---" for _ in header) + "|",
    ]
    for row in rows:
        lines.append("| " + " | ".join(esc(c) for c in row) + " |")
    return "\n".join(lines)


def md_cell(text: str, cell_id: str) -> dict:
    return {
        "cell_type": "markdown",
        "id": cell_id,
        "metadata": {},
        "source": text.splitlines(keepends=True),
    }


def code_cell(text: str, cell_id: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "id": cell_id,
        "metadata": {},
        "outputs": [],
        "source": text.splitlines(keepends=True),
    }


def load_metrics(paths: list[Path]) -> list[tuple[Path, dict]]:
    loaded = []
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        loaded.append((path, data))
    return loaded


def model_title(path: Path, data: dict) -> str:
    meta = data.get("meta", {})
    name = meta.get("model") or path.stem
    return str(name)


def summary_rows(metrics: list[tuple[Path, dict]]) -> list[list[Any]]:
    rows = []
    for path, data in metrics:
        summary = data.get("summary", {})
        rows.append(
            [
                model_title(path, data),
                summary.get("n_dishes"),
                summary.get("n_valid"),
                summary.get("n_failed"),
                fmt(summary.get("mae_percent")),
                fmt(summary.get("match_percent")),
                fmt(summary.get("mae_threshold"), 0),
                fmt(summary.get("match_threshold"), 0),
            ]
        )
    return rows


def nutrient_rows(data: dict) -> list[list[Any]]:
    nutrients = data.get("nutrients", {})
    rows = []
    for key in NUTRIENT_ORDER:
        item = nutrients.get(key, {})
        rows.append(
            [
                NUTRIENT_RU.get(key, key),
                fmt(item.get("mae_percent")),
                fmt(item.get("match_percent")),
                fmt(item.get("bias_percent")),
                fmt(item.get("mean_reference")),
                fmt(item.get("mean_predicted")),
            ]
        )
    return rows


def dish_rows(data: dict) -> list[list[Any]]:
    rows = []
    for item in data.get("dishes", []):
        rows.append(
            [
                item.get("dish_key") or item.get("dish_id"),
                item.get("name"),
                item.get("status"),
                fmt(item.get("mae_percent")),
                fmt(item.get("match_percent")),
            ]
        )
    return rows


def acceptance_rows(data: dict) -> list[list[Any]]:
    summary = data.get("summary", {})
    return [
        [
            "AC-01 MAE %",
            fmt(summary.get("mae_percent")),
            "≤ " + fmt(summary.get("mae_threshold"), 0),
            "ПРОЙДЕН" if summary.get("mae_threshold_passed") else "не пройден",
        ],
        [
            "AC-02 Match %",
            fmt(summary.get("match_percent")),
            "≥ " + fmt(summary.get("match_threshold"), 0),
            "ПРОЙДЕН" if summary.get("match_threshold_passed") else "не пройден",
        ],
        [
            "Валидные ответы",
            f"{summary.get('n_valid')} / {summary.get('n_dishes')}",
            "≥ 98 %",
            "да"
            if (summary.get("n_dishes") or 0)
            and (summary.get("n_valid") or 0) / summary["n_dishes"] >= 0.98
            else "нет",
        ],
    ]


def build_notebook(metrics: list[tuple[Path, dict]], title: str) -> dict:
    cells: list[dict] = []
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M")

    cells.append(
        md_cell(
            f"# {title}\n\n"
            f"Отчёт собран автоматически **{stamp}** скиллом `nut01-notebook`.\n\n"
            "Источники метрик:\n\n"
            + "\n".join(f"- `{path.name}`" for path, _ in metrics)
            + "\n\nЧисла не вводятся вручную: они взяты из JSON, который посчитал "
            "`tools/calculate_metrics.py`.\n",
            "md-title",
        )
    )

    cells.append(
        code_cell(
            "import json, pathlib\n"
            "METRICS = [\n"
            + "".join(f"    pathlib.Path({str(path)!r}),\n" for path, _ in metrics)
            + "]\n"
            "data = [json.loads(p.read_text(encoding='utf-8')) for p in METRICS]\n"
            "[(d['meta']['model'], d['summary']) for d in data]\n",
            "code-load",
        )
    )

    cells.append(
        md_cell(
            "## Сводка по моделям\n\n"
            + table(
                [
                    "Модель",
                    "Блюд",
                    "Валидных",
                    "Провалов",
                    "MAE %",
                    "Match %",
                    "Порог MAE",
                    "Порог Match",
                ],
                summary_rows(metrics),
            )
            + "\n",
            "md-summary",
        )
    )

    for index, (path, data) in enumerate(metrics):
        nutrient_table = table(
            ["Нутриент", "MAE %", "Match %", "Смещение %", "Средний эталон", "Средний прогноз"],
            nutrient_rows(data),
        )
        dish_table = table(
            ["Блюдо", "Название", "Статус", "MAE %", "Match %"],
            dish_rows(data),
        )
        cells.append(
            md_cell(
                f"## Модель: {model_title(path, data)}\n\n"
                f"Источник: `{path.name}`\n\n"
                f"### MAE и Match по нутриентам\n\n{nutrient_table}\n\n"
                f"### Результаты по блюдам\n\n{dish_table}\n",
                f"md-model-{index}",
            )
        )

    acceptance_blocks = []
    for path, data in metrics:
        acceptance_blocks.append(
            f"### {model_title(path, data)}\n\n"
            + table(["Критерий", "Значение", "Порог", "Итог"], acceptance_rows(data))
        )
    cells.append(
        md_cell(
            "## Критерии приёмки\n\n" + "\n\n".join(acceptance_blocks) + "\n",
            "md-acceptance",
        )
    )

    cells.append(
        md_cell(
            "## Выводы\n\n"
            "- Заполняется по итогам сравнения: какая модель проходит AC-01 и AC-02.\n"
            "- Провал модели фиксируется как ошибка прогона, а не исключается из выборки.\n"
            "- Любое изменение скилла (промпт, схема, few-shot) — новая версия и новый прогон.\n\n"
            "*Оценка носит информационный характер и не является медицинской рекомендацией.*\n",
            "md-conclusions",
        )
    )

    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def discover_metrics(nut_dir: Path) -> list[Path]:
    out_dir = nut_dir / "out"
    paths = sorted(out_dir.glob("metrics*.json"))
    if not paths:
        raise SystemExit(f"Не найдены файлы метрик в {out_dir}")
    return paths


def main() -> int:
    parser = argparse.ArgumentParser(description="Собрать ноутбук NUT-01 из метрик")
    parser.add_argument(
        "--metrics",
        type=Path,
        nargs="+",
        help="файлы метрик (по умолчанию все out/metrics*.json)",
    )
    parser.add_argument(
        "--nut-dir",
        type=Path,
        default=DEFAULT_NUT_DIR,
        help=f"папка задачи nut-01 (по умолчанию {DEFAULT_NUT_DIR})",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help=f"путь к .ipynb (по умолчанию {DEFAULT_OUT})",
    )
    parser.add_argument("--title", default="NUT-01 — нутриентный анализ")
    args = parser.parse_args()

    nut_dir = args.nut_dir.resolve()
    paths = [p.resolve() for p in args.metrics] if args.metrics else discover_metrics(nut_dir)
    missing = [str(p) for p in paths if not p.is_file()]
    if missing:
        raise SystemExit("Нет файлов метрик: " + ", ".join(missing))

    metrics = load_metrics(paths)
    notebook = build_notebook(metrics, args.title)

    out_path = args.out.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(
        json.dumps(notebook, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(f"Готово: {out_path}")
    print(f"Ячеек: {len(notebook['cells'])}")
    for path, data in metrics:
        summary = data.get("summary", {})
        print(
            f"  {model_title(path, data)}: MAE {fmt(summary.get('mae_percent'))}%, "
            f"Match {fmt(summary.get('match_percent'))}%, "
            f"{summary.get('n_valid')}/{summary.get('n_dishes')} валидных"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
