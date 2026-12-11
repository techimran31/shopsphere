/**
 * Checkout & Sandbox Payment Gateway Modal JS
 */
let currentPaymentSession = null;
let paymentModalInstance = null;
let idempotencyKey = `chk_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;

document.addEventListener('DOMContentLoaded', async () => {
  ShopSphere.renderNavbar();
  ShopSphere.renderFooter();

  if (!ShopSphere.getToken()) {
    window.location.href = '/login.html';
    return;
  }

  const user = ShopSphere.getUser();
  if (user) {
    document.getElementById('chk-name').value = user.full_name || '';
    document.getElementById('chk-phone').value = user.phone || '';
  }

  await Promise.all([loadCheckoutCart(), loadSavedAddresses()]);

  document.getElementById('checkout-form').addEventListener('submit', handlePlaceOrder);
});

async function loadSavedAddresses() {
  const picker = document.getElementById('saved-addresses-picker');
  try {
    const addrs = await ShopSphere.request('/auth/addresses');
    if (!addrs.length) return;
    picker.innerHTML = `<div class="small fw-semibold mb-2 text-muted">Quick-fill from saved addresses:</div>` +
      addrs.map((a, idx) => `
        <button type="button" class="btn btn-sm btn-outline-secondary me-2 mb-2" onclick='fillAddress(${JSON.stringify(a)})'>
          ${ShopSphere.escapeHtml(a.label)}: ${ShopSphere.escapeHtml(a.city)}
        </button>
      `).join('');
    // Auto-fill default address
    const def = addrs.find((a) => a.is_default) || addrs[0];
    fillAddress(def);
  } catch {
    // ignore
  }
}

function fillAddress(a) {
  document.getElementById('chk-name').value = a.recipient_name;
  document.getElementById('chk-phone').value = a.phone;
  document.getElementById('chk-address').value = `${a.street_line1}${a.street_line2 ? ', ' + a.street_line2 : ''}, ${a.city}, ${a.state} ${a.postal_code}, ${a.country}`;
}

async function loadCheckoutCart() {
  const coupon = localStorage.getItem('ss_coupon') || '';
  const query = coupon ? `?coupon_code=${encodeURIComponent(coupon)}` : '';
  try {
    const cart = await ShopSphere.request(`/cart${query}`);
    if (!cart.items.length) {
      ShopSphere.toast('Your cart is empty.', 'info');
      setTimeout(() => (window.location.href = '/products.html'), 700);
      return;
    }

    document.getElementById('checkout-summary-items').innerHTML = cart.items
      .map(
        (i) => `
      <div class="d-flex justify-content-between align-items-center small mb-2">
        <span>${ShopSphere.escapeHtml(i.product_name)} <strong>&times; ${i.quantity}</strong></span>
        <span>${ShopSphere.formatPrice(i.line_total)}</span>
      </div>`
      )
      .join('');

    document.getElementById('checkout-totals').innerHTML = `
      <div class="d-flex justify-content-between small mb-2">
        <span class="text-muted">Subtotal</span><span>${ShopSphere.formatPrice(cart.subtotal)}</span>
      </div>
      <div class="d-flex justify-content-between small mb-2 text-success">
        <span>Discount ${cart.applied_coupon ? `(${cart.applied_coupon})` : ''}</span>
        <span>-${ShopSphere.formatPrice(cart.discount_amount)}</span>
      </div>
      <div class="d-flex justify-content-between small mb-3">
        <span class="text-muted">Shipping</span>
        <span>${Number(cart.shipping_fee) === 0 ? 'FREE' : ShopSphere.formatPrice(cart.shipping_fee)}</span>
      </div>
      <div class="d-flex justify-content-between fw-bold fs-5">
        <span>Total Payable</span><span class="text-primary">${ShopSphere.formatPrice(cart.total_amount)}</span>
      </div>
    `;
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function handlePlaceOrder(e) {
  e.preventDefault();
  const btn = document.getElementById('place-order-btn');
  btn.disabled = true;
  btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Processing...';

  const paymentMethod = document.querySelector('input[name="payment_method"]:checked').value;
  const couponCode = localStorage.getItem('ss_coupon') || null;

  try {
    const order = await ShopSphere.request('/orders', {
      method: 'POST',
      body: JSON.stringify({
        shipping_name: document.getElementById('chk-name').value,
        shipping_phone: document.getElementById('chk-phone').value,
        shipping_address: document.getElementById('chk-address').value,
        payment_method: paymentMethod,
        coupon_code: couponCode,
        notes: document.getElementById('chk-notes').value || null,
        idempotency_key: idempotencyKey,
      }),
    });

    localStorage.removeItem('ss_coupon');
    ShopSphere.updateCartBadge();

    if (paymentMethod === 'cod') {
      ShopSphere.toast(`Order ${order.order_number} confirmed!`, 'success');
      setTimeout(() => (window.location.href = `/tracking.html?order=${encodeURIComponent(order.order_number)}`), 800);
      return;
    }

    // Create sandbox payment session & open modal
    const paymentSession = await ShopSphere.request('/payments/create', {
      method: 'POST',
      body: JSON.stringify({ order_id: order.id, provider: 'razorpay_sandbox' }),
    });
    currentPaymentSession = paymentSession;
    document.getElementById('pay-order-num').textContent = paymentSession.order_number;
    document.getElementById('pay-gateway-id').textContent = paymentSession.gateway_order_id;
    document.getElementById('pay-amount').textContent = ShopSphere.formatPrice(paymentSession.amount);

    paymentModalInstance = new bootstrap.Modal(document.getElementById('sandboxPaymentModal'));
    paymentModalInstance.show();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
    btn.disabled = false;
    btn.textContent = 'Place Order';
  }
}

async function completeSandboxPayment(outcome) {
  if (!currentPaymentSession) return;
  try {
    const res = await ShopSphere.request('/payments/verify', {
      method: 'POST',
      body: JSON.stringify({
        order_id: currentPaymentSession.order_id,
        gateway_order_id: currentPaymentSession.gateway_order_id,
        simulate_outcome: outcome,
      }),
    });
    if (paymentModalInstance) paymentModalInstance.hide();
    if (outcome === 'success') {
      ShopSphere.toast('Payment verified & order confirmed!', 'success');
    } else {
      ShopSphere.toast(res.message || `Payment ${outcome}.`, 'error');
    }
    setTimeout(() => (window.location.href = `/tracking.html?order=${encodeURIComponent(res.order_number)}`), 900);
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}
