"""Pydantic models for the REST API's request/response bodies."""
from pydantic import BaseModel, Field
from typing import Literal, Optional


class Product(BaseModel):
    name: str
    price: int = Field(gt=0)
    category: str = ""
    description: Optional[str] = None


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    price: Optional[int] = Field(None, gt=0)
    category: Optional[str] = None
    description: Optional[str] = None


class OrderItem(BaseModel):
    id: int
    variant_id: int | None = None
    colors: list[str] = Field(default_factory=list, max_length=6)
    quantity: int = Field(ge=1, le=99)


class Order(BaseModel):
    """No price or Telegram ID here: the server works out both itself."""
    init_data: str
    customer_name: str = Field(min_length=1, max_length=100)
    address: str = Field(min_length=1, max_length=500)
    postal_code: str = Field(min_length=1, max_length=20)
    phone_number: str = Field(min_length=5, max_length=20)
    items: list[OrderItem] = Field(min_length=1, max_length=50)


class StatusUpdate(BaseModel):
    status: Literal["confirmed", "rejected", "delivered"]


class Who(BaseModel):
    init_data: str
