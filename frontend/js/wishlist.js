/**
 * Wishlist JS
 */
document.addEventListener('DOMContentLoaded', async () => {
  ShopSphere.renderNavbar('wishlist');
  ShopSphere.renderFooter();

  if (!ShopSphere.getToken()) {
    document.getElementById('wishlist-grid').innerHTML = `
      <div class="col-12 text-center py-5 ss-card-static p-4">
        <i class="far fa-heart fa-3x text-muted mb-3"></i>
        <h5>Sign in to view your saved wishlist</h5>
        <a href="/login.html" class="btn btn-ss-primary mt-2">Sign In</a>
      </div>`;
    return;
  }

  await loadWishlist();
});

async function loadWishlist() {
  const grid = document.getElementById('wishlist-grid');
  try {
    const data = await ShopSphere.request('/wishlist');
    if (!data.items.length) {
      grid.innerHTML = `
        <div class="col-12 text-center py-5 ss-card-static p-5">
          <i class="far fa-heart fa-3x text-muted mb-3"></i>
          <h4>Your wishlist is empty</h4>
          <p class="text-muted">Tap the heart icon on any product to save it for later.</p>
          <a href="/products.html" class="btn btn-ss-primary px-4">Explore Products</a>
        </div>`;
      return;
    }

    grid.innerHTML = data.items
      .map(
        (item) => `
      <div class="col-sm-6 col-lg-3">
        <div class="ss-card h-100 d-flex flex-column">
          <div class="product-img-wrap">
            <a href="/product-details.html?id=${item.product_id}" class="d-flex align-items-center justify-content-center w-100 h-100">
              <img src="${ShopSphere.escapeHtml(item.image_url || '/assets/images/prod-headphones.svg')}" alt="${ShopSphere.escapeHtml(item.product_name)}" />
            </a>
          </div>
          <div class="p-3 d-flex flex-column flex-grow-1">
            <div class="small text-muted">${ShopSphere.escapeHtml(item.brand)}</div>
            <a href="/product-details.html?id=${item.product_id}" class="fw-semibold text-dark mb-2">${ShopSphere.escapeHtml(item.product_name)}</a>
            <div class="fw-bold text-primary mb-3">${ShopSphere.formatPrice(item.discounted_price)}</div>
            <div class="mt-auto d-flex gap-2">
              <button class="btn btn-ss-primary btn-sm flex-grow-1" ${item.in_stock ? '' : 'disabled'} onclick="moveToCart(${item.id})">
                <i class="fas fa-cart-plus me-1"></i> Move to Cart
              </button>
              <button class="btn btn-outline-danger btn-sm" onclick="removeWishlist(${item.id})" title="Remove">
                <i class="fas fa-trash"></i>
              </button>
            </div>
          </div>
        </div>
      </div>`
      )
      .join('');
  } catch (err) {
    grid.innerHTML = `<div class="col-12 text-danger">${ShopSphere.escapeHtml(err.message)}</div>`;
  }
}

async function moveToCart(itemId) {
  try {
    await ShopSphere.request(`/wishlist/${itemId}/move-to-cart`, { method: 'POST' });
    ShopSphere.toast('Moved to shopping cart!', 'success');
    ShopSphere.updateCartBadge();
    await loadWishlist();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function removeWishlist(itemId) {
  try {
    await ShopSphere.request(`/wishlist/${itemId}`, { method: 'DELETE' });
    ShopSphere.toast('Removed from wishlist.', 'info');
    await loadWishlist();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}
