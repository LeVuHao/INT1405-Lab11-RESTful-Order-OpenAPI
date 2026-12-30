"""
Pydantic Schemas and Domain Models
"""

from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class OrderStatus(str, Enum):
    """Lifecycle states of an Order."""
    CREATED = "CREATED"
    PAID = "PAID"
    SHIPPED = "SHIPPED"
    CANCELLED = "CANCELLED"


class OrderItem(BaseModel):
    """Item within an order."""
    name: str = Field(..., example="Mechanical Keyboard")
    quantity: int = Field(..., gt=0, example=1)
    price: float = Field(..., gt=0, example=120.0)


class OrderCreate(BaseModel):
    """Payload to create a new order."""
    customer_name: str = Field(..., example="John Doe")
    items: List[OrderItem] = Field(..., min_length=1)


class OrderUpdate(BaseModel):
    """Payload to update an existing order (only allowed in CREATED state)."""
    customer_name: Optional[str] = Field(None, example="John Doe Updated")
    items: Optional[List[OrderItem]] = Field(None, min_length=1)


class HATEOASLink(BaseModel):
    """Hypermedia navigation link according to HATEOAS."""
    href: str = Field(..., example="/api/v1/orders/102")
    method: str = Field(..., example="GET")
    title: Optional[str] = Field(None, example="Get order details")


class OrderResponse(BaseModel):
    """Order representation including HATEOAS _links."""
    id: int = Field(..., example=102)
    customer_name: str = Field(..., example="John Doe")
    items: List[OrderItem]
    total_amount: float = Field(..., example=120.0)
    status: OrderStatus = Field(..., example=OrderStatus.CREATED)
    created_at: str = Field(..., example="2026-11-17T08:30:00Z")
    links: Dict[str, HATEOASLink] = Field(..., alias="_links")

    class Config:
        populate_by_name = True


class LoginRequest(BaseModel):
    """User credentials for authentication."""
    username: str = Field(..., example="admin")
    password: str = Field(..., example="password123")


class TokenResponse(BaseModel):
    """JWT Token response."""
    access_token: str
    token_type: str = "Bearer"
    username: str


class StandardResponse(BaseModel):
    """Generic message response."""
    message: str
    order_id: Optional[int] = None
    status: Optional[str] = None

