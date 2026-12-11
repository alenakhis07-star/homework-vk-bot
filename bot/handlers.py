import json

from bot.keyboards import (
    build_admin_assignments_keyboard,
    build_admin_menu_keyboard,
    build_assignment_subgroup_keyboard,
    build_cancel_keyboard,
    build_confirm_delete_keyboard,
    build_confirm_delete_subject_keyboard,
    build_deadline_input_keyboard,
    build_edit_field_keyboard,
    build_main_menu,
    build_settings_keyboard,
    build_subgroup_keyboard,
    build_subject_category_keyboard,
    build_subjects_keyboard,
    build_toggle_done_keyboard,
)
from services.external_api import get_day_status
from services.formatter import (
    format_all_materials,
    format_assignments_list,
    format_group_stats,
    format_subject_materials,
    parse_deadline,
)


class BotRouter:
    def __init__(self, repo):
        self.repo = repo
        self.sessions = {}

    def _set_state(self, vk_id, step, data=None):
        self.sessions[vk_id] = {"step": step, "data": dict(data) if data else {}}

    def _parse_payload(self, raw_payload):
        if not raw_payload:
            return {}
        try:
            data = json.loads(raw_payload)
            return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, TypeError):
            return {}

    def _main_kb(self, user):
        urgent = self.repo.get_urgent_assignments_for_user(user)
        return build_main_menu(is_admin=user.is_admin(), urgent_count=len(urgent))

    def handle_message(self, vk_id, text, payload=None, full_name="Студент"):
        user = self.repo.get_or_create_user(vk_id=vk_id, full_name=full_name)
        clean_text = (text or "").strip()
        cmd = clean_text.lower()
        data = self._parse_payload(payload)
        action = str(data.get("action", ""))

        if action == "cancel" or cmd in ("отмена", "❌ отмена"):
            self.sessions.pop(vk_id, None)
            return "Действие отменено. Вы в главном меню.", self._main_kb(user), []

        if action == "help" or cmd in ("помощь", "ℹ️ помощь", "/help"):
            return self._handle_help(user)

        if cmd in ("начать", "старт", "/start", "меню"):
            self.sessions.pop(vk_id, None)
            return self._handle_start(user)

        if action == "set_subgroup":
            return self._handle_set_subgroup(user, int(data.get("subgroup", 0)))

        if action == "subjects_page":
            return self._handle_subjects_page(user, data)

        state = self.sessions.get(vk_id)
        if state is not None:
            return self._handle_dialog_step(user, state, clean_text, action, data)

        if user.subgroup is None and not user.is_admin():
            return (
                "Сначала выберите вашу подгруппу, чтобы видеть только свои ДЗ:",
                build_subgroup_keyboard(),
                [],
            )

        if action == "my_hw" or cmd in ("📚 мои дз", "мои дз", "дз"):
            return self._handle_my_hw_menu(user)

        if action == "filter_subject":
            subject_id = int(data.get("subject_id", 0))
            return self._handle_show_assignments(user, subject_id or None)

        if action == "deadlines" or cmd.startswith("🔥 дедлайны") or cmd == "дедлайны":
            return self._handle_deadlines(user)

        if action == "mark_menu" or cmd in ("✅ отметить сдачу", "отметить сдачу", "сдача"):
            return self._handle_mark_menu(user)

        if action == "mark_subject":
            subject_id = int(data.get("subject_id", 0))
            page = int(data.get("page", 0))
            return self._handle_mark_subject(user, subject_id or None, page=page)

        if action == "toggle_done":
            return self._handle_toggle_done(user, int(data.get("assignment_id", 0)))

        if action == "materials_menu" or cmd in ("📎 материалы", "материалы", "ссылки"):
            return self._handle_materials_menu(user)

        if action == "show_materials":
            subject_id = int(data.get("subject_id", 0))
            return self._handle_show_materials(user, subject_id or None)

        if action == "settings" or cmd in ("⚙️ настройки", "настройки", "подгруппа"):
            return self._handle_settings(user)

        if action == "toggle_notifications":
            return self._handle_toggle_notifications(user)

        if action.startswith("admin_") or cmd in ("🛠 админ-панель", "админ-панель", "админ"):
            return self._handle_admin_action(user, action or "admin_menu", data)

        return (
            "Неизвестная команда. Используйте кнопки меню или напишите «Помощь».",
            self._main_kb(user),
            [],
        )

    def _handle_start(self, user):
        if user.subgroup is None:
            role_note = " (роль: Староста / Админ)" if user.is_admin() else ""
            text = (
                f"Привет, {user.full_name}!{role_note}\n\n"
                "Я бот для учёта и распределения домашних заданий группы.\n"
                "Выберите вашу подгруппу, чтобы видеть только актуальные ДЗ:"
            )
            return text, build_subgroup_keyboard(), []

        urgent = self.repo.get_urgent_assignments_for_user(user)
        text = (
            f"С возвращением, {user.full_name}!\n"
            f"Ваша подгруппа: {user.subgroup} | Горящих дедлайнов (72 ч): {len(urgent)}.\n"
            "Выберите раздел в меню ниже:"
        )
        return text, self._main_kb(user), []

    def _handle_help(self, user):
        lines = [
            "ℹ️ Справка по командам бота:",
            "• 📚 Мои ДЗ — задания вашей подгруппы по блокам ИРНИТУ и МФТИ",
            "• 🔥 Дедлайны — ближайшие невыполненные ДЗ и календарь РФ (isdayoff.ru)",
            "• ✅ Отметить сдачу — отметить выполненную работу по предмету",
            "• 📎 Материалы — постоянные ссылки предмета (репозитории, записи, ведомости)",
            "• ⚙️ Настройки — смена подгруппы и включение/выключение уведомлений",
            "• ❌ Отмена — выход из текущего ввода",
        ]
        if user.is_admin():
            lines.append("• 🛠 Админ-панель — управление ДЗ, предметами, материалами и рассылкой")
        return "\n".join(lines), self._main_kb(user), []

    def _handle_set_subgroup(self, user, subgroup):
        if subgroup not in (1, 2):
            return "Пожалуйста, выберите 1-ю или 2-ю подгруппу.", build_subgroup_keyboard(), []
        updated = self.repo.set_user_subgroup(user.vk_id, subgroup)
        text = (
            f"✅ Подгруппа {subgroup} сохранена!\n"
            "Теперь в разделе «📚 Мои ДЗ» показаны только общие задания и задания вашей подгруппы."
        )
        return text, self._main_kb(updated), []

    def _handle_my_hw_menu(self, user):
        subjects = self.repo.list_subjects()
        return (
            f"📚 Выберите дисциплину (подгруппа {user.subgroup}):",
            build_subjects_keyboard(subjects, action="filter_subject", include_all=True),
            [],
        )

    def _handle_subjects_page(self, user, data):
        target = str(data.get("target", "filter_subject"))
        if target.startswith("admin_") and not user.is_admin():
            return "⛔ Доступ запрещён.", self._main_kb(user), []
        include_all = bool(int(data.get("all", 1)))
        page = int(data.get("page", 0))
        all_labels = {
            "filter_subject": "📋 Все предметы",
            "mark_subject": "📋 Все задания",
            "show_materials": "📋 Все материалы",
            "admin_edit_subject": "📋 Все задания",
            "admin_delete_subject": "📋 Все задания",
        }
        subjects = self.repo.list_subjects()
        return (
            f"Выберите дисциплину (страница {page + 1}):",
            build_subjects_keyboard(
                subjects,
                action=target,
                include_all=include_all,
                all_label=all_labels.get(target, "📋 Все предметы"),
                page=page,
            ),
            [],
        )

    def _handle_show_assignments(self, user, subject_id):
        items = self.repo.get_assignments_for_user(user, subject_id=subject_id)
        materials = None
        if subject_id is not None:
            subj = self.repo.get_subject_by_id(subject_id)
            title = subj.button_label() if subj else "Предмет"
            header = f"📚 Домашние задания — {title} (подгруппа {user.subgroup}):"
            materials = subj.materials if subj else None
        else:
            header = f"📚 Все ваши домашние задания (подгруппа {user.subgroup}):"

        day_statuses = {}
        for hw in items[:6]:
            if hw["deadline"] is not None:
                day_statuses[hw["id"]] = get_day_status(hw["deadline"].date())

        text = format_assignments_list(
            items,
            header=header,
            day_statuses=day_statuses,
            materials=materials,
            group_by_category=(subject_id is None),
        )
        return text, self._main_kb(user), []

    def _handle_deadlines(self, user):
        items = self.repo.get_assignments_for_user(user, only_active=True)
        pending = [hw for hw in items if not hw["is_done"]]
        urgent = self.repo.get_urgent_assignments_for_user(user)

        header = (
            f"🔥 Актуальные невыполненные дедлайны (подгруппа {user.subgroup})\n"
            f"Всего в работе: {len(pending)} | Горящих (<72 ч): {len(urgent)}"
        )
        day_statuses = {}
        for hw in pending[:6]:
            if hw["deadline"] is not None:
                day_statuses[hw["id"]] = get_day_status(hw["deadline"].date())

        text = format_assignments_list(pending, header=header, day_statuses=day_statuses)
        return text, self._main_kb(user), []

    def _handle_mark_menu(self, user):
        subjects = self.repo.list_subjects()
        return (
            "✅ Выберите предмет, чтобы отметить выполненное ДЗ:",
            build_subjects_keyboard(subjects, action="mark_subject", include_all=True, all_label="📋 Все задания"),
            [],
        )

    def _handle_mark_subject(self, user, subject_id, page=0):
        items = self.repo.get_assignments_for_user(user, subject_id=subject_id)
        if not items:
            return "По этому выбору пока нет заданий.", self._main_kb(user), []
        return (
            "Нажмите на задание, чтобы переключить статус (✅ Сдано / ⏳ В работе):",
            build_toggle_done_keyboard(items, page=page, subject_id=subject_id or 0),
            [],
        )

    def _handle_materials_menu(self, user):
        subjects = self.repo.list_subjects()
        return (
            "📎 Выберите предмет, чтобы открыть полезные ссылки и материалы:",
            build_subjects_keyboard(subjects, action="show_materials", include_all=True, all_label="📋 Все материалы"),
            [],
        )

    def _handle_show_materials(self, user, subject_id):
        if subject_id is not None:
            subj = self.repo.get_subject_by_id(subject_id)
            if subj is None:
                return "Предмет не найден.", self._main_kb(user), []
            return format_subject_materials(subj), self._main_kb(user), []
        return format_all_materials(self.repo.list_subjects()), self._main_kb(user), []

    def _handle_toggle_done(self, user, assignment_id):
        new_status = self.repo.toggle_submission(user.id, assignment_id)
        if new_status is None:
            return "Задание не найдено или уже удалено.", self._main_kb(user), []
        hw = self.repo.get_assignment_by_id(assignment_id)
        title = hw["title"] if hw else f"#{assignment_id}"
        status_text = "✅ отмечено как сданное" if new_status else "⏳ возвращено в работу"
        return f"Задание «{title}» {status_text}.", self._main_kb(user), []

    def _handle_settings(self, user):
        notif_str = "включены 🔔" if user.notifications_enabled else "выключены 🔕"
        sub_str = str(user.subgroup) if user.subgroup is not None else "не выбрана"
        text = (
            f"⚙️ Ваши настройки:\n"
            f"• Подгруппа: {sub_str}\n"
            f"• Автоматические напоминания: {notif_str}\n\n"
            "Выберите действие ниже:"
        )
        return text, build_settings_keyboard(user.notifications_enabled), []

    def _handle_toggle_notifications(self, user):
        enabled = self.repo.toggle_user_notifications(user.vk_id)
        state_msg = "включены 🔔" if enabled else "выключены 🔕"
        return f"Напоминания о дедлайнах {state_msg}.", self._main_kb(user), []

    def _handle_admin_action(self, user, action, data):
        if not user.is_admin():
            return (
                "⛔ Доступ запрещён: добавлять и редактировать ДЗ может только староста (админ).",
                self._main_kb(user),
                [],
            )

        if action == "admin_menu":
            return "🛠 Админ-панель старосты. Выберите действие:", build_admin_menu_keyboard(), []

        if action == "admin_stats":
            return format_group_stats(self.repo.get_group_stats()), self._main_kb(user), []

        if action == "admin_add":
            subjects = self.repo.list_subjects()
            self._set_state(user.vk_id, "admin_add_subject")
            return (
                "➕ Шаг 1/5: Выберите дисциплину для нового ДЗ:",
                build_subjects_keyboard(subjects, action="admin_pick_subject", include_all=False),
                [],
            )

        if action == "admin_edit_list":
            subjects = self.repo.list_subjects()
            return (
                "✏️ Выберите предмет для редактирования ДЗ:",
                build_subjects_keyboard(subjects, action="admin_edit_subject", include_all=True, all_label="📋 Все задания"),
                [],
            )

        if action == "admin_edit_subject":
            subject_id = int(data.get("subject_id", 0))
            page = int(data.get("page", 0))
            assignments = self.repo.list_all_assignments(subject_id=subject_id or None)
            if not assignments:
                return "Заданий для редактирования пока нет.", self._main_kb(user), []
            return (
                "✏️ Выберите задание для редактирования:",
                build_admin_assignments_keyboard(assignments, "admin_edit_pick", "admin_edit_subject", page=page, subject_id=subject_id),
                [],
            )

        if action == "admin_edit_pick":
            hw = self.repo.get_assignment_by_id(int(data.get("assignment_id", 0)))
            if hw is None:
                return "Задание не найдено.", self._main_kb(user), []
            return (
                f"✏️ Редактирование #{hw['id']}: {hw['title']}\nЧто нужно изменить?",
                build_edit_field_keyboard(hw["id"]),
                [],
            )

        if action == "admin_edit_field":
            hw_id = int(data.get("assignment_id", 0))
            field_name = str(data.get("field", ""))
            if field_name == "subgroup":
                self._set_state(user.vk_id, "admin_edit_subgroup", {"assignment_id": hw_id})
                return (
                    "Выберите новую целевую подгруппу для задания:",
                    build_assignment_subgroup_keyboard(action="admin_apply_edit_subgroup"),
                    [],
                )
            prompts = {
                "title": "Введите новое название задания:",
                "description": "Введите новое описание задания (или «-», чтобы очистить):",
                "deadline": "Введите новый дедлайн (ДД.ММ.ГГГГ ЧЧ:ММ) или нажмите «Без дедлайна»:",
            }
            if field_name not in prompts:
                return "Неизвестное поле редактирования.", self._main_kb(user), []
            self._set_state(user.vk_id, "admin_edit_value", {"assignment_id": hw_id, "field": field_name})
            kb = build_deadline_input_keyboard() if field_name == "deadline" else build_cancel_keyboard()
            return prompts[field_name], kb, []

        if action == "admin_delete_list":
            subjects = self.repo.list_subjects()
            return (
                "🗑 Выберите предмет для удаления ДЗ:",
                build_subjects_keyboard(subjects, action="admin_delete_subject", include_all=True, all_label="📋 Все задания"),
                [],
            )

        if action == "admin_delete_subject":
            subject_id = int(data.get("subject_id", 0))
            page = int(data.get("page", 0))
            assignments = self.repo.list_all_assignments(subject_id=subject_id or None)
            if not assignments:
                return "Заданий для удаления пока нет.", self._main_kb(user), []
            return (
                "🗑 Выберите задание для удаления:",
                build_admin_assignments_keyboard(assignments, "admin_delete_pick", "admin_delete_subject", page=page, subject_id=subject_id),
                [],
            )

        if action == "admin_delete_pick":
            hw = self.repo.get_assignment_by_id(int(data.get("assignment_id", 0)))
            if hw is None:
                return "Задание не найдено.", self._main_kb(user), []
            return (
                f"Вы уверены, что хотите удалить задание #{hw['id']} «{hw['title']}»?",
                build_confirm_delete_keyboard(hw["id"]),
                [],
            )

        if action == "admin_delete_confirm":
            hw_id = int(data.get("assignment_id", 0))
            deleted = self.repo.delete_assignment(hw_id)
            msg = f"🗑 Задание #{hw_id} удалено." if deleted else "Задание не найдено."
            return msg, self._main_kb(user), []

        if action == "admin_materials_list":
            subjects = self.repo.list_subjects()
            return (
                "📎 Выберите предмет, чтобы обновить его материалы и ссылки:",
                build_subjects_keyboard(subjects, action="admin_materials_pick", include_all=False),
                [],
            )

        if action == "admin_materials_pick":
            subj = self.repo.get_subject_by_id(int(data.get("subject_id", 0)))
            if subj is None:
                return "Предмет не найден.", self._main_kb(user), []
            current = subj.materials or "пока не заполнены"
            self._set_state(user.vk_id, "admin_edit_materials", {"subject_id": subj.id})
            return (
                f"📎 Материалы предмета {subj.button_label()}\n\nСейчас:\n{current}\n\n"
                "Отправьте новый текст материалов (можно со ссылками ВК) или «-», чтобы очистить:",
                build_cancel_keyboard(),
                [],
            )

        if action == "admin_add_subject":
            self._set_state(user.vk_id, "admin_new_subject_name")
            return (
                "📚 Шаг 1/3: Введите название нового предмета (например: 📐 МатАнализ):",
                build_cancel_keyboard(),
                [],
            )

        if action == "admin_del_subject_list":
            subjects = self.repo.list_subjects()
            if not subjects:
                return "В базе нет предметов для удаления.", self._main_kb(user), []
            return (
                "✖️ Выберите предмет для удаления (его ДЗ тоже будут удалены):",
                build_subjects_keyboard(subjects, action="admin_del_subject_pick", include_all=False),
                [],
            )

        if action == "admin_del_subject_pick":
            subj = self.repo.get_subject_by_id(int(data.get("subject_id", 0)))
            if subj is None:
                return "Предмет не найден.", self._main_kb(user), []
            return (
                f"Удалить предмет «{subj.button_label()}» и все связанные с ним ДЗ?",
                build_confirm_delete_subject_keyboard(subj.id),
                [],
            )

        if action == "admin_del_subject_confirm":
            subj_id = int(data.get("subject_id", 0))
            deleted = self.repo.delete_subject(subj_id)
            msg = "🗑 Предмет и его задания удалены." if deleted else "Предмет не найден."
            return msg, self._main_kb(user), []

        if action == "admin_broadcast":
            self._set_state(user.vk_id, "admin_broadcast_text")
            return (
                "📣 Введите текст объявления для всех студентов группы (или нажмите «Отмена»):",
                build_cancel_keyboard(),
                [],
            )

        return "Неизвестное действие админ-панели.", build_admin_menu_keyboard(), []

    def _handle_dialog_step(self, user, state, text, action, data):
        step = state["step"]
        saved = state["data"]

        if step == "admin_add_subject":
            if action != "admin_pick_subject":
                subjects = self.repo.list_subjects()
                return (
                    "Нажмите кнопку с нужной дисциплиной (или «Отмена»):",
                    build_subjects_keyboard(subjects, action="admin_pick_subject", include_all=False),
                    [],
                )
            subj = self.repo.get_subject_by_id(int(data.get("subject_id", 0)))
            if subj is None:
                return "Дисциплина не найдена. Попробуйте снова.", build_cancel_keyboard(), []
            self._set_state(user.vk_id, "admin_add_title", {"subject_id": subj.id})
            return (
                f"Дисциплина: {subj.button_label()}\n➕ Шаг 2/5: Введите название задания:",
                build_cancel_keyboard(),
                [],
            )

        if step == "admin_add_title":
            if not text:
                return "Название не может быть пустым. Введите название:", build_cancel_keyboard(), []
            saved["title"] = text
            self._set_state(user.vk_id, "admin_add_description", saved)
            return (
                "➕ Шаг 3/5: Введите описание / требования (или «-», чтобы пропустить):",
                build_cancel_keyboard(),
                [],
            )

        if step == "admin_add_description":
            saved["description"] = "" if text == "-" else text
            self._set_state(user.vk_id, "admin_add_subgroup", saved)
            return (
                "➕ Шаг 4/5: Для какой подгруппы это задание?",
                build_assignment_subgroup_keyboard(action="admin_set_hw_subgroup"),
                [],
            )

        if step == "admin_add_subgroup":
            if action != "admin_set_hw_subgroup":
                return (
                    "Выберите подгруппу кнопкой ниже:",
                    build_assignment_subgroup_keyboard(action="admin_set_hw_subgroup"),
                    [],
                )
            raw_sub = int(data.get("subgroup", 0))
            saved["subgroup"] = None if raw_sub == 0 else raw_sub
            self._set_state(user.vk_id, "admin_add_deadline", saved)
            return (
                "➕ Шаг 5/5: Введите дедлайн (ДД.ММ.ГГГГ ЧЧ:ММ или ДД.ММ.ГГГГ),\n"
                "либо нажмите «⏭ Без дедлайна» (или напишите «-»):",
                build_deadline_input_keyboard(),
                [],
            )

        if step == "admin_add_deadline":
            if action == "no_deadline" or text.lower() in ("-", "нет", "без дедлайна"):
                deadline = None
            else:
                deadline = parse_deadline(text)
                if deadline is None:
                    return (
                        "❌ Неверный формат даты. Введите, например: 20.12.2026 23:59 или нажмите «⏭ Без дедлайна».",
                        build_deadline_input_keyboard(),
                        [],
                    )

            hw = self.repo.create_assignment(
                subject_id=saved["subject_id"],
                title=saved["title"],
                description=saved.get("description", ""),
                subgroup=saved.get("subgroup"),
                deadline=deadline,
                created_by_vk_id=user.vk_id,
            )
            self.sessions.pop(user.vk_id, None)

            if hw["deadline"] is not None:
                day_status = get_day_status(hw["deadline"].date())
                cal_note = f"\n📅 По календарю РФ ({hw['deadline'].strftime('%d.%m.%Y')}): {day_status}" if day_status else ""
                deadline_line = f"⏰ Дедлайн: {hw['deadline'].strftime('%d.%m.%Y %H:%M')}{cal_note}"
            else:
                deadline_line = "⏰ Дедлайн: не указан"

            reply = (
                f"✅ Задание #{hw['id']} добавлено!\n\n"
                f"📚 {hw['subject_name']} ({hw['subgroup_label']})\n"
                f"📌 {hw['title']}\n"
                f"{deadline_line}"
            )
            return reply, self._main_kb(user), []

        if step == "admin_edit_subgroup":
            if action != "admin_apply_edit_subgroup":
                return (
                    "Выберите подгруппу кнопкой ниже:",
                    build_assignment_subgroup_keyboard(action="admin_apply_edit_subgroup"),
                    [],
                )
            raw_sub = int(data.get("subgroup", 0))
            new_sub = None if raw_sub == 0 else raw_sub
            hw = self.repo.update_assignment(saved["assignment_id"], subgroup_set=True, subgroup=new_sub)
            self.sessions.pop(user.vk_id, None)
            if hw is None:
                return "Задание не найдено.", self._main_kb(user), []
            return f"✅ Подгруппа задания #{hw['id']} обновлена: {hw['subgroup_label']}.", self._main_kb(user), []

        if step == "admin_edit_value":
            hw_id = saved["assignment_id"]
            field_name = saved["field"]

            if field_name == "deadline":
                if action == "no_deadline" or text.lower() in ("-", "нет", "без дедлайна"):
                    hw = self.repo.update_assignment(hw_id, deadline_set=True, deadline=None)
                else:
                    new_dt = parse_deadline(text)
                    if new_dt is None:
                        return (
                            "❌ Неверный формат даты. Пример: 20.12.2026 23:59 или «⏭ Без дедлайна».",
                            build_deadline_input_keyboard(),
                            [],
                        )
                    hw = self.repo.update_assignment(hw_id, deadline_set=True, deadline=new_dt)
            elif field_name == "title":
                if not text:
                    return "Название не может быть пустым.", build_cancel_keyboard(), []
                hw = self.repo.update_assignment(hw_id, title=text)
            else:
                hw = self.repo.update_assignment(hw_id, description=("" if text == "-" else text))

            self.sessions.pop(user.vk_id, None)
            if hw is None:
                return "Задание не найдено.", self._main_kb(user), []
            return f"✅ Задание #{hw['id']} успешно обновлено!", self._main_kb(user), []

        if step == "admin_new_subject_name":
            if not text:
                return "Название не может быть пустым. Введите название предмета:", build_cancel_keyboard(), []
            saved["name"] = text
            self._set_state(user.vk_id, "admin_new_subject_category", saved)
            return f"Предмет: {text}\n📚 Шаг 2/3: К какому блоку относится предмет?", build_subject_category_keyboard(), []

        if step == "admin_new_subject_category":
            if action != "admin_new_subject_cat":
                return "Выберите блок кнопкой ниже (ИРНИТУ или МФТИ):", build_subject_category_keyboard(), []
            saved["category"] = str(data.get("category", "ИРНИТУ"))
            self._set_state(user.vk_id, "admin_new_subject_materials", saved)
            return (
                "📚 Шаг 3/3: Отправьте материалы/ссылки по предмету или «-», чтобы пропустить:",
                build_cancel_keyboard(),
                [],
            )

        if step == "admin_new_subject_materials":
            materials = "" if text == "-" else text
            subj, created = self.repo.create_subject(
                name=saved["name"],
                short_name=saved["name"],
                category=saved.get("category", "ИРНИТУ"),
                materials=materials,
            )
            self.sessions.pop(user.vk_id, None)
            if not created:
                return f"ℹ️ Предмет «{subj.button_label()}» уже есть в базе.", self._main_kb(user), []
            return f"✅ Предмет «{subj.button_label()}» ({subj.category}) добавлен!", self._main_kb(user), []

        if step == "admin_edit_materials":
            subj = self.repo.update_subject_materials(saved["subject_id"], "" if text == "-" else text)
            self.sessions.pop(user.vk_id, None)
            if subj is None:
                return "Предмет не найден.", self._main_kb(user), []
            return f"✅ Материалы по предмету {subj.button_label()} обновлены!", self._main_kb(user), []

        if step == "admin_broadcast_text":
            if not text:
                return "Текст объявления не может быть пустым.", build_cancel_keyboard(), []
            recipients = self.repo.list_all_users(only_notifications_enabled=True)
            broadcasts = [
                (u.vk_id, f"📣 Объявление от старосты:\n\n{text}")
                for u in recipients
                if u.vk_id != user.vk_id
            ]
            self.sessions.pop(user.vk_id, None)
            return f"✅ Объявление отправлено ({len(broadcasts)} студентам).", self._main_kb(user), broadcasts

        self.sessions.pop(user.vk_id, None)
        return "Состояние сброшено.", self._main_kb(user), []
