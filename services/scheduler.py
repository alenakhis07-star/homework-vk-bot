from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler

from config import (
    REMINDER_CHECK_INTERVAL_MINUTES,
    REMINDER_FIRST_HOURS,
    REMINDER_SECOND_HOURS,
)
from services.formatter import format_time_left


def check_and_send_reminders(repo, send_func, now=None):
    current_time = now or datetime.now()
    sent_count = 0

    checks = [
        (REMINDER_SECOND_HOURS, "reminded_3h", "🚨 СРОЧНО! До дедлайна меньше 3 часов!"),
        (REMINDER_FIRST_HOURS, "reminded_24h", "⏰ Напоминание: до дедлайна меньше суток!"),
    ]

    for hours, field_name, title_line in checks:
        pending = repo.get_pending_reminders(hours, field_name, now=current_time)
        for user, hw in pending:
            left_str = format_time_left(hw["deadline"], now=current_time)
            message = (
                f"{title_line}\n\n"
                f"📚 {hw['subject_name']} ({hw['subgroup_label']})\n"
                f"📌 {hw['title']}\n"
                f"🕒 Сдать до: {hw['deadline'].strftime('%d.%m.%Y %H:%M')} ({left_str})\n\n"
                "Если работа уже сдана, отметьте её кнопкой «✅ Отметить сдачу»."
            )
            try:
                send_func(user.vk_id, message)
                repo.mark_reminder_sent(user.id, hw["id"], field_name)
                sent_count += 1
            except Exception as error:
                print(f"Ошибка отправки напоминания {user.vk_id}: {error}")

    return sent_count


def start_scheduler(repo, send_func):
    scheduler = BackgroundScheduler()
    scheduler.add_job(
        check_and_send_reminders,
        trigger="interval",
        minutes=REMINDER_CHECK_INTERVAL_MINUTES,
        args=[repo, send_func],
        id="deadline_reminders",
        replace_existing=True,
    )
    scheduler.start()
    return scheduler
