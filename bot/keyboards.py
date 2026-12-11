from vk_api.keyboard import VkKeyboard, VkKeyboardColor

from services.formatter import strip_link_markup

ITEMS_PER_PAGE = 5


def short_label(text, max_len=36):
    clean = strip_link_markup(text).strip()
    if len(clean) <= max_len:
        return clean
    return clean[: max_len - 1].rstrip() + "…"


def build_main_menu(is_admin=False, urgent_count=0):
    kb = VkKeyboard(one_time=False)
    deadline_label = f"🔥 Дедлайны ({urgent_count})" if urgent_count > 0 else "🔥 Дедлайны"

    kb.add_button("📚 Мои ДЗ", color=VkKeyboardColor.PRIMARY, payload={"action": "my_hw"})
    kb.add_button(
        deadline_label,
        color=VkKeyboardColor.NEGATIVE if urgent_count > 0 else VkKeyboardColor.PRIMARY,
        payload={"action": "deadlines"},
    )
    kb.add_line()
    kb.add_button("✅ Отметить сдачу", color=VkKeyboardColor.POSITIVE, payload={"action": "mark_menu"})
    kb.add_button("📎 Материалы", color=VkKeyboardColor.PRIMARY, payload={"action": "materials_menu"})
    kb.add_line()
    kb.add_button("⚙️ Настройки", color=VkKeyboardColor.SECONDARY, payload={"action": "settings"})
    kb.add_button("ℹ️ Помощь", color=VkKeyboardColor.SECONDARY, payload={"action": "help"})

    if is_admin:
        kb.add_line()
        kb.add_button("🛠 Админ-панель", color=VkKeyboardColor.POSITIVE, payload={"action": "admin_menu"})

    return kb.get_keyboard()


def build_subgroup_keyboard():
    kb = VkKeyboard(inline=True)
    kb.add_button("1-я подгруппа", color=VkKeyboardColor.PRIMARY, payload={"action": "set_subgroup", "subgroup": 1})
    kb.add_button("2-я подгруппа", color=VkKeyboardColor.PRIMARY, payload={"action": "set_subgroup", "subgroup": 2})
    return kb.get_keyboard()


