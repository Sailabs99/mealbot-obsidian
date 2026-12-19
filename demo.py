from bot import *
from tempfile import TemporaryDirectory
from unittest.mock import patch
import bot

def offline(c):
    t=c["text"].lower().strip(".!?")
    if t.startswith("что я"): return dict(op="diary")
    if "график" in t: return dict(op="plan")
    if t.startswith("завтра"): return dict(op="future")
    meal=next((x for x in ["обед","ужин","завтрак","перекус"] if x in t),"")
    clock=re.search(r"\d\d:\d\d",t)
    tm=clock[0] if clock else ""
    if t.startswith("перенеси"): return dict(op="move",meal=meal,time=tm)
    food=re.search(r"\b(?:ел|ела|съел|съела|покушал)(?: (.*))?$",t)
    if not food and not c["draft"]: return dict(op="other")
    v=(food[1] or "") if food else ("" if t in ("вчера","сегодня") or re.fullmatch(r"[\d.-]+",t) else t)
    return dict(op="add" if food else "more",meal=meal,time=tm,items=v.split(" и ") if v else [])

def send(root,i,text,date="2026-11-05T20:00",sender=14):
    return Bot(root,14,offline).handle({"from":{"id":sender},"chat":{"id":14,"type":"private"},
        "message_id":i,"text":text,"date":datetime.fromisoformat(date+"+03:00").timestamp()})

def seed(root):
    rows=["Сегодня на завтрак в 08:30 ел овсянку и банан","Сегодня на обед в 13:15 ел борщ",
          "Сегодня на ужин в 19:10 ел рыбу","Сегодня на завтрак в 08:20 ел омлет","Я сегодня покушал","Гречку и курицу","Что я сегодня ел?"]
    out=[]
    for i,t in enumerate(rows,1):
        out.append((t,send(root,i,t,"2026-11-04T20:00" if i<4 else "2026-11-05T14:00")))
    return out

def check(root):
    def ask(i,t,*args): return send(root,i,t,*args)
    assert send(root,1,"/today",sender=15) is None and not root.exists()
    assert "нет" in ask(1,"/today")
    assert "именно" in ask(2,"Я сегодня покушал","2026-11-04T23:59")
    assert "11-04" in ask(3,"Суп","2026-11-05T00:01")
    assert "Суп".lower() in ask(4,"Что я ел вчера?")
    assert len(read(root/"events/2026-11-04/14-2.md")["source_refs"])==2
    for i in [5,5,6]: ask(i,"Сегодня ел суп")
    assert ask(7,"/today").count("суп")==2
    assert "намерение" in ask(8,"Завтра поем суп")
    assert "день" in ask(9,"На днях ел суп")
    assert "11-02" in ask(10,"02.11.2026")
    ask(11,"Перенеси ужин на 19:30")
    assert "19:00" in ask(12,"/plan")
    ask(13,"/cancel 14-11")
    assert "19:00" in ask(14,"Какой у меня график?")
    ask(15,"Перенеси ужин на 19:30")
    ask(16,"Перенеси ужин на 20:00")
    assert "Нет" in ask(17,"/confirm 14-15")
    ask(18,"/confirm 14-16")
    assert "Нет" in ask(19,"/confirm 14-16") and "20:00" in ask(20,"/plan")
    def fail(path,data):
        if path.name=="index.md": raise OSError()
        atomic(path,data)
    try:
        with patch.object(bot,"atomic",fail): ask(21,"Сегодня ел рис")
    except OSError: pass
    assert (root/".journal").exists()
    ask(21,"Сегодня ел рис")
    assert ask(22,"/today").count("рис")==1
    assert len(list(root.glob("events/*/*.md")))==5
    print("OK")
if __name__=="__main__":
    with TemporaryDirectory() as tmp: check(Path(tmp)/"test")
    if "--chat" in sys.argv:
        root=ROOT/"sandbox"
        while (t:=input("> "))!="exit":
            print(send(root,time.time_ns(),t,datetime.now(ZoneInfo("Europe/Moscow")).isoformat()[:16]))
