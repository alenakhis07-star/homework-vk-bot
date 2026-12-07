import re
from datetime import datetime

DATE_FORMATS = (
    "%d.%m.%Y %H:%M",
    "%d.%m.%Y",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
)

LINK_PATTERN = re.compile(r"\[([^\]]+)\]\((https?://[^\s)]+)\)")


def utf16_len(text):
    # В ВК эмодзи считаются за 2 символа (UTF-16), а обычные буквы — за 1
    total = 0
    for ch in text:
        total += 2 if ord(ch) > 0xFFFF else 1
    return total


def utf16_bounds(text, start_unit, length_units):
    end_unit = start_unit + length_units
    pos = 0
    py_start = len(text)
    py_end = len(text)
    started = False

    for idx, ch in enumerate(text):
        if not started and pos >= start_unit:
            py_start = idx
            started = True
        if pos >= end_unit:
            py_end = idx
            break
        pos += 2 if ord(ch) > 0xFFFF else 1

    return py_start, py_end


def apply_vk_format_links(text, format_data):
    if not text or not isinstance(format_data, dict):
        return text

    items = format_data.get("items") or []
    url_items = [it for it in items if it.get("type") == "url" and it.get("url")]
    if not url_items:
        return text

    url_items.sort(key=lambda it: int(it.get("offset", 0)), reverse=True)
    result = text

    for item in url_items:
        offset = max(0, int(item.get("offset", 0)))
        length = max(0, int(item.get("length", 0)))
        start, end = utf16_bounds(result, offset, length)
        if start >= end:
            continue

        label = result[start:end]
        url = str(item["url"]).strip()
        replacement = url if label.strip() == url else f"[{label}]({url})"
        result = result[:start] + replacement + result[end:]

    return result


def prepare_vk_message(text):
    if not text or "[" not in text:
        return text, None

    parts = []
    items = []
    last_end = 0
    offset = 0

    for match in LINK_PATTERN.finditer(text):
        chunk = text[last_end : match.start()]
        parts.append(chunk)
        offset += utf16_len(chunk)

        label = match.group(1)
        url = match.group(2)
        label_len = utf16_len(label)

        parts.append(label)
        items.append({"type": "url", "offset": offset, "length": label_len, "url": url})
        offset += label_len
        last_end = match.end()

    if not items:
        return text, None

    parts.append(text[last_end:])
    return "".join(parts), {"version": 1, "items": items}


def strip_link_markup(text):
    if not text:
        return ""
    return LINK_PATTERN.sub(r"\1", text)


def format_links_as_plain(text):
    if not text:
        return ""
    return LINK_PATTERN.sub(r"\1 (\2)", text)


def parse_deadline(raw_text):
    clean = raw_text.strip()
    for fmt in DATE_FORMATS:
        try:
            parsed = datetime.strptime(clean, fmt)
            if fmt in ("%d.%m.%Y", "%Y-%m-%d"):
                parsed = parsed.replace(hour=23, minute=59)
            return parsed
        except ValueError:
            continue
    return None


def format_time_left(deadline, now=None):
    current_time = now or datetime.now()
    total_minutes = int((deadline - current_time).total_seconds() // 60)

    if total_minutes < 0:
        overdue_hours = abs(total_minutes) // 60
        if overdue_hours >= 24:
            return f"просрочено на {overdue_hours // 24} дн."
        return f"просрочено на {max(1, overdue_hours)} ч"

    days = total_minutes // (24 * 60)
    hours = (total_minutes % (24 * 60)) // 60
    minutes = total_minutes % 60

    if days > 0:
        return f"осталось {days} дн. {hours} ч"
    if hours > 0:
        return f"осталось {hours} ч {minutes} мин"
    return f"осталось {max(1, minutes)} мин"


def format_assignment_line(hw, now=None, day_status=None):
    status_icon = "✅ Сдано" if hw["is_done"] else "⏳ В работе"
    lines = [
        f"#{hw['id']} | {hw['subject_name']} ({hw['subgroup_label']})",
        f"📌 {hw['title']}",
    ]
    if hw["description"]:
        lines.append(f"📝 {hw['description']}")

    if hw["deadline"] is not None:
        deadline_str = hw["deadline"].strftime("%d.%m.%Y %H:%M")
        time_left = format_time_left(hw["deadline"], now=now)
        deadline_line = f"⏰ Дедлайн: {deadline_str} ({time_left})"
        if day_status:
            deadline_line += f" · {day_status}"
        lines.append(deadline_line)
    else:
        lines.append("⏰ Дедлайн: не указан")

    lines.append(f"Статус: {status_icon}")
    return "\n".join(lines)


def format_assignments_list(items, header, now=None, day_statuses=None, materials=None, group_by_category=False):
    blocks = [header]
    statuses = day_statuses or {}

    if not items:
        blocks.append("Заданий пока нет 🎉")
    elif group_by_category:
        irnitu = [hw for hw in items if hw.get("subject_category") != "МФТИ"]
        mipt = [hw for hw in items if hw.get("subject_category") == "МФТИ"]
        if irnitu:
            blocks.append("🖨 ДЗ ИРНИТУ")
            for hw in irnitu:
                blocks.append(format_assignment_line(hw, now=now, day_status=statuses.get(hw["id"])))
        if mipt:
            blocks.append("🌐 ДЗ МФТИ")
            for hw in mipt:
                blocks.append(format_assignment_line(hw, now=now, day_status=statuses.get(hw["id"])))
    else:
        for hw in items:
            blocks.append(format_assignment_line(hw, now=now, day_status=statuses.get(hw["id"])))

    if materials:
        blocks.append(f"📎 Материалы по предмету:\n{materials}")

    return "\n\n".join(blocks)


def format_subject_materials(subject):
    header = f"📎 Материалы — {subject.button_label()} ({subject.category})"
    if not subject.materials:
        return f"{header}\n\nМатериалы пока не добавлены."
    return f"{header}\n\n{subject.materials}"


def format_all_materials(subjects):
    blocks = ["📎 Полезные материалы и ссылки по предметам"]
    irnitu = [s for s in subjects if s.category != "МФТИ" and s.materials]
    mipt = [s for s in subjects if s.category == "МФТИ" and s.materials]

    if irnitu:
        blocks.append("🖨 ИРНИТУ")
        for s in irnitu:
            blocks.append(f"[{s.button_label()}]\n{s.materials}")

    if mipt:
        blocks.append("🌐 МФТИ")
        for s in mipt:
            blocks.append(f"[{s.button_label()}]\n{s.materials}")

    if len(blocks) == 1:
        blocks.append("Материалы пока не добавлены.")

    return "\n\n".join(blocks)


def format_group_stats(stats):
    return (
        "📊 Статистика бота группы:\n\n"
        f"👥 Всего студентов: {stats['total_users']}\n"
        f"  • 1-я подгруппа: {stats['subgroup_1']}\n"
        f"  • 2-я подгруппа: {stats['subgroup_2']}\n"
        f"🔔 Уведомления включены: {stats['notifications_on']}\n\n"
        f"📚 Всего ДЗ в базе: {stats['total_assignments']} "
        f"(актуальных: {stats['active_assignments']})\n"
        f"  • Общих: {stats['shared_assignments']}\n"
        f"  • По подгруппам: {stats['subgroup_assignments']}\n"
        f"✅ Отметок о выполнении: {stats['done_marks']}"
    )
