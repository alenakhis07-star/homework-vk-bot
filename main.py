import json
import sys
import time

import vk_api
from sqlalchemy.exc import SQLAlchemyError
from vk_api.bot_longpoll import VkBotEventType, VkBotLongPoll
from vk_api.exceptions import ApiError
from vk_api.utils import get_random_id

from bot.handlers import BotRouter
from config import GROUP_ID, VK_TOKEN
from data.db_sessions import create_session, init_db
from services.formatter import (
    apply_vk_format_links,
    format_links_as_plain,
    prepare_vk_message,
)
from services.repository import HomeworkRepository
from services.scheduler import start_scheduler


def send_message(vk, peer_id, text, keyboard=None):
    clean_text, format_data = prepare_vk_message(text)
    params = {
        "peer_id": peer_id,
        "message": clean_text,
        "random_id": get_random_id(),
    }
    if keyboard is not None:
        params["keyboard"] = keyboard
    if format_data is not None:
        params["format_data"] = json.dumps(format_data, ensure_ascii=False)

    try:
        vk.messages.send(**params)
    except ApiError:
        if format_data is None:
            raise
        params.pop("format_data", None)
        params["message"] = format_links_as_plain(text)
        params["random_id"] = get_random_id()
        vk.messages.send(**params)


def get_user_name(vk, vk_id):
    try:
        users = vk.users.get(user_ids=vk_id)
        if users:
            first = users[0].get("first_name", "")
            last = users[0].get("last_name", "")
            full = f"{first} {last}".strip()
            if full:
                return full
    except (ApiError, KeyError, IndexError):
        pass
    return "Студент"


def main():
    init_db()
    repo = HomeworkRepository(create_session)
    repo.ensure_default_subjects()

    if "--seed" in sys.argv:
        repo.seed_demo_assignments()

    if not VK_TOKEN or GROUP_ID <= 0:
        print("Заполните VK_TOKEN, GROUP_ID и ADMIN_VK_IDS в файле PERSONAL_DATA.py")
        return

    vk_session = vk_api.VkApi(token=VK_TOKEN, api_version="5.245")
    vk = vk_session.get_api()
    router = BotRouter(repo)
    scheduler = start_scheduler(repo, lambda uid, msg: send_message(vk, uid, msg))

    print("Бот запущен...")
    try:
        while True:
            try:
                longpoll = VkBotLongPoll(vk_session, GROUP_ID)
                for event in longpoll.listen():
                    if event.type != VkBotEventType.MESSAGE_NEW:
                        continue

                    message = event.obj.message
                    if message.get("out", 0) != 0:
                        continue

                    peer_id = int(message["peer_id"])
                    from_id = int(message["from_id"])

                    if peer_id != from_id:
                        send_message(
                            vk,
                            peer_id,
                            "Для работы с домашними заданиями перейдите в личные сообщения сообщества.",
                        )
                        continue

                    text = apply_vk_format_links(
                        message.get("text", ""),
                        message.get("format_data"),
                    )
                    payload = message.get("payload")

                    try:
                        existing = repo.get_user_by_vk_id(from_id)
                        full_name = existing.full_name if existing else get_user_name(vk, from_id)
                        print(f"Сообщение от {full_name} ({from_id}): {text}")

                        answer, kb, broadcasts = router.handle_message(
                            vk_id=from_id,
                            text=text,
                            payload=payload,
                            full_name=full_name,
                        )
                        send_message(vk, peer_id, answer, kb)

                        for target_id, extra_text in broadcasts:
                            try:
                                send_message(vk, target_id, extra_text)
                            except ApiError as error:
                                print(f"Ошибка рассылки {target_id}: {error}")
                    except SQLAlchemyError as error:
                        print(f"Ошибка БД: {error}")
                        send_message(
                            vk,
                            peer_id,
                            "Произошла ошибка при работе с базой данных. Попробуйте позже.",
                        )
            except KeyboardInterrupt:
                raise
            except Exception as error:
                print(f"Ошибка LongPoll: {error}. Переподключение через 5 сек...")
                time.sleep(5)
    except KeyboardInterrupt:
        print("\nОстановка бота...")
    finally:
        if scheduler.running:
            scheduler.shutdown(wait=False)


if __name__ == "__main__":
    main()
