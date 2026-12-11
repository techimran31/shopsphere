"""Background notification and invoice generation service."""

import html
import logging
from typing import Dict

from app.models.order import Order

logger = logging.getLogger("shopsphere.notifications")


def send_order_confirmation_notification(order_number: str, customer_email: str, total_amount: str) -> None:
    """Background task simulating asynchronous order confirmation email & push notification."""
    logger.info(
        f"[EMAIL] Order confirmation sent to {customer_email} | Order: {order_number} | Total: Rs. {total_amount}"
    )


def send_order_status_notification(order_number: str, customer_email: str, new_status: str) -> None:
    """Background task notifying customer when order status changes."""
    logger.info(
        f"[NOTIFICATION] Order {order_number} status updated to '{new_status}' for {customer_email}"
    )


def generate_invoice_html(order: Order) -> str:
    """Generate a clean, downloadable HTML invoice for an order."""
    rows_html = ""
    for idx, item in enumerate(order.items, start=1):
        rows_html += f"""
        <tr>
            <td>{idx}</td>
            <td>{html.escape(item.product_name)}</td>
            <td style="text-align:right;">Rs. {item.unit_price:.2f}</td>
            <td style="text-align:center;">{item.quantity}</td>
            <td style="text-align:right;">Rs. {item.line_total:.2f}</td>
        </tr>
        """

    txn_ref = order.payment.transaction_reference if order.payment and order.payment.transaction_reference else "N/A"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Invoice {html.escape(order.order_number)} - ShopSphere</title>
  <style>
    body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #1e293b; margin: 40px; }}
    .header {{ display: flex; justify-content: space-between; border-bottom: 2px solid #4f46e5; padding-bottom: 16px; }}
    .brand {{ font-size: 26px; font-weight: 700; color: #4f46e5; }}
    .meta {{ text-align: right; font-size: 14px; color: #475569; }}
    .section {{ margin-top: 24px; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 16px; }}
    th, td {{ border-bottom: 1px solid #e2e8f0; padding: 10px 8px; font-size: 14px; }}
    th {{ background: #f8fafc; text-align: left; color: #334155; }}
    .totals {{ margin-top: 20px; width: 320px; margin-left: auto; }}
    .totals div {{ display: flex; justify-content: space-between; padding: 6px 0; font-size: 14px; }}
    .grand {{ font-size: 18px; font-weight: 700; color: #4f46e5; border-top: 2px solid #cbd5e1; padding-top: 10px; }}
    .footer {{ margin-top: 40px; font-size: 12px; color: #64748b; text-align: center; }}
  </style>
</head>
<body>
  <div class="header">
    <div>
      <div class="brand">ShopSphere</div>
      <div>Discover More. Shop Smarter. Live Better.</div>
    </div>
    <div class="meta">
      <div><strong>Invoice #:</strong> INV-{html.escape(order.order_number)}</div>
      <div><strong>Order #:</strong> {html.escape(order.order_number)}</div>
      <div><strong>Date:</strong> {order.created_at.strftime('%Y-%m-%d %H:%M')}</div>
      <div><strong>Status:</strong> {html.escape(order.status)}</div>
    </div>
  </div>
  <div class="section">
    <strong>Billed &amp; Shipped To:</strong><br/>
    {html.escape(order.shipping_name)}<br/>
    {html.escape(order.shipping_address)}<br/>
    Phone: {html.escape(order.shipping_phone)}<br/>
    Payment Method: {html.escape(order.payment_method.upper())} ({html.escape(order.payment_status.upper())}) | Txn Ref: {html.escape(txn_ref)}
  </div>
  <table>
    <thead>
      <tr>
        <th>#</th>
        <th>Product</th>
        <th style="text-align:right;">Unit Price</th>
        <th style="text-align:center;">Qty</th>
        <th style="text-align:right;">Line Total</th>
      </tr>
    </thead>
    <tbody>
      {rows_html}
    </tbody>
  </table>
  <div class="totals">
    <div><span>Subtotal</span><span>Rs. {order.subtotal:.2f}</span></div>
    <div><span>Discount</span><span>-Rs. {order.discount_amount:.2f}</span></div>
    <div><span>Shipping</span><span>Rs. {order.shipping_fee:.2f}</span></div>
    <div class="grand"><span>Total</span><span>Rs. {order.total_amount:.2f}</span></div>
  </div>
  <div class="footer">
    Thank you for shopping with ShopSphere! This is a computer-generated invoice.
  </div>
</body>
</html>
"""
