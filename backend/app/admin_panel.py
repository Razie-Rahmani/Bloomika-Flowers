"""Web admin at /admin. The password is ADMIN_API_TOKEN."""
import hmac

from markupsafe import Markup
from sqladmin import Admin, ModelView
from sqladmin.authentication import AuthenticationBackend
from starlette.middleware import Middleware
from starlette.middleware.sessions import SessionMiddleware

from .config import ADMIN_API_TOKEN, ADMIN_PASSWORD, APP_ENV
from .db import _set
from .orm import Order, Product, Variant, engine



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


class SoftDelete(ModelView):
    async def delete_model(self, request, pk) -> None:
        _set(self.model, int(pk), active=False)  # old orders keep working


class ProductView(SoftDelete, model=Product):
    column_list = [Product.id, Product.name, Product.price, Product.image_mimetype, Product.active]
    column_labels = {Product.image_mimetype: "Photo"}
    column_formatters = {Product.image_mimetype: lambda p, a: Markup(
        f'<img src="/products/{int(p.id)}/photo" width="48">') if p.image_mimetype else "-"}
    column_searchable_list = [Product.name]
    form_columns = [Product.name, Product.price, Product.description, Product.featured, Product.active]


class VariantView(SoftDelete, model=Variant):
    column_list = [Variant.id, Variant.product, Variant.label, Variant.price, Variant.active]
    form_columns = [Variant.product, Variant.label, Variant.price, Variant.active]


class OrderView(ModelView, model=Order):
    # Read only: status changes go through the bot, which notifies the customer.
    column_list = [Order.id, Order.customer_name, Order.total_price, Order.status, Order.created_at]
    can_create = can_edit = can_delete = False


def mount_admin(app) -> None:
    admin = Admin(app, engine, authentication_backend=Auth())
    for view in (ProductView, VariantView, OrderView):
        admin.add_view(view)
