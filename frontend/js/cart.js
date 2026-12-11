/**
 * Database-backed Shopping Cart JS
 */
let activeCoupon = localStorage.getItem('ss_coupon') || '';

document.addEventListener('DOMContentLoaded', async () => {
  ShopSphere.renderNavbar();
  ShopSphere.renderFooter();

  if (!ShopSphere.getToken()) {
    document.getElementById('cart-content').innerHTML = `
      <div class="col-12 text-center py-5 ss-card-static p-4">
        <i class="fas fa-shopping-cart fa-3x text-muted mb-3"></i>
        <h5>Sign in to view your shopping cart</h5>
        <a href="/login.html" class="btn btn-ss-primary mt-2">Sign In</a>
      </div>`;
    return;
  }

  await loadCart();
});

async function loadCart() {
  const container = document.getElementById('cart-content');
  try {
    const query = activeCoupon ? `?coupon_code=${encodeURIComponent(activeCoupon)}` : '';
    const cart = await ShopSphere.request(`/cart${query}`);
    const badge = document.getElementById('nav-cart-count');
    if (badge) badge.textContent = String(cart.item_count || 0);

    if (!cart.items.length) {
      localStorage.removeItem('ss_coupon');
      container.innerHTML = `
        <div class="col-12 text-center py-5 ss-card-static p-5">
          <i class="fas fa-shopping-bag fa-3x text-muted mb-3"></i>
          <h4>Your cart is empty</h4>
          <p class="text-muted">Discover products you'll love and add them to your cart.</p>
          <a href="/products.html" class="btn btn-ss-primary px-4">Browse Products</a>
        </div>`;
      return;
    }

    const itemsHtml = cart.items
      .map(
        (item) => `
      <div class="ss-card-static p-3 mb-3">
        <div class="row align-items-center g-3">
          <div class="col-3 col-sm-2 text-center">
            <img src="${ShopSphere.escapeHtml(item.image_url || '/assets/images/prod-headphones.svg')}" class="img-fluid rounded" style="max-height:70px;" />
          </div>
          <div class="col-9 col-sm-4">
            <a href="/product-details.html?id=${item.product_id}" class="fw-semibold text-dark d-block">${ShopSphere.escapeHtml(item.product_name)}</a>
            <div class="small text-muted">${ShopSphere.escapeHtml(item.brand)}</div>
            <div class="small text-primary fw-semibold">${ShopSphere.formatPrice(item.discounted_price)}</div>
          </div>
          <div class="col-6 col-sm-3">
            <div class="input-group input-group-sm" style="max-width:120px;">
              <button class="btn btn-outline-secondary" onclick="updateQty(${item.id}, ${item.quantity - 1})">-</button>
              <input type="text" class="form-control text-center" value="${item.quantity}" readonly />
              <button class="btn btn-outline-secondary" onclick="updateQty(${item.id}, ${item.quantity + 1})">+</button>
            </div>
          </div>
          <div class="col-6 col-sm-3 text-end">
            <div class="fw-bold mb-1">${ShopSphere.formatPrice(item.line_total)}</div>
            <button class="btn btn-link btn-sm text-danger p-0 text-decoration-none" onclick="removeItem(${item.id})">
              <i class="fas fa-trash me-1"></i>Remove
            </button>
          </div>
        </div>
      </div>`
      )
      .join('');

    container.innerHTML = `
      <div class="col-lg-8">${itemsHtml}</div>
      <div class="col-lg-4">
        <div class="ss-card-static p-4">
          <h5 class="fw-bold mb-3">Order Summary</h5>
          <div class="input-group mb-2">
            <input type="text" id="coupon-input" class="form-control form-control-sm" placeholder="Coupon code (e.g. WELCOME10)" value="${ShopSphere.escapeHtml(activeCoupon)}" />
            <button class="btn btn-ss-outline btn-sm" onclick="applyCoupon()">Apply</button>
          </div>
          ${cart.coupon_message ? `<div class="small text-success mb-3">${ShopSphere.escapeHtml(cart.coupon_message)}</div>` : '<div class="mb-3"></div>'}
          <div class="d-flex justify-content-between small mb-2">
            <span class="text-muted">Subtotal (${cart.item_count} items)</span>
            <span>${ShopSphere.formatPrice(cart.subtotal)}</span>
          </div>
          <div class="d-flex justify-content-between small mb-2 text-success">
            <span>Discount</span>
            <span>-${ShopSphere.formatPrice(cart.discount_amount)}</span>
          </div>
          <div class="d-flex justify-content-between small mb-3">
            <span class="text-muted">Shipping</span>
            <span>${Number(cart.shipping_fee) === 0 ? '<span class="text-success fw-semibold">FREE</span>' : ShopSphere.formatPrice(cart.shipping_fee)}</span>
          </div>
          <hr />
          <div class="d-flex justify-content-between fw-bold fs-5 mb-4">
            <span>Total</span>
            <span class="text-primary">${ShopSphere.formatPrice(cart.total_amount)}</span>
          </div>
          <a href="/checkout.html" class="btn btn-ss-primary w-100 py-2">Proceed to Checkout</a>
        </div>
      </div>
    `;
  } catch (err) {
    if (activeCoupon) {
      activeCoupon = '';
      localStorage.removeItem('ss_coupon');
      ShopSphere.toast(err.message, 'error');
      await loadCart();
      return;
    }
    container.innerHTML = `<div class="col-12 text-danger">${ShopSphere.escapeHtml(err.message)}</div>`;
  }
}

async function updateQty(itemId, newQty) {
  if (newQty < 1) {
    await removeItem(itemId);
    return;
  }
  try {
    await ShopSphere.request(`/cart/items/${itemId}`, {
      method: 'PUT',
      body: JSON.stringify({ quantity: newQty }),
    });
    await loadCart();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function removeItem(itemId) {
  try {
    await ShopSphere.request(`/cart/items/${itemId}`, { method: 'DELETE' });
    ShopSphere.toast('Item removed from cart.', 'info');
    await loadCart();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function applyCoupon() {
  const code = document.getElementById('coupon-input').value.trim().toUpperCase();
  activeCoupon = code;
  if (code) localStorage.setItem('ss_coupon', code);
  else localStorage.removeItem('ss_coupon');
  await loadCart();
}
