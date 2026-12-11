/**
 * Customer Order History, Cancellation & Invoice Download JS
 */
document.addEventListener('DOMContentLoaded', async () => {
  ShopSphere.renderNavbar('orders');
  ShopSphere.renderFooter();

  if (!ShopSphere.getToken()) {
    document.getElementById('orders-list').innerHTML = `
      <div class="text-center py-5 ss-card-static p-4">
        <i class="fas fa-box-open fa-3x text-muted mb-3"></i>
        <h5>Sign in to view your order history</h5>
        <a href="/login.html" class="btn btn-ss-primary mt-2">Sign In</a>
      </div>`;
    return;
  }

  await loadOrders();
});

async function loadOrders() {
  const container = document.getElementById('orders-list');
  try {
    const orders = await ShopSphere.request('/orders');
    if (!orders.length) {
      container.innerHTML = `
        <div class="text-center py-5 ss-card-static p-5">
          <h4>No orders placed yet</h4>
          <p class="text-muted">Start shopping and your orders will appear here.</p>
          <a href="/products.html" class="btn btn-ss-primary">Shop Now</a>
        </div>`;
      return;
    }

    const cancellable = ['Pending', 'Confirmed', 'Processing'];
    container.innerHTML = orders
      .map((o) => {
        const statusColor =
          o.status === 'Delivered' ? 'success' :
          o.status === 'Cancelled' ? 'danger' : 'primary';
        const itemsHtml = o.items
          .map((i) => `<li class="small">${ShopSphere.escapeHtml(i.product_name)} &times; ${i.quantity} — <strong>${ShopSphere.formatPrice(i.line_total)}</strong></li>`)
          .join('');
        return `
          <div class="ss-card-static p-4 mb-3">
            <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 border-bottom pb-3 mb-3">
              <div>
                <div class="fw-bold fs-5">${ShopSphere.escapeHtml(o.order_number)}</div>
                <div class="small text-muted">Placed on ${new Date(o.created_at).toLocaleString()}</div>
              </div>
              <div class="d-flex align-items-center gap-2">
                <span class="badge bg-${statusColor} px-3 py-2">${ShopSphere.escapeHtml(o.status)}</span>
                <span class="badge bg-light text-dark border px-3 py-2">Pay: ${ShopSphere.escapeHtml(o.payment_status.toUpperCase())}</span>
              </div>
            </div>
            <div class="row g-3 align-items-center">
              <div class="col-md-7">
                <ul class="mb-2 ps-3">${itemsHtml}</ul>
                <div class="small text-muted"><i class="fas fa-map-marker-alt me-1"></i>${ShopSphere.escapeHtml(o.shipping_address)}</div>
              </div>
              <div class="col-md-5 text-md-end">
                <div class="fs-5 fw-bold text-primary mb-2">Total: ${ShopSphere.formatPrice(o.total_amount)}</div>
                <div class="d-flex flex-wrap justify-content-md-end gap-2">
                  <a href="/tracking.html?order=${encodeURIComponent(o.order_number)}" class="btn btn-sm btn-ss-primary">
                    <i class="fas fa-truck me-1"></i>Track
                  </a>
                  <button class="btn btn-sm btn-ss-outline" onclick="downloadInvoice(${o.id}, '${ShopSphere.escapeHtml(o.order_number)}')">
                    <i class="fas fa-file-invoice me-1"></i>Invoice
                  </button>
                  ${
                    cancellable.includes(o.status)
                      ? `<button class="btn btn-sm btn-outline-danger" onclick="cancelOrder(${o.id})">Cancel</button>`
                      : ''
                  }
                </div>
              </div>
            </div>
          </div>`;
      })
      .join('');
  } catch (err) {
    container.innerHTML = `<div class="text-danger">${ShopSphere.escapeHtml(err.message)}</div>`;
  }
}

async function cancelOrder(orderId) {
  if (!confirm('Are you sure you want to cancel this order?')) return;
  try {
    await ShopSphere.request(`/orders/${orderId}/cancel`, { method: 'PUT' });
    ShopSphere.toast('Order cancelled and inventory restored.', 'info');
    await loadOrders();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function downloadInvoice(orderId, orderNumber) {
  try {
    const html = await ShopSphere.request(`/orders/${orderId}/invoice`);
    const blob = new Blob([html], { type: 'text/html' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Invoice-${orderNumber}.html`;
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}
