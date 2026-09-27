from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field, model_validator, ConfigDict


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Login(Schema):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=128)


class ItemInput(Schema):
    product_id: str
    quantity: int = Field(ge=1, le=50)
    notes: str = Field(default="", max_length=300)


class OrderInput(Schema):
    name: str = Field(min_length=2, max_length=120)
    mode: Literal["table", "pickup", "delivery"]
    table_id: str | None = None
    tab_id: str | None = None
    address: str = Field(default="", max_length=300)
    payment_method: Literal["pix", "card", "cash"]
    items: list[ItemInput] = Field(min_length=1, max_length=30)
    version: int | None = None

    @model_validator(mode="after")
    def location(self):
        if self.mode == "table" and not self.table_id:
            raise ValueError("Selecione uma mesa.")
        if self.mode == "delivery" and len(self.address) < 8:
            raise ValueError("Informe o endereço completo para entrega.")
        return self


class Transition(Schema):
    status: Literal["preparing", "ready", "delivering", "delivered", "cancelled"]
    version: int
    reason: str = Field(min_length=3, max_length=300)


class Reason(Schema):
    reason: str = Field(min_length=3, max_length=300)


class RecipeInput(Schema):
    ingredient_id: str
    quantity: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    unit: Literal["un", "g", "ml"]


class ProductInput(Schema):
    name: str = Field(min_length=2, max_length=120)
    category_id: str
    description: str = Field(default="", max_length=600)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    image: str = Field(default="/images/burger.svg", pattern=r"^(https://|/images/)", max_length=500)
    active: bool = True
    recipes: list[RecipeInput] = Field(min_length=1)


class CategoryInput(Schema):
    name: str = Field(min_length=2, max_length=100)
    active: bool = True


class IngredientInput(Schema):
    name: str = Field(min_length=2, max_length=120)
    unit: Literal["un", "g", "ml"]
    minimum: Decimal = Field(ge=0, max_digits=14, decimal_places=3)
    active: bool = True


class SupplierInput(Schema):
    name: str = Field(min_length=2, max_length=120)
    cnpj: str = Field(min_length=14, max_length=30)
    phone: str = Field(default="", max_length=30)
    email: str = Field(default="", max_length=160)
    active: bool = True
    ingredient_ids: list[str] = []


class EmployeeInput(Schema):
    name: str = Field(min_length=2, max_length=120)
    username: str = Field(min_length=3, max_length=80, pattern=r"^[a-zA-Z0-9._-]+$")
    password: str | None = Field(default=None, min_length=12, max_length=128)
    role: Literal["manager", "service", "kitchen", "stock"]
    phone: str = Field(default="", max_length=30)
    email: str = Field(default="", max_length=160)
    active: bool = True


class StockInput(Reason):
    quantity: Decimal = Field(max_digits=14, decimal_places=3)


class PaymentInput(Schema):
    method: Literal["pix", "card", "cash"]
    outcome: Literal["paid", "pending", "failed"] = "paid"


class TabInput(Schema):
    name: str = Field(min_length=2, max_length=120)
    table_id: str | None = None


class ExternalInput(OrderInput):
    external_id: str = Field(min_length=3, max_length=120)
    provider: Literal["ifood", "99food"]
