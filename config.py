try:
    from PERSONAL_DATA import ADMIN_VK_IDS, GROUP_ID, VK_TOKEN
except ImportError:
    VK_TOKEN = ""
    GROUP_ID = 0
    ADMIN_VK_IDS = []

DATABASE_URL = "sqlite:///homework_bot.db"

DEFAULT_SUBJECTS = [
    {
        "name": "Исследование операций",
        "short_name": "🔍 ИсОП",
        "category": "ИРНИТУ",
        "materials": (
            "• Прикреплять [сюда](https://el.istu.edu/mod/assign/view.php?id=176624)\n"
            "• [Шаблон титульного листа](https://el.istu.edu/mod/resource/view.php?id=422740)\n"
            "• Примеры лабы 1: [отчёт Алексея](https://t.me/c/3039096451/1/393806), "
            "[отчёт Семёна](https://t.me/c/3039096451/1/386746)"
        ),
    },
    {
        "name": "Вычислительная математика",
        "short_name": "📄 ВычМат",
        "category": "ИРНИТУ",
        "materials": (
            "• [Справочные материалы](https://el.istu.edu/mod/folder/view.php?id=148517) к 3-му отчёту\n"
            "• К 4-му отчёту: [задание](https://el.istu.edu/mod/resource/view.php?id=164219), "
            "[шаблон отчёта](https://el.istu.edu/mod/resource/view.php?id=437961)"
        ),
    },
    {
        "name": "Организация ЭВМ и периферийные устройства",
        "short_name": "💾 ЭВМ",
        "category": "ИРНИТУ",
        "materials": "• Примеры отчётов [тут](https://t.me/c/3039096451/362604/362639)",
    },
    {
        "name": "Критическое и системное мышление",
        "short_name": "🎤 Крит. мышление",
        "category": "ИРНИТУ",
        "materials": "",
    },
    {
        "name": "Иностранный язык",
        "short_name": "🌳 Англ",
        "category": "ИРНИТУ",
        "materials": (
            "• [Учебник (1-я подгруппа)](https://t.me/c/3039096451/362604/369239)\n"
            "• [Учебник (2-я подгруппа)](https://t.me/c/3039096451/362604/362660)"
        ),
    },
    {
        "name": "Архитектура компьютеров и операционные системы",
        "short_name": "🐧 АКОС",
        "category": "МФТИ",
        "materials": (
            "• [Репозиторий курса](https://github.com/hubboris/miptcaos)\n"
            "• [Записи](https://disk.yandex.ru/d/IFBhT5JGZZjpqQ) семинаров\n"
            "• [Записи](https://www.youtube.com/playlist?list=PLXCc39LGLKxA) лекций на YouTube"
        ),
    },
    {
        "name": "Теория вероятностей",
        "short_name": "🎞 ТерВер",
        "category": "МФТИ",
        "materials": (
            "• Присылать решения на assignments.ach2@gmail.com\n"
            "• Папка с записями лекций и семинаров [тут](https://disk.360.yandex.ru/d/rhwFYzW_SGd6Ww)\n"
            "• [Оценки](https://docs.google.com/spreadsheets/d/1eYlRoCc6Q4anZaP-HuHoQ5E7NG7Sa7_HXdFudTz3SZ8/edit?gid=0#gid=0)"
        ),
    },
    {
        "name": "Python",
        "short_name": "🖥 Python",
        "category": "МФТИ",
        "materials": (
            "• [GIT](https://github.com/idkisl/PythonCourse_2026) со всей необходимой информацией\n"
            "• [Плейлист с записями](https://youtube.com/playlist?list=PLDeCn5ll7lAY&si=TWzYJ-AopGiPD3JX) на YouTube\n"
            "• [Ведомость](https://docs.google.com/spreadsheets/d/1S4AefPMceGCdPyBqEWCG_1uKwhAu1OBLEZ01vk-B-Qw/edit?usp=sharing) курса"
        ),
    },
]

REMINDER_CHECK_INTERVAL_MINUTES = 15
URGENT_DEADLINE_HOURS = 72
REMINDER_FIRST_HOURS = 24
REMINDER_SECOND_HOURS = 3
