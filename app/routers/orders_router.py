"""
RESTful Orders Resource & State Transition Router (Richardson Maturity Level 2 + 3 HATEOAS)
"""

from typing import List
from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.auth import get_current_user
from app.database import db
from app.models import (
    OrderCreate,
    OrderResponse,
    OrderStatus,
    OrderUpdate,
    StandardResponse,
)

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.get(
    "",
    response_model=List[OrderResponse],
    summary="List all orders",
    description="Retrieve all orders in the system with their respective HATEOAS hypermedia links.",
    responses={
        200: {"description": "List of orders retrieved successfully."},
        401: {"description": "Unauthorized - Missing or invalid Bearer token."},
    },
)
def list_orders(current_user: dict = Depends(get_current_user)):
    return db.get_all()


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new order",
    description="Place a new order in CREATED state. Returns representation with HATEOAS navigation links.",
    responses={
        201: {"description": "Order successfully created."},
        400: {"description": "Bad request - Invalid order items or customer details."},
        401: {"description": "Unauthorized - Bearer token missing."},
    },
)
def create_order(
    payload: OrderCreate,
    response: Response,
    current_user: dict = Depends(get_current_user),
):
    if not payload.items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Order must contain at least one item",
        )

    items_data = [item.model_dump() for item in payload.items]
    new_order = db.create(customer_name=payload.customer_name, items=items_data)

    # Set RESTful Location header to newly created resource
    response.headers["Location"] = f"/api/v1/orders/{new_order.id}"
    return new_order


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    summary="Get order details",
    description="Retrieve a single order representation by its unique identifier including valid HATEOAS transitions.",
    responses={
        200: {"description": "Order found and returned with HATEOAS links."},
        401: {"description": "Unauthorized."},
        404: {"description": "Order not found."},
    },
)
def get_order(order_id: int, current_user: dict = Depends(get_current_user)):
    order = db.get_by_id(order_id)
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found in database",
        )
    return order


@router.put(
    "/{order_id}",
    response_model=OrderResponse,
    summary="Update order information",
    description="Update customer name or line items. Only permissible when order is in CREATED state.",
    responses={
        200: {"description": "Order updated successfully."},
        400: {"description": "Invalid update data."},
        401: {"description": "Unauthorized."},
        404: {"description": "Order not found."},
        409: {"description": "Conflict - Cannot modify order after payment or shipment."},
    },
)
def update_order(
    order_id: int,
    payload: OrderUpdate,
    current_user: dict = Depends(get_current_user),
):
    existing = db.get_by_id(order_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found",
        )

    if existing.status != OrderStatus.CREATED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot update order in state '{existing.status}'. Only CREATED orders can be updated.",
        )

    if payload.customer_name is None and payload.items is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Update payload must provide customer_name or items.",
        )
    if payload.customer_name is not None and not payload.customer_name.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="customer_name must not be empty.",
        )

    items_data = (
        [item.model_dump() for item in payload.items]
        if payload.items is not None
        else None
    )

    updated = db.update(
        order_id=order_id,
        customer_name=payload.customer_name,
        items=items_data,
    )
    return updated


@router.delete(
    "/{order_id}",
    response_model=StandardResponse,
    summary="Delete an order",
    description=(
        "Delete an unpaid order. If order is already PAID or SHIPPED, "
        "returns 409 Conflict according to business invariants."
    ),
    responses={
        200: {"description": "Order deleted successfully."},
        401: {"description": "Unauthorized."},
        404: {"description": "Order not found."},
        409: {"description": "Conflict - Cannot delete paid or shipped order."},
    },
)
def delete_order(order_id: int, current_user: dict = Depends(get_current_user)):
    existing = db.get_by_id(order_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found",
        )

    # Invariant: Paid or Shipped orders must never be hard-deleted
    if existing.status in (OrderStatus.PAID, OrderStatus.SHIPPED):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot delete paid order.",
        )

    deleted = db.delete(order_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} could not be deleted",
        )

    return StandardResponse(
        message=f"Order {order_id} deleted successfully.",
        order_id=order_id,
        status="DELETED",
    )


# ==============================================================================
# HATEOAS State Transition Endpoints
# ==============================================================================

@router.post(
    "/{order_id}/pay",
    response_model=OrderResponse,
    summary="Pay for an order",
    description="Transitions order state from CREATED to PAID upon successful payment simulation.",
    responses={
        200: {"description": "Payment accepted, state updated to PAID."},
        400: {"description": "Invalid state transition (already paid or cancelled)."},
        401: {"description": "Unauthorized."},
        404: {"description": "Order not found."},
    },
)
def pay_order(order_id: int, current_user: dict = Depends(get_current_user)):
    existing = db.get_by_id(order_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found",
        )

    if existing.status == OrderStatus.PAID:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Order is already paid.",
        )

    if existing.status in (OrderStatus.SHIPPED, OrderStatus.CANCELLED):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot pay for order in state '{existing.status}'.",
        )

    updated = db.update_status(order_id, OrderStatus.PAID)
    return updated


@router.post(
    "/{order_id}/ship",
    response_model=OrderResponse,
    summary="Ship an order",
    description="Transitions order state from PAID to SHIPPED.",
    responses={
        200: {"description": "Order dispatched and state updated to SHIPPED."},
        400: {"description": "Cannot ship an unpaid or cancelled order."},
        401: {"description": "Unauthorized."},
        404: {"description": "Order not found."},
    },
)
def ship_order(order_id: int, current_user: dict = Depends(get_current_user)):
    existing = db.get_by_id(order_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found",
        )

    if existing.status == OrderStatus.CREATED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot ship unpaid order. Please complete payment first.",
        )

    if existing.status == OrderStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot ship a cancelled order.",
        )

    if existing.status == OrderStatus.SHIPPED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Order is already shipped.",
        )

    updated = db.update_status(order_id, OrderStatus.SHIPPED)
    return updated


@router.post(
    "/{order_id}/cancel",
    response_model=OrderResponse,
    summary="Cancel an order",
    description="Cancels an order if it has not yet been shipped.",
    responses={
        200: {"description": "Order state updated to CANCELLED."},
        400: {"description": "Cannot cancel shipped order."},
        401: {"description": "Unauthorized."},
        404: {"description": "Order not found."},
    },
)
def cancel_order(order_id: int, current_user: dict = Depends(get_current_user)):
    existing = db.get_by_id(order_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Order {order_id} not found",
        )

    if existing.status == OrderStatus.SHIPPED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot cancel order that has already been shipped.",
        )

    if existing.status == OrderStatus.CANCELLED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Order is already cancelled.",
        )

    updated = db.update_status(order_id, OrderStatus.CANCELLED)
    return updated


@router.post(
    "/reset-database",
    summary="Reset database to initial seed",
    description="Utility endpoint to re-seed demo orders 101 and 102 for testing.",
    include_in_schema=False,
)
def reset_database(current_user: dict = Depends(get_current_user)):
    db.reset()
    return {"message": "Database successfully reset to initial seed state."}