def build_subjects_keyboard(subjects, action="filter_subject", include_all=True, all_label="📋 Все предметы", page=0):
    kb = VkKeyboard(inline=True)
    max_single_page = 8 if include_all else 10

    if len(subjects) <= max_single_page:
        page_subjects = subjects
        total_pages = 1
        current_page = 0
    else:
        per_page = 6
        total_pages = max(1, (len(subjects) + per_page - 1) // per_page)
        current_page = max(0, min(page, total_pages - 1))
        start = current_page * per_page
        page_subjects = subjects[start : start + per_page]

    for idx, subject in enumerate(page_subjects):
        if idx > 0 and idx % 2 == 0:
            kb.add_line()
        kb.add_button(
            short_label(subject.button_label(), max_len=28),
            color=VkKeyboardColor.SECONDARY,
            payload={"action": action, "subject_id": subject.id},
        )

    if include_all:
        if page_subjects:
            kb.add_line()
        kb.add_button(all_label, color=VkKeyboardColor.PRIMARY, payload={"action": action, "subject_id": 0})

    if total_pages > 1:
        kb.add_line()
        if current_page > 0:
            kb.add_button(
                "◀️ Назад",
                color=VkKeyboardColor.SECONDARY,
                payload={"action": "subjects_page", "target": action, "all": int(include_all), "page": current_page - 1},
            )
        if current_page < total_pages - 1:
            kb.add_button(
                "Вперёд ▶️",
                color=VkKeyboardColor.SECONDARY,
                payload={"action": "subjects_page", "target": action, "all": int(include_all), "page": current_page + 1},
            )

    return kb.get_keyboard()


def build_toggle_done_keyboard(items, page=0, subject_id=0):
    kb = VkKeyboard(inline=True)
    total_pages = max(1, (len(items) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)
    current_page = max(0, min(page, total_pages - 1))
    start = current_page * ITEMS_PER_PAGE
    page_items = items[start : start + ITEMS_PER_PAGE]

    for idx, hw in enumerate(page_items):
        if idx > 0:
            kb.add_line()
        prefix = "✅" if hw["is_done"] else "⏳"
        label = short_label(f"{prefix} #{hw['id']} {hw['title']}", max_len=36)
        kb.add_button(
            label,
            color=VkKeyboardColor.POSITIVE if hw["is_done"] else VkKeyboardColor.PRIMARY,
            payload={"action": "toggle_done", "assignment_id": hw["id"]},
        )

    if total_pages > 1:
        kb.add_line()
        if current_page > 0:
            kb.add_button(
                "◀️ Назад",
                color=VkKeyboardColor.SECONDARY,
                payload={"action": "mark_subject", "subject_id": subject_id, "page": current_page - 1},
            )
        if current_page < total_pages - 1:
            kb.add_button(
                "Вперёд ▶️",
                color=VkKeyboardColor.SECONDARY,
                payload={"action": "mark_subject", "subject_id": subject_id, "page": current_page + 1},
            )

    return kb.get_keyboard()


def build_settings_keyboard(notifications_enabled):
    kb = VkKeyboard(inline=True)
    kb.add_button("1-я подгруппа", color=VkKeyboardColor.PRIMARY, payload={"action": "set_subgroup", "subgroup": 1})
    kb.add_button("2-я подгруппа", color=VkKeyboardColor.PRIMARY, payload={"action": "set_subgroup", "subgroup": 2})
    kb.add_line()
    notif_text = "🔕 Выкл. напоминания" if notifications_enabled else "🔔 Вкл. напоминания"
    notif_color = VkKeyboardColor.NEGATIVE if notifications_enabled else VkKeyboardColor.POSITIVE
    kb.add_button(notif_text, color=notif_color, payload={"action": "toggle_notifications"})
    return kb.get_keyboard()


def build_admin_menu_keyboard():
    kb = VkKeyboard(inline=True)
    kb.add_button("➕ Добавить ДЗ", color=VkKeyboardColor.POSITIVE, payload={"action": "admin_add"})
    kb.add_button("✏️ Редактировать", color=VkKeyboardColor.PRIMARY, payload={"action": "admin_edit_list"})
    kb.add_line()
    kb.add_button("🗑 Удалить ДЗ", color=VkKeyboardColor.NEGATIVE, payload={"action": "admin_delete_list"})
    kb.add_button("📎 Материалы", color=VkKeyboardColor.PRIMARY, payload={"action": "admin_materials_list"})
    kb.add_line()
    kb.add_button("📚 Новый предмет", color=VkKeyboardColor.POSITIVE, payload={"action": "admin_add_subject"})
    kb.add_button("✖️ Удалить предмет", color=VkKeyboardColor.NEGATIVE, payload={"action": "admin_del_subject_list"})
    kb.add_line()
    kb.add_button("📊 Статистика", color=VkKeyboardColor.SECONDARY, payload={"action": "admin_stats"})
    kb.add_button("📣 Объявление", color=VkKeyboardColor.SECONDARY, payload={"action": "admin_broadcast"})
    return kb.get_keyboard()


def build_subject_category_keyboard():
    kb = VkKeyboard(inline=True)
    kb.add_button("🖨 ИРНИТУ", color=VkKeyboardColor.PRIMARY, payload={"action": "admin_new_subject_cat", "category": "ИРНИТУ"})
    kb.add_button("🌐 МФТИ", color=VkKeyboardColor.PRIMARY, payload={"action": "admin_new_subject_cat", "category": "МФТИ"})
    kb.add_line()
    kb.add_button("❌ Отмена", color=VkKeyboardColor.NEGATIVE, payload={"action": "cancel"})
    return kb.get_keyboard()


def build_assignment_subgroup_keyboard(action="admin_set_hw_subgroup"):
    kb = VkKeyboard(inline=True)
    kb.add_button("👥 Вся группа", color=VkKeyboardColor.POSITIVE, payload={"action": action, "subgroup": 0})
    kb.add_line()
    kb.add_button("1-я подгруппа", color=VkKeyboardColor.PRIMARY, payload={"action": action, "subgroup": 1})
    kb.add_button("2-я подгруппа", color=VkKeyboardColor.PRIMARY, payload={"action": action, "subgroup": 2})
    return kb.get_keyboard()


def build_admin_assignments_keyboard(assignments, action, page_action, page=0, subject_id=0):
    kb = VkKeyboard(inline=True)
    total_pages = max(1, (len(assignments) + ITEMS_PER_PAGE - 1) // ITEMS_PER_PAGE)
    current_page = max(0, min(page, total_pages - 1))
    start = current_page * ITEMS_PER_PAGE
    page_items = assignments[start : start + ITEMS_PER_PAGE]

    for idx, hw in enumerate(page_items):
        if idx > 0:
            kb.add_line()
        label = short_label(f"#{hw['id']} {hw['title']}", max_len=36)
        kb.add_button(label, color=VkKeyboardColor.SECONDARY, payload={"action": action, "assignment_id": hw["id"]})

    if total_pages > 1:
        kb.add_line()
        if current_page > 0:
            kb.add_button(
                "◀️ Назад",
                color=VkKeyboardColor.SECONDARY,
                payload={"action": page_action, "subject_id": subject_id, "page": current_page - 1},
            )
        if current_page < total_pages - 1:
            kb.add_button(
                "Вперёд ▶️",
                color=VkKeyboardColor.SECONDARY,
                payload={"action": page_action, "subject_id": subject_id, "page": current_page + 1},
            )

    return kb.get_keyboard()


def build_edit_field_keyboard(assignment_id):
    kb = VkKeyboard(inline=True)
    kb.add_button("📌 Название", color=VkKeyboardColor.PRIMARY, payload={"action": "admin_edit_field", "assignment_id": assignment_id, "field": "title"})
    kb.add_button("📝 Описание", color=VkKeyboardColor.PRIMARY, payload={"action": "admin_edit_field", "assignment_id": assignment_id, "field": "description"})
    kb.add_line()
    kb.add_button("⏰ Дедлайн", color=VkKeyboardColor.PRIMARY, payload={"action": "admin_edit_field", "assignment_id": assignment_id, "field": "deadline"})
    kb.add_button("👥 Подгруппа", color=VkKeyboardColor.SECONDARY, payload={"action": "admin_edit_field", "assignment_id": assignment_id, "field": "subgroup"})
    return kb.get_keyboard()


def build_confirm_delete_keyboard(assignment_id):
    kb = VkKeyboard(inline=True)
    kb.add_button("🗑 Да, удалить", color=VkKeyboardColor.NEGATIVE, payload={"action": "admin_delete_confirm", "assignment_id": assignment_id})
    kb.add_button("❌ Отмена", color=VkKeyboardColor.SECONDARY, payload={"action": "cancel"})
    return kb.get_keyboard()


def build_confirm_delete_subject_keyboard(subject_id):
    kb = VkKeyboard(inline=True)
    kb.add_button("🗑 Да, удалить", color=VkKeyboardColor.NEGATIVE, payload={"action": "admin_del_subject_confirm", "subject_id": subject_id})
    kb.add_button("❌ Отмена", color=VkKeyboardColor.SECONDARY, payload={"action": "cancel"})
    return kb.get_keyboard()


def build_deadline_input_keyboard():
    kb = VkKeyboard(inline=True)
    kb.add_button("⏭ Без дедлайна", color=VkKeyboardColor.SECONDARY, payload={"action": "no_deadline"})
    kb.add_button("❌ Отмена", color=VkKeyboardColor.NEGATIVE, payload={"action": "cancel"})
    return kb.get_keyboard()


def build_cancel_keyboard():
    kb = VkKeyboard(inline=True)
    kb.add_button("❌ Отмена", color=VkKeyboardColor.NEGATIVE, payload={"action": "cancel"})
    return kb.get_keyboard()
