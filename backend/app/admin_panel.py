"""Web admin at /admin. The password is ADMIN_API_TOKEN."""
import hmac

from sqladmin import Admin, ModelView
from sqladmin.authentication import AuthenticationBackend
from starlette.middleware import Middleware
from starlette.middleware.sessions import SessionMiddleware
from wtforms import SelectField, SelectMultipleField

from .catalog import COLORS
from .config import ADMIN_API_TOKEN, ADMIN_PASSWORD, APP_ENV
from .orm import Order, Product, Variant, engine


TINTS = ["neutral", "red", "blue", "yellow", "purple", "mixed"]


class Auth(AuthenticationBackend):
    def __init__(self):
        self.middlewares = [Middleware(SessionMiddleware, secret_key=ADMIN_API_TOKEN, max_age=3600 * 8,
                                       same_site="strict", https_only=APP_ENV != "development")]

    async def login(self, request) -> bool:
        password = str((await request.form()).get("password", ""))
        ok = hmac.compare_digest(password.encode(), ADMIN_PASSWORD.encode())
        if ok:
            request.session["admin"] = True
        return ok

    async def logout(self, request) -> bool:
        request.session.clear()
        return True

    async def authenticate(self, request) -> bool:
        return request.session.get("admin", False)


class ProductView(ModelView, model=Product):
    column_list = [Product.id, Product.name, Product.category, Product.price, Product.active]
    column_searchable_list = [Product.name, Product.category]
    form_columns = [Product.name, Product.category, Product.price, Product.description, Product.colors, Product.featured, Product.active]
    form_overrides = {"colors": SelectMultipleField}
    form_args = {"colors": {"choices": list(COLORS.items())}}
    can_delete = False


class VariantView(ModelView, model=Variant):
    column_list = [Variant.product, Variant.label, Variant.price, Variant.active]
    form_columns = [Variant.product, Variant.label, Variant.price, Variant.tint, Variant.active]
    form_overrides = {"tint": SelectField}
    form_args = {"tint": {"choices": TINTS}}
    can_delete = False


class OrderView(ModelView, model=Order):
    # Read only: status changes go through the bot, which notifies the customer.
    column_list = [Order.id, Order.customer_name, Order.total_price, Order.status, Order.created_at]
    can_create = can_edit = can_delete = False


def mount_admin(app) -> None:
    admin = Admin(app, engine, authentication_backend=Auth())
    for view in (ProductView, VariantView, OrderView):
        admin.add_view(view)
