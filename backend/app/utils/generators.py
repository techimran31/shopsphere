"""Python generators for memory-efficient streaming CSV reports and chunked processing."""

import csv
import io
from typing import Iterable, Iterator, List, Sequence, TypeVar

from app.models.order import Order

T = TypeVar("T")


def iter_chunks(sequence: Sequence[T], chunk_size: int = 100) -> Iterator[Sequence[T]]:
    """Yield fixed-size chunks from a sequence without copying the whole collection."""
    for start in range(0, len(sequence), chunk_size):
        yield sequence[start : start + chunk_size]


def stream_orders_csv(orders: Iterable[Order]) -> Iterator[str]:
    """Generator yielding CSV rows for orders one line at a time for StreamingResponse."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)

    writer.writerow(
        [
            "Order Number",
            "Customer Name",
            "Customer Email",
            "Status",
            "Payment Method",
            "Payment Status",
            "Subtotal",
            "Discount",
            "Shipping",
            "Total Amount",
            "Created At",
        ]
    )
    yield buffer.getvalue()
    buffer.seek(0)
    buffer.truncate(0)

    for order in orders:
        writer.writerow(
            [
                order.order_number,
                order.shipping_name,
                order.user.email if getattr(order, "user", None) else "",
                order.status,
                order.payment_method,
                order.payment_status,
                f"{order.subtotal:.2f}",
                f"{order.discount_amount:.2f}",
                f"{order.shipping_fee:.2f}",
                f"{order.total_amount:.2f}",
                order.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            ]
        )
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)
