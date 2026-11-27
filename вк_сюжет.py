import json
import os
import vk_api
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType
from vk_api.keyboard import VkKeyboard, VkKeyboardColor
from vk_api.utils import get_random_id
from PERSONAL_DATA import VK_TOKEN, GROUP_ID

vk_session = vk_api.VkApi(token=VK_TOKEN)
vk = vk_session.get_api()
longpoll = VkBotLongPoll(vk_session, GROUP_ID)

players = {}


def load_players():
    global players
    if not os.path.exists("players.json"):
        players = {}
        return

    with open("players.json", "r", encoding="utf-8") as f:
        raw = json.load(f)

    players = {}
    for k, v in raw.items():
        key = int(k) if str(k).isdigit() else k
        players[key] = v


def save_players():
    with open("players.json", "w", encoding="utf-8") as f:
        json.dump(players, f, ensure_ascii=False, indent=2)


def get_player(uid):
    return players.get(uid)


def send_message(peer_id, text, keyboard=None):
    params = {
        "peer_id": peer_id,
        "message": text,
        "random_id": get_random_id(),
    }
    if keyboard is not None:
        params["keyboard"] = keyboard
    vk.messages.send(**params)


def get_menu_keyboard():
    kb = VkKeyboard(one_time=False)
    kb.add_button("Начать", color=VkKeyboardColor.POSITIVE)
    kb.add_button("Статус", color=VkKeyboardColor.PRIMARY)
    kb.add_line()
    kb.add_button("Помощь", color=VkKeyboardColor.SECONDARY)
    kb.add_button("Выход", color=VkKeyboardColor.NEGATIVE)
    return kb.get_keyboard()


def show_scene(peer_id, p):
    scene = p["current_scene"]
    has_paper = "рекомендация" in p["inventory"]
    kb = VkKeyboard(inline=True)

    if scene == "square":
        text = (
            "Ты на главной площади Логтауна. Гол Д. Роджера только что казнили на эшафоте, "
            "и народ вокруг вовсю шумит о новой эре пиратов. Ты же решил пойти другим путём и записаться в Морской Дозор.\n"
            "Неподалёку виднеется старая лавка у порта и призывной пункт."
        )
        kb.add_button("Пойти в лавку", color=VkKeyboardColor.PRIMARY, payload={"action": "go_shop"})
        kb.add_line()
        kb.add_button("На призывной пункт", color=VkKeyboardColor.POSITIVE, payload={"action": "go_recruit"})
        send_message(peer_id, text, kb.get_keyboard())

    elif scene == "shop":
        if not has_paper:
            text = (
                "В старой лавке у порта тянет солью и старой бумагой, на полках валяются карты и всякий морской хлам. "
                "За прилавком дремлет бывший офицер Дозора, а рядом на столе лежит рекомендательное письмо.\n"
                "Можешь забрать рекомендацию или вернуться обратно на площадь."
            )
            kb.add_button("Взять рекомендацию", color=VkKeyboardColor.POSITIVE, payload={"action": "take_paper"})
            kb.add_line()
        else:
            text = (
                "В старой лавке у порта тянет солью и старой бумагой, на полках валяются карты и всякий морской хлам. "
                "Бывший офицер по-прежнему дремлет за прилавком, а рекомендательного письма на столе уже нет — оно у тебя.\n"
                "Больше тут делать особо нечего, можно идти обратно на площадь."
            )
        kb.add_button("Вернуться на площадь", color=VkKeyboardColor.SECONDARY, payload={"action": "go_square"})
        send_message(peer_id, text, kb.get_keyboard())

    elif scene == "recruit":
        text = (
            "На призывном пункте полно желающих, но суровый сержант Дозора отсеивает почти всех подряд. "
            "Он требует рекомендацию от офицера либо отправляет новеньких сразу на чёрную работу.\n"
            "Что будешь делать?"
        )
        kb.add_button("Показать рекомендацию", color=VkKeyboardColor.POSITIVE, payload={"action": "show_paper"})
        kb.add_line()
        kb.add_button("Встать в общий строй", color=VkKeyboardColor.PRIMARY, payload={"action": "join_normal"})
        kb.add_line()
        kb.add_button("Вернуться на площадь", color=VkKeyboardColor.SECONDARY, payload={"action": "go_square"})
        send_message(peer_id, text, kb.get_keyboard())

    elif scene == "final":
        text = (
            "Тебя зачислили в Морской Дозор и выдали белую форму со «Справедливостью» на спине. "
            "Впереди служба на Гранд Лайн и охота на пиратов.\n"
            "Квест пройден. Если хочешь сыграть заново, напиши «сброс»."
        )
        send_message(peer_id, text)


