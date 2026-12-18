from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from config import ADMIN_VK_IDS, DEFAULT_SUBJECTS, URGENT_DEADLINE_HOURS
from data.assignment import Assignment
from data.subject import Subject
from data.submission import Submission
from data.user import User


class HomeworkRepository:
    def __init__(self, session_factory, admin_vk_ids=None):
        self.session_factory = session_factory
        self.admin_vk_ids = set(ADMIN_VK_IDS if admin_vk_ids is None else admin_vk_ids)

    def _commit(self, session):
        try:
            session.commit()
        except SQLAlchemyError:
            session.rollback()
            raise

    def _to_dict(self, session, hw, is_done=False):
        subject = session.get(Subject, hw.subject_id)
        return {
            "id": hw.id,
            "subject_id": hw.subject_id,
            "subject_name": subject.button_label() if subject else "Предмет",
            "subject_category": subject.category if subject else "ИРНИТУ",
            "title": hw.title,
            "description": hw.description,
            "subgroup": hw.subgroup,
            "subgroup_label": hw.subgroup_label(),
            "deadline": hw.deadline,
            "is_done": is_done,
        }

    def ensure_default_subjects(self):
        added = 0
        with self.session_factory() as session:
            existing = {s.name: s for s in session.scalars(select(Subject)).all()}
            changed = False
            for item in DEFAULT_SUBJECTS:
                name = item["name"]
                if name not in existing:
                    session.add(
                        Subject(
                            name=name,
                            short_name=item["short_name"],
                            category=item["category"],
                            materials=item["materials"],
                        )
                    )
                    added += 1
                    changed = True
                else:
                    subj = existing[name]
                    if not subj.short_name:
                        subj.short_name = item["short_name"]
                        changed = True
                    if not subj.category:
                        subj.category = item["category"]
                        changed = True
            if changed:
                self._commit(session)
        return added

    def seed_demo_assignments(self, now=None):
        self.ensure_default_subjects()
        base = (now or datetime.now()).replace(hour=23, minute=59, second=0, microsecond=0)

        demo_items = [
            (
                "Исследование операций",
                "Начать выполнять [лабораторную №2](https://el.istu.edu/mod/resource/view.php?id=309630)",
                "Варианты [тут](https://el.istu.edu/mod/forum/discuss.php?d=45874)",
                None,
                None,
            ),
            (
                "Исследование операций",
                "[Курсовая](https://el.istu.edu/mod/resource/view.php?id=176630)",
                "",
                None,
                None,
            ),
            (
                "Вычислительная математика",
                "[Отчёт 3](https://el.istu.edu/mod/assign/view.php?id=199173)",
                "",
                None,
                None,
            ),
            (
                "Вычислительная математика",
                "[Отчёт 4](https://el.istu.edu/mod/assign/view.php?id=200959)",
                "",
                None,
                None,
            ),
            (
                "Организация ЭВМ и периферийные устройства",
                "Выполнить [практическую №3](https://el.istu.edu/mod/page/view.php?id=279096)",
                "Пример: [отчёт](https://t.me/c/3039096451/1/393898) Семёна",
                None,
                None,
            ),
            (
                "Организация ЭВМ и периферийные устройства",
                "Выполнить [практическую №4](https://el.istu.edu/mod/page/view.php?id=279101)",
                "",
                None,
                None,
            ),
            (
                "Организация ЭВМ и периферийные устройства",
                "Выполнить [практическую №5](https://el.istu.edu/mod/page/view.php?id=323386)",
                "",
                None,
                None,
            ),
            (
                "Критическое и системное мышление",
                "Выполнить выбранным людям устный доклад по темам",
                "",
                None,
                None,
            ),
            (
                "Иностранный язык",
                "Выполнить [задания](https://t.me/c/3039096451/8428/410588)",
                "",
                1,
                None,
            ),
            (
                "Иностранный язык",
                "Сделать тесты на [ресурсе](https://el.istu.edu/course/view.php?id=8997)",
                "С Glossary_1_vocabulary training_1 до Role of AI Assistants in Computer Science Education (включительно)",
                2,
                None,
            ),
            (
                "Архитектура компьютеров и операционные системы",
                "[Дз2](https://github.com/hubboris/miptcaos/tree/main/hw/lab02)",
                "Как обновлять репозиторий и добавлять задание — все инструкции есть на гите!",
                None,
                base + timedelta(days=2),
            ),
            (
                "Теория вероятностей",
                "[Дз5](https://t.me/c/3039096451/8428/419365)",
                "На семинаре будьте готовы рассказать решение задач!",
                None,
                base + timedelta(days=4),
            ),
            (
                "Python",
                "[Дз7](https://github.com/idkisl/PythonCourse_2026/tree/main/07/%D0%94%D0%97)",
                "Отправлять [сюда](https://forms.gle/sAPQtDbfboCmEqSR7)",
                None,
                base + timedelta(days=2),
            ),
        ]

        added = 0
        with self.session_factory() as session:
            if session.scalars(select(Assignment)).first() is not None:
                return 0

            subjects_map = {s.name: s.id for s in session.scalars(select(Subject)).all()}
            for subj_name, title, desc, subgroup, deadline in demo_items:
                subject_id = subjects_map.get(subj_name)
                if subject_id is None:
                    continue
                session.add(
                    Assignment(
                        subject_id=subject_id,
                        title=title,
                        description=desc,
                        subgroup=subgroup,
                        deadline=deadline,
                    )
                )
                added += 1
            self._commit(session)
        return added

    def get_or_create_user(self, vk_id, full_name="Студент"):
        expected_role = "admin" if vk_id in self.admin_vk_ids else "student"
        with self.session_factory() as session:
            user = session.scalars(select(User).where(User.vk_id == vk_id)).first()
            if user is None:
                user = User(vk_id=vk_id, full_name=full_name or "Студент", role=expected_role)
                session.add(user)
                self._commit(session)
            else:
                changed = False
                if user.role != expected_role:
                    user.role = expected_role
                    changed = True
                if full_name and full_name != "Студент" and user.full_name != full_name:
                    user.full_name = full_name
                    changed = True
                if changed:
                    self._commit(session)
            return user

    def get_user_by_vk_id(self, vk_id):
        with self.session_factory() as session:
            return session.scalars(select(User).where(User.vk_id == vk_id)).first()

    def set_user_subgroup(self, vk_id, subgroup):
        if subgroup not in (1, 2):
            raise ValueError("Подгруппа должна быть 1 или 2.")
        with self.session_factory() as session:
            user = session.scalars(select(User).where(User.vk_id == vk_id)).first()
            if user is None:
                return None
            user.subgroup = subgroup
            self._commit(session)
            return user

    def toggle_user_notifications(self, vk_id):
        with self.session_factory() as session:
            user = session.scalars(select(User).where(User.vk_id == vk_id)).first()
            if user is None:
                return None
            user.notifications_enabled = not user.notifications_enabled
            self._commit(session)
            return user.notifications_enabled

    def list_all_users(self, only_notifications_enabled=False):
        with self.session_factory() as session:
            users = list(session.scalars(select(User).order_by(User.id)).all())
            if only_notifications_enabled:
                return [u for u in users if u.notifications_enabled]
            return users

    def list_subjects(self):
        with self.session_factory() as session:
            return list(session.scalars(select(Subject).order_by(Subject.id)).all())

    def get_subject_by_id(self, subject_id):
        with self.session_factory() as session:
            return session.get(Subject, subject_id)

    def update_subject_materials(self, subject_id, materials):
        with self.session_factory() as session:
            subj = session.get(Subject, subject_id)
            if subj is None:
                return None
            subj.materials = materials.strip()
            self._commit(session)
            return subj

    def create_subject(self, name, short_name="", category="ИРНИТУ", materials=""):
        clean_name = name.strip()
        if not clean_name:
            raise ValueError("Название предмета не может быть пустым.")
        clean_short = short_name.strip() or clean_name
        clean_category = "МФТИ" if category == "МФТИ" else "ИРНИТУ"

        with self.session_factory() as session:
            for subj in session.scalars(select(Subject)).all():
                if subj.name.lower() == clean_name.lower():
                    return subj, False

            subj = Subject(
                name=clean_name,
                short_name=clean_short,
                category=clean_category,
                materials=materials.strip(),
            )
            session.add(subj)
            self._commit(session)
            return subj, True

    def delete_subject(self, subject_id):
        with self.session_factory() as session:
            subj = session.get(Subject, subject_id)
            if subj is None:
                return False
            session.delete(subj)
            self._commit(session)
            return True

    def create_assignment(self, subject_id, title, description, subgroup, deadline=None, created_by_vk_id=None):
        if subgroup not in (None, 1, 2):
            raise ValueError("Подгруппа задания должна быть None, 1 или 2.")
        with self.session_factory() as session:
            hw = Assignment(
                subject_id=subject_id,
                title=title.strip(),
                description=description.strip(),
                subgroup=subgroup,
                deadline=deadline,
                created_by_vk_id=created_by_vk_id,
            )
            session.add(hw)
            self._commit(session)
            return self._to_dict(session, hw)

    def get_assignment_by_id(self, assignment_id):
        with self.session_factory() as session:
            hw = session.get(Assignment, assignment_id)
            if hw is None:
                return None
            return self._to_dict(session, hw)

    def list_all_assignments(self, subject_id=None):
        with self.session_factory() as session:
            items = list(session.scalars(select(Assignment)).all())
            if subject_id is not None:
                items = [hw for hw in items if hw.subject_id == subject_id]
            items.sort(key=lambda hw: (hw.deadline is None, hw.deadline or datetime.max, hw.id))
            return [self._to_dict(session, hw) for hw in items]

    def update_assignment(self, assignment_id, title=None, description=None, deadline=None, deadline_set=False, subgroup_set=False, subgroup=None):
        with self.session_factory() as session:
            hw = session.get(Assignment, assignment_id)
            if hw is None:
                return None

            if title is not None:
                hw.title = title.strip()
            if description is not None:
                hw.description = description.strip()
            if deadline_set or deadline is not None:
                hw.deadline = deadline
            if subgroup_set:
                if subgroup not in (None, 1, 2):
                    raise ValueError("Подгруппа должна быть None, 1 или 2.")
                hw.subgroup = subgroup

            self._commit(session)
            return self._to_dict(session, hw)

    def delete_assignment(self, assignment_id):
        with self.session_factory() as session:
            hw = session.get(Assignment, assignment_id)
            if hw is None:
                return False
            session.delete(hw)
            self._commit(session)
            return True

    def get_assignments_for_user(self, user, subject_id=None, only_active=False, now=None):
        current_time = now or datetime.now()
        with self.session_factory() as session:
            all_hw = list(session.scalars(select(Assignment)).all())
            all_hw.sort(key=lambda hw: (hw.deadline is None, hw.deadline or datetime.max, hw.id))

            user_subs = session.scalars(select(Submission).where(Submission.user_id == user.id)).all()
            done_ids = {s.assignment_id for s in user_subs if s.is_done}

            result = []
            for hw in all_hw:
                if hw.subgroup is not None and hw.subgroup != user.subgroup:
                    continue
                if subject_id is not None and hw.subject_id != subject_id:
                    continue
                if only_active and (hw.deadline is None or hw.deadline < current_time):
                    continue
                result.append(self._to_dict(session, hw, is_done=(hw.id in done_ids)))
            return result

    def get_urgent_assignments_for_user(self, user, hours=URGENT_DEADLINE_HOURS, now=None):
        current_time = now or datetime.now()
        horizon = current_time + timedelta(hours=hours)
        items = self.get_assignments_for_user(user, only_active=True, now=current_time)
        return [it for it in items if not it["is_done"] and it["deadline"] is not None and it["deadline"] <= horizon]

    def toggle_submission(self, user_id, assignment_id):
        with self.session_factory() as session:
            if session.get(Assignment, assignment_id) is None:
                return None

            sub = session.scalars(
                select(Submission).where(
                    Submission.user_id == user_id,
                    Submission.assignment_id == assignment_id,
                )
            ).first()

            if sub is None:
                sub = Submission(
                    user_id=user_id,
                    assignment_id=assignment_id,
                    is_done=True,
                    completed_at=datetime.now(),
                )
                session.add(sub)
            else:
                sub.is_done = not sub.is_done
                sub.completed_at = datetime.now() if sub.is_done else None

            self._commit(session)
            return sub.is_done

    def get_pending_reminders(self, threshold_hours, reminder_field, now=None):
        current_time = now or datetime.now()
        horizon = current_time + timedelta(hours=threshold_hours)
        result = []

        with self.session_factory() as session:
            users = session.scalars(select(User)).all()
            assignments = session.scalars(select(Assignment).order_by(Assignment.deadline)).all()
            sub_map = {(s.user_id, s.assignment_id): s for s in session.scalars(select(Submission)).all()}

            for user in users:
                if not user.notifications_enabled or user.subgroup is None:
                    continue
                for hw in assignments:
                    if hw.deadline is None or not (current_time < hw.deadline <= horizon):
                        continue
                    if hw.subgroup is not None and hw.subgroup != user.subgroup:
                        continue
                    sub = sub_map.get((user.id, hw.id))
                    if sub is not None:
                        reminded = sub.reminded_24h if reminder_field == "reminded_24h" else sub.reminded_3h
                        if sub.is_done or reminded:
                            continue
                    result.append((user, self._to_dict(session, hw)))
            return result

    def mark_reminder_sent(self, user_id, assignment_id, reminder_field):
        with self.session_factory() as session:
            sub = session.scalars(
                select(Submission).where(
                    Submission.user_id == user_id,
                    Submission.assignment_id == assignment_id,
                )
            ).first()
            if sub is None:
                sub = Submission(user_id=user_id, assignment_id=assignment_id, is_done=False)
                session.add(sub)
            if reminder_field == "reminded_24h":
                sub.reminded_24h = True
            else:
                sub.reminded_3h = True
            self._commit(session)

    def get_user_stats(self, user, now=None):
        subjects = self.list_subjects()
        items = self.get_assignments_for_user(user)
        current_time = now or datetime.now()
        total = len(items)
        done = sum(1 for hw in items if hw["is_done"])
        no_deadline = sum(1 for hw in items if hw["deadline"] is None and not hw["is_done"])
        overdue = sum(1 for hw in items if not hw["is_done"] and hw["deadline"] is not None and hw["deadline"] < current_time)
        by_subject = []
        for subj in subjects:
            subj_items = [hw for hw in items if hw["subject_id"] == subj.id]
            subj_total = len(subj_items)
            subj_done = sum(1 for hw in subj_items if hw["is_done"])
            by_subject.append(
                {
                    "label": subj.button_label(),
                    "done": subj_done,
                    "total": subj_total,
                }
            )

        return {
            "subgroup": user.subgroup,
            "done": done,
            "total": total,
            "no_deadline": no_deadline,
            "overdue": overdue,
            "by_subject": by_subject,
        }

    def get_group_stats(self, now=None):
        current_time = now or datetime.now()
        with self.session_factory() as session:
            users = session.scalars(select(User)).all()
            assignments = session.scalars(select(Assignment)).all()
            submissions = session.scalars(select(Submission)).all()

            return {
                "total_users": len(users),
                "subgroup_1": sum(1 for u in users if u.subgroup == 1),
                "subgroup_2": sum(1 for u in users if u.subgroup == 2),
                "notifications_on": sum(1 for u in users if u.notifications_enabled),
                "total_assignments": len(assignments),
                "active_assignments": sum(1 for a in assignments if a.deadline is None or a.deadline >= current_time),
                "shared_assignments": sum(1 for a in assignments if a.subgroup is None),
                "subgroup_assignments": sum(1 for a in assignments if a.subgroup is not None),
                "done_marks": sum(1 for s in submissions if s.is_done),
            }
