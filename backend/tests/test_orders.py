import os,sys,time,hmac,hashlib,json,tempfile
from pathlib import Path
from urllib.parse import urlencode
os.environ.update(BOT_TOKEN="1:abc",ADMIN_ID="1",WEBHOOK_URL="https://x/webhook",WEBHOOK_SECRET="s",DATABASE_URL="sqlite:///"+tempfile.mkdtemp()+"/t.db",ADMIN_API_TOKEN="t",SHOP_FRONTEND_URL="https://f.example/a")
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ["ADMIN_PASSWORD"]="p"; os.environ["APP_ENV"]="development"
from app import db
from app.orm import Session, Variant
db.init_db()
db.create_product("Pen",100,"Stationery")
from fastapi.testclient import TestClient
from app.main import app
def sign(age=0,token="1:abc"):
    d={"auth_date":str(int(time.time())-age),"user":json.dumps({"id":5,"first_name":"a"})}
    k=hmac.new(b"WebAppData",token.encode(),hashlib.sha256).digest()
    d["hash"]=hmac.new(k,"\n".join(f"{x}={d[x]}" for x in sorted(d)).encode(),hashlib.sha256).hexdigest()
    return urlencode(d)
c=TestClient(app)
def o(i,pid=1): return c.post("/orders/",json=dict(init_data=i,customer_name="a",address="b",postal_code="1",phone_number="12345",items=[{"id":pid,"quantity":3}],total_price=1))


def test_server_sets_price():
    r = o(sign())
    assert r.status_code == 200 and r.json()["total_price"] == 300


def test_bad_requests_rejected():
    assert [o(i).status_code for i in ("junk", sign(token="2:zz"), sign(90000))] == [401] * 3
    assert o(sign(), 9).status_code == 400
    assert c.post("/webhook", json={}).status_code == 401


def test_variants():
    pid = db.create_product("Rose", 500, "Flowers")
    with Session.begin() as s:
        v = Variant(product_id=pid, label="12 stems", price=900)
        s.add(v)
    def order(**item):
        return c.post("/orders/", json=dict(init_data=sign(), customer_name="a", address="b",
                      postal_code="1", phone_number="12345", items=[{"id": pid, "quantity": 2, **item}]))
    assert order().status_code == 400
    r = order(variant_id=v.id)
    assert r.json()["total_price"] == 1800
    assert db.get_order(r.json()["order_id"])["items"] == {"Rose - 12 stems": 2}


def test_admin_needs_login_and_works():
    assert c.get("/admin/", follow_redirects=False).status_code == 302
    c.post("/admin/login", data={"username": "a", "password": "p"})
    for page in ("product/list", "variant/list", "variant/create", "order/list"):
        assert c.get("/admin/" + page).status_code == 200


def test_bad_images_are_rejected():
    assert not db.save_product_image(1, b"not an image", "image/png")
    assert db.save_product_image(1, b"\x89PNG....", "image/png")
    tag = c.get("/products/1/photo").headers["etag"]
    assert c.get("/products/1/photo", headers={"If-None-Match": tag}).status_code == 304


def test_bot_state_survives_restart():
    import asyncio
    from aiogram.fsm.storage.base import StorageKey
    from app.bot.storage import DbStorage
    key = StorageKey(bot_id=1, chat_id=2, user_id=3)
    asyncio.run(DbStorage().set_data(key, {"new_name": "Rose"}))
    assert asyncio.run(DbStorage().get_data(key)) == {"new_name": "Rose"}


def test_forms_and_colors():
    from app.security import _hits
    _hits.clear()  # earlier tests used up the order rate limit
    pid = db.create_product("Lily", 100, "Flowers")
    db.set_form_price(pid, "تک شاخه", 100); db.set_form_price(pid, "دسته گل", 900)
    for v in db.get_product(pid)["variants"]:
        db.toggle_color(v["id"], "red"); db.toggle_color(v["id"], "blue")
    single, bouquet = [v["id"] for v in db.get_product(pid)["variants"]]
    def order(variant, colors):
        return c.post("/orders/", json=dict(init_data=sign(), customer_name="a", address="b", postal_code="1",
            phone_number="12345", items=[{"id": pid, "variant_id": variant, "colors": colors, "quantity": 1}])).status_code
    assert order(bouquet, ["red", "blue"]) == 400
    assert order(bouquet, ["blue"]) == 200
    assert order(single, ["red", "blue"]) == 400
    assert order(single, ["yellow"]) == 400
    assert order(single, ["red"]) == 200
    assert c.get(f"/admin/product/edit/{pid}").status_code == 200