def parse_payload(raw_payload):
    if not raw_payload:
        return None
    try:
        data = json.loads(raw_payload)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def process_message(peer_id, from_id, text, payload=None):
    uid = from_id if peer_id == from_id else f"{peer_id}_{from_id}"
    cmd = " ".join(text.strip().lower().split())
    action = payload.get("action") if isinstance(payload, dict) else None

    if cmd == "помощь":
        send_message(
            peer_id,
            "Мини-квест по One Piece: попробуй вступить в Морской Дозор после казни Роджера.\n"
            "Команды: начать, помощь, статус, сброс, меню, выход."
        )
        return

    if cmd == "меню":
        send_message(peer_id, "Главное меню:", get_menu_keyboard())
        return

    if cmd == "выход":
        p = get_player(uid)
        if p is not None and p["state"] != "confirm_reset":
            p["state"] = "idle"
            save_players()
        send_message(
            peer_id,
            "Клавиатура скрыта, диалог приостановлен. Чтобы продолжить или начать, напиши «начать».",
            VkKeyboard.get_empty_keyboard()
        )
        return

    p = get_player(uid)

    if cmd == "сброс":
        if p is None:
            send_message(peer_id, "У тебя пока нет сохранённого прогресса.")
            return
        if p["state"] != "confirm_reset":
            p["prev_state"] = p["state"]
            p["state"] = "confirm_reset"
            save_players()
        send_message(peer_id, "Точно удалить весь прогресс? Напиши «да» или «нет».")
        return

    if p is not None and p["state"] == "confirm_reset":
        if cmd == "да":
            del players[uid]
            save_players()
            send_message(peer_id, "Прогресс удалён. Напиши «начать», чтобы пройти заново.", get_menu_keyboard())
        elif cmd == "нет":
            p["state"] = p.pop("prev_state", "playing")
            save_players()
            send_message(peer_id, "Сброс отменён.")
            if p["state"] == "playing":
                show_scene(peer_id, p)
        else:
            send_message(peer_id, "Напиши «да» для сброса или «нет», чтобы оставить прогресс.")
        return

    if p is not None and p["state"] == "registration":
        name = " ".join(text.strip().split())
        if not name or cmd in ("начать", "статус", "меню", "сброс", "выход"):
            send_message(peer_id, "Введи нормальное имя или ник персонажа (не пустое):")
            return
        p["user_name"] = name
        p["state"] = "playing"
        save_players()
        show_scene(peer_id, p)
        return

    if cmd == "начать":
        if p is None:
            players[uid] = {
                "user_id": from_id,
                "user_name": "",
                "state": "registration",
                "current_scene": "square",
                "inventory": [],
                "points": 0,
            }
            save_players()
            send_message(peer_id, "Привет! Как зовут твоего персонажа?")
            return

        if not p.get("user_name"):
            p["state"] = "registration"
            save_players()
            send_message(peer_id, "Сначала напиши имя или ник персонажа:")
            return

        p["state"] = "playing"
        save_players()
        show_scene(peer_id, p)
        return

    if cmd == "статус":
        if p is None or not p.get("user_name"):
            send_message(peer_id, "Ты ещё не зарегистрирован. Напиши «начать».")
        else:
            inv = ", ".join(p["inventory"]) if p["inventory"] else "пусто"
            send_message(
                peer_id,
                f"ID: {p['user_id']}\n"
                f"Имя: {p['user_name']}\n"
                f"Сцена: {p['current_scene']}\n"
                f"Очки: {p['points']}\n"
                f"Инвентарь: {inv}"
            )
        return

    if p is None or p["state"] != "playing":
        send_message(peer_id, "Сейчас ты вне квеста. Напиши «начать», чтобы войти или продолжить.", get_menu_keyboard())
        return

    scene = p["current_scene"]

    if scene == "square":
        if action == "go_shop" or cmd == "пойти в лавку":
            p["current_scene"] = "shop"
        elif action == "go_recruit" or cmd == "на призывной пункт":
            p["current_scene"] = "recruit"
        else:
            send_message(peer_id, "Не понял действие. Нажми кнопку под сообщением или напиши: «пойти в лавку» / «на призывной пункт».")
            return

    elif scene == "shop":
        if action == "take_paper" or cmd == "взять рекомендацию":
            if "рекомендация" in p["inventory"]:
                send_message(peer_id, "Ты уже забрал рекомендацию, второго письма тут нет.")
                return
            p["inventory"].append("рекомендация")
            p["points"] += 10
            send_message(peer_id, "Ты забрал рекомендательное письмо (+10 очков).")
        elif action == "go_square" or cmd == "вернуться на площадь":
            p["current_scene"] = "square"
        else:
            msg_hint = "Нажми кнопку под сообщением или напиши «вернуться на площадь»." if "рекомендация" in p["inventory"] else "Нажми кнопку под сообщением или напиши: «взять рекомендацию» / «вернуться на площадь»."
            send_message(peer_id, msg_hint)
            return

    elif scene == "recruit":
        if action == "show_paper" or cmd == "показать рекомендацию":
            if "рекомендация" not in p["inventory"]:
                send_message(peer_id, "У тебя нет рекомендации! Сходи за ней в лавку у порта.")
                return
            p["points"] += 20
            p["current_scene"] = "final"
            send_message(peer_id, "Сержант проверил рекомендацию и сразу записал тебя в кадеты (+20 очков)!")
        elif action == "join_normal" or cmd == "встать в общий строй":
            p["points"] += 5
            p["current_scene"] = "final"
            send_message(peer_id, "Тебя взяли без рекомендации в обычный строй новобранцев (+5 очков).")
        elif action == "go_square" or cmd == "вернуться на площадь":
            p["current_scene"] = "square"
        else:
            send_message(peer_id, "Выбери действие кнопкой под сообщением: показать рекомендацию, встать в общий строй или вернуться на площадь.")
            return

    elif scene == "final":
        send_message(peer_id, "Сюжет уже завершён. Можешь посмотреть «статус» или написать «сброс» для нового прохождения.")
        return

    else:
        p["current_scene"] = "square"

    save_players()
    show_scene(peer_id, p)


def main():
    load_players()
    for event in longpoll.listen():
        if event.type == VkBotEventType.MESSAGE_NEW:
            msg = event.obj.get("message", {})
            peer_id = msg.get("peer_id")
            from_id = msg.get("from_id")
            text = msg.get("text", "")
            payload = parse_payload(msg.get("payload"))
            if peer_id and from_id:
                process_message(peer_id, from_id, text, payload)


if __name__ == "__main__":
    main()
