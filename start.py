from getpass import getpass
import os
from bot import post,run

token=getpass("Токен от BotFather (ввод скрыт): ").strip()
try:
    api="https://api.telegram.org/bot"+token+"/"
    print("Откройте @"+post(api+"getMe",{})["result"]["username"]+" и отправьте /start")
    input("После отправки нажмите Enter. ")
    for u in post(api+"getUpdates",{"timeout":5})["result"]:
        m=u.get("message",{})
        if m.get("chat",{}).get("type")=="private" and m.get("text")=="/start":
            print(m["from"].get("username","без имени"),m["from"]["id"])
    uid=int(input("Введите только свой Telegram ID (проверьте имя): "))
    os.environ.update(BOT_TOKEN=token,USER_ID=str(uid))
    print("Бот запущен. Для выхода Ctrl+C.")
    run()
except Exception as e:
    print("Ошибка",type(e).__name__,"Проверьте токен, ID и доступность Telegram.")
