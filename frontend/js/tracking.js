/**
 * Order Tracking Timeline JS
 */
const PIPELINE_STEPS = [
  'Pending',
  'Confirmed',
  'Processing',
  'Shipped',
  'Out for Delivery',
  'Delivered',
];

document.addEventListener('DOMContentLoaded', async () => {
  ShopSphere.renderNavbar('orders');
  ShopSphere.renderFooter();

  const params = new URLSearchParams(window.location.search);
  const orderNum = params.get('order');
  if (orderNum) {
    document.getElementById('track-input').value = orderNum;
    if (ShopSphere.getToken()) {
      await fetchTracking(orderNum);
    }
  }

  document.getElementById('track-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!ShopSphere.getToken()) {
      ShopSphere.toast('Please sign in to track your order.', 'info');
      setTimeout(() => (window.location.href = '/login.html'), 700);
      return;
    }
    const val = document.getElementById('track-input').value.trim();
    if (val) await fetchTracking(val);
  });
});

async function fetchTracking(orderNumber) {
  const container = document.getElementById('tracking-result');
  try {
    const order = await ShopSphere.request(`/orders/track/${encodeURIComponent(orderNumber)}`);
    const isCancelled = order.status === 'Cancelled';
    const currentIndex = PIPELINE_STEPS.indexOf(order.status);

    const stepsHtml = isCancelled
      ? `<div class="alert alert-danger"><i class="fas fa-times-circle me-2"></i>This order was <strong>Cancelled</strong>.</div>`
      : `<div class="tracking-steps">
          ${PIPELINE_STEPS.map((st, idx) => {
            const done = idx <= currentIndex;
            return `
              <div class="tracking-step ${done ? 'completed' : ''}">
                <div class="tracking-dot">${done ? '<i class="fas fa-check"></i>' : idx + 1}</div>
                <div class="small fw-semibold">${st}</div>
              </div>`;
          }).join('')}
        </div>`;

    const historyHtml = order.status_history
      .map(
        (h) => `
      <li class="list-group-item d-flex justify-content-between align-items-start px-0">
        <div>
          <span class="badge bg-primary-subtle text-primary me-2">${ShopSphere.escapeHtml(h.status)}</span>
          <span class="small">${ShopSphere.escapeHtml(h.remarks || '')}</span>
        </div>
        <span class="small text-muted">${new Date(h.created_at).toLocaleString()}</span>
      </li>`
      )
      .join('');

    container.innerHTML = `
      <div class="ss-card-static p-4 p-lg-5">
        <div class="d-flex flex-wrap justify-content-between align-items-center border-bottom pb-3 mb-4">
          <div>
            <h4 class="fw-bold mb-1">${ShopSphere.escapeHtml(order.order_number)}</h4>
            <div class="small text-muted">Total: <strong>${ShopSphere.formatPrice(order.total_amount)}</strong> &middot; Payment: ${ShopSphere.escapeHtml(order.payment_method.toUpperCase())} (${ShopSphere.escapeHtml(order.payment_status.toUpperCase())})</div>
          </div>
          <span class="badge bg-primary fs-6 px-3 py-2">${ShopSphere.escapeHtml(order.status)}</span>
        </div>

        ${stepsHtml}

        <h6 class="fw-bold mt-4 mb-3">Status Timeline History</h6>
        <ul class="list-group list-group-flush">${historyHtml}</ul>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="alert alert-warning">${ShopSphere.escapeHtml(err.message)}</div>`;
  }
}
