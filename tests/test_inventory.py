import os
import tempfile
import pytest
from src import database
from src.inventory import add_product, record_purchase, record_sale, list_products
from src.auth import register_user, login_user, issue_token, verify_token

@pytest.fixture(autouse=True)
def isolated_db(monkeypatch, tmp_path):
    monkeypatch.setattr(database, "DB_PATH", tmp_path / "test.db")
    import src.inventory as inv
    monkeypatch.setattr(inv, "get_connection", database.get_connection)
    import src.auth as auth
    monkeypatch.setattr(auth, "get_connection", database.get_connection)
    database.init_db()
    yield

def user():
    ok,msg=register_user("tester","Password123")
    assert ok, msg
    return login_user("tester","Password123")

def test_register_login_and_jwt():
    u=user()
    assert u
    token=issue_token(u["id"],u["username"])
    assert verify_token(token)["user_id"]==u["id"]

def test_purchase_and_sale_stock_balance():
    u=user()
    add_product(u["id"],"Test item","T-1","Test",100,10,2)
    p=list_products(u["id"])[0]
    record_purchase(u["id"],p["id"],5,90)
    record_sale(u["id"],p["id"],3,120)
    assert list_products(u["id"])[0]["quantity"]==12

def test_reject_sale_above_available_stock():
    u=user()
    add_product(u["id"],"Test item","T-2","Test",100,2,1)
    p=list_products(u["id"])[0]
    with pytest.raises(ValueError):
        record_sale(u["id"],p["id"],3,120)
    assert list_products(u["id"])[0]["quantity"]==2
