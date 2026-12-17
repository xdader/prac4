"""ПР № 4 (Вариант А): Расчёт статистик энергоаудита, выборки на set и акт report.txt."""
from pathlib import Path
from typing import Any

from loader import FLOOR_ID, KNOWN_ROOMS, N, load_meters

Record = dict[str, Any]

# Нормативы потребления этажа по формулам Раздела 4.1 (авторасчёт от N из loader.py)
POWER_MAX: float = 6.0 + 0.5 * (N % 8)
WATER_MAX: float = 40.0 + 5.0 * (N % 6)
TEMP_MIN: float = 18.0
TEMP_MAX: float = 25.0 + float(N % 4)


def median(values: list[float]) -> float:
    """Медиана числового ряда без изменения исходного списка."""
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2 == 1:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2


def find_violations(records: list[Record]) -> list[Record]:
    """Проверяет каждую запись по нормативам света, воды и температуры."""
    violations: list[Record] = []
    for rec in records:
        if rec["power_kwh"] > POWER_MAX:
            violations.append({**rec, "type": "СВЕТ_ПЕРЕРАСХОД", "val": rec["power_kwh"]})
        if rec["water_l"] > WATER_MAX:
            violations.append({**rec, "type": "ВОДА_ПРОТЕЧКА", "val": rec["water_l"]})
        if not (TEMP_MIN <= rec["temp_c"] <= TEMP_MAX):
            violations.append({**rec, "type": "ТЕМП_НАРУШЕНИЕ", "val": rec["temp_c"]})
    return violations


def build_report(records: list[Record], err_count: int, violations: list[Record]) -> str:
    """Формирует итоговый акт энергоаудита для коменданта корпуса."""
    by_room: dict[str, list[Record]] = {}
    for rec in records:
        by_room.setdefault(rec["room_id"], []).append(rec)
    lines: list[str] = [
        "=" * 68,
        f"АКТ ЭНЕРГОАУДИТА КОРПУСА № 12 · ЭТАЖ {FLOOR_ID} (Вариант А, N={N})",
        "=" * 68,
        f"1. ЗАГРУЗКА CSV: принято {len(records)} строк | отсеяно в errors.log: {err_count}",
        "",
        "2. СВОДКА ПО АУДИТОРИЯМ (Свет ср/медиана, Сумма воды, Мин..Макс T):",
    ]
    for room in sorted(by_room):
        recs = by_room[room]
        pwr = [r["power_kwh"] for r in recs]
        wtr = [r["water_l"] for r in recs]
        tmp = [r["temp_c"] for r in recs]
        lines.append(
            f"    Ауд. {room}: свет {sum(pwr)/len(pwr):.2f} / мед. {median(pwr):.2f} кВт*ч | "
            f"вода {sum(wtr):.0f} л | T {min(tmp):.1f}..{max(tmp):.1f} °C"
        )
    # Рейтинг проблемных аудиторий (сортировка по убыванию числа нарушений)
    counts: dict[str, int] = {}
    for v in violations:
        counts[v["room_id"]] = counts.get(v["room_id"], 0) + 1
    ranking = sorted(counts.items(), key=lambda pair: pair[1], reverse=True)
    lines.append(f"\n3. РЕЙТИНГ НАРУШЕНИЙ (всего зафиксировано: {len(violations)} случаев):")
    for idx, (room, cnt) in enumerate(ranking, start=1):
        types = sorted({v["type"] for v in violations if v["room_id"] == room})
        lines.append(f"    {idx}. Ауд. {room} — {cnt} ч ({', '.join(types)})")
    # Выборки на множествах set
    pwr_rooms = {v["room_id"] for v in violations if v["type"] == "СВЕТ_ПЕРЕРАСХОД"}
    tmp_rooms = {v["room_id"] for v in violations if v["type"] == "ТЕМП_НАРУШЕНИЕ"}
    all_bad = set(counts)
    lines += [
        "",
        "4. ВЫБОРКИ НА МНОЖЕСТВАХ (set):",
        f"    Перерасход света И нарушение температуры: {sorted(pwr_rooms & tmp_rooms) or 'нет'}",
        f"    Образцовые аудитории без нарушений:       "
        f"{sorted(KNOWN_ROOMS - all_bad) or 'нет'}",
        "=" * 68,
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    # Быстрая самопроверка функции медианы
    sample = [5.0, 1.0, 3.0]
    assert median(sample) == 3.0 and sample == [5.0, 1.0, 3.0]
    assert median([4.0, 1.0, 3.0, 2.0]) == 2.5

    clean_records, bad_rows = load_meters("meters.csv")
    found_violations = find_violations(clean_records)
    report_text = build_report(clean_records, len(bad_rows), found_violations)
    Path("report.txt").write_text(report_text, encoding="utf-8")
    print(report_text)
    print("[OK] Акт энергоаудита сохранён в файл report.txt!")
