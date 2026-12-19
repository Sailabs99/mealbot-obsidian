import tkinter as tk
from tkinter import ttk
import secrets, threading, queue, os, time, re
from urllib.error import HTTPError
from bot import Bot, ROOT, post, read
from pathlib import Path

events=queue.Queue()
window=tk.Tk()
window.title("Дневник питания • Telegram и Ollama")
window.geometry("625x390")
panel=ttk.Frame(window,padding=24)
panel.pack(fill="both",expand=True)
ttk.Label(panel,text="Подключение Telegram",font=("Segoe UI",16,"bold")).pack(anchor="w")
ttk.Label(panel,text="Вставьте токен от @BotFather. Он останется в памяти до закрытия окна.").pack(anchor="w",pady=10)
token=ttk.Entry(panel,show="•",font=("Segoe UI",12))
token.pack(fill="x")
def paste():
    try:
        v=window.clipboard_get().strip()
        if re.fullmatch(r"[0-9]+:[a-zA-Z0-9_-]+",v):
            token.delete(0,"end")
            token.insert(0,v)
        else: status.set("Скопируйте только токен целиком.")
    except tk.TclError: status.set("Буфер обмена пуст.")
row=ttk.Frame(panel)
row.pack(fill="x",pady=12)
btn=ttk.Button(row,text="Вставить токен",command=paste)
btn.pack(side="left")
status=tk.StringVar(value="После подключения здесь появится команда для привязки аккаунта.")
ttk.Label(panel,textvariable=status,wraplength=565,font=("Segoe UI",11)).pack(anchor="w",pady=6)
code=tk.StringVar()
entry=ttk.Entry(panel,textvariable=code,state="readonly",font=("Consolas",13))
entry.pack(fill="x",pady=6)
def copy():
    if code.get():
        window.clipboard_clear()
        window.clipboard_append(code.get())
copy_btn=ttk.Button(panel,text="Скопировать команду",command=copy)
copy_btn.pack(anchor="w")
def send(kind,msg): events.put((kind,msg))
def worker(secret):
    base="https://api.telegram.org/bot"+secret+"/"
    try:
        name=post(base+"getMe",{},18)["result"]["username"]
        phrase="/start "+secrets.token_hex(8)
        send("code",phrase)
        send("status",f"Откройте @{name} в Telegram. Скопируйте команду ниже и отправьте её в личный чат бота.")
        uid=None
        folder=ROOT/"personal"
        if (folder/"profile.md").exists(): uid=read(folder/"profile.md")["user_id"]
        offset=0
        ready=False
        while not ready:
            for u in post(base+"getUpdates",dict(offset=offset,timeout=20,allowed_updates=["message"]))["result"]:
                offset=u["update_id"]+1
                m=u.get("message",{})
                if m.get("text")==phrase and m["chat"]["type"]=="private" and (uid is None or uid==m["from"]["id"]):
                    uid=m["from"]["id"]
                    ready=True
                    break
        bot=Bot(folder,uid)
        bot.init()
        send("code","")
        send("ready",f"@{name} подключён. В Telegram отправьте /help или /plan. Не закрывайте окно, пока пользуетесь ботом.")
        while True:
            try:
                for u in post(base+"getUpdates",dict(offset=offset,timeout=20,allowed_updates=["message"]))["result"]:
                    m=u.get("message")
                    if m:
                        send("status",f"@{name} • Обработка сообщения…")
                        reply=bot.handle(m)
                        if reply:
                            for i in range(0,len(reply),3900):
                                post(base+"sendMessage",dict(chat_id=m["chat"]["id"],text=reply[i:i+3900]))
                        send("status",f"@{name} работает. Оставьте это окно открытым.")
                    offset=u["update_id"]+1
            except Exception as exc:
                send("status",f"Ошибка {type(exc).__name__}. Проверьте Ollama и Telegram. Повтор через 5 секунд.")
                time.sleep(5)
    except HTTPError as exc: send("retry",f"Ошибка HTTP {exc.code}. Проверьте токен и отсутствие второго экземпляра бота.")
    except Exception as exc: send("retry","Ошибка подключения "+type(exc).__name__+". Проверьте интернет и повторите.")
def start():
    secret=token.get().strip()
    if not re.fullmatch(r"[0-9]+:[a-zA-Z0-9_-]+",secret):
        status.set("Проверьте токен от BotFather.")
        return
    token.delete(0,"end")
    for w in [btn,connect,token]:w.configure(state="disabled")
    status.set("Проверка соединения с Telegram…")
    threading.Thread(target=worker,args=(secret,),daemon=True).start()
connect=ttk.Button(row,text="Подключить",command=start)
connect.pack(side="left",padx=10)
def tick():
    while not events.empty():
        kind,msg=events.get()
        if kind=="code": code.set(msg)
        else: status.set(msg)
        if kind=="ready":
            copy_btn.configure(text="Открыть папку personal",command=lambda:os.startfile(ROOT/"personal"))
        if kind=="retry":
            code.set("")
            for w in [btn,connect,token]:w.configure(state="normal")
    window.after(150,tick)
tick()
token.focus_set()
window.mainloop()
