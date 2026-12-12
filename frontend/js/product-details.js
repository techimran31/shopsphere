/**
 * Product Details & Customer Reviews JS
 */
let activeProductId = null;

document.addEventListener('DOMContentLoaded', async () => {
  ShopSphere.renderNavbar('shop');
  ShopSphere.renderFooter();

  const params = new URLSearchParams(window.location.search);
  activeProductId = Number(params.get('id'));
  if (!activeProductId) {
    window.location.href = '/products.html';
    return;
  }

  await loadProductDetails(activeProductId);
  await loadReviews(activeProductId);

  document.getElementById('review-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!ShopSphere.getToken()) {
      ShopSphere.toast('Please sign in to submit a review.', 'info');
      setTimeout(() => (window.location.href = '/login.html'), 700);
      return;
    }
    try {
      await ShopSphere.request(`/products/${activeProductId}/reviews`, {
        method: 'POST',
        body: JSON.stringify({
          rating: Number(document.getElementById('review-rating').value),
          title: document.getElementById('review-title').value || null,
          comment: document.getElementById('review-comment').value || null,
        }),
      });
      ShopSphere.toast('Review submitted! Thank you.', 'success');
      e.target.reset();
      await loadProductDetails(activeProductId);
      await loadReviews(activeProductId);
    } catch (err) {
      ShopSphere.toast(err.message, 'error');
    }
  });
});

async function loadProductDetails(id) {
  const container = document.getElementById('product-detail-container');
  try {
    const p = await ShopSphere.request(`/products/${id}`);
    const hasDisc = Number(p.discount_percent) > 0;
    const imgSrc = p.image_url || '/assets/images/prod-headphones.svg';
    container.innerHTML = `
      <div class="row g-4 align-items-center">
        <div class="col-md-5">
          <div class="bg-light rounded-4 p-4 text-center" style="min-height: 320px; display:flex; align-items:center; justify-content:center;">
            <img src="${ShopSphere.escapeHtml(imgSrc)}" alt="${ShopSphere.escapeHtml(p.name)}" class="img-fluid" style="max-height:260px;" />
          </div>
        </div>
        <div class="col-md-7">
          <div class="d-flex align-items-center gap-2 mb-2">
            <span class="badge bg-primary-subtle text-primary">${ShopSphere.escapeHtml(p.category_name || '')}</span>
            <span class="text-muted small">Brand: <strong>${ShopSphere.escapeHtml(p.brand)}</strong> &middot; SKU: ${ShopSphere.escapeHtml(p.sku)}</span>
          </div>
          <h1 class="h2 fw-bold mb-2">${ShopSphere.escapeHtml(p.name)}</h1>
          <div class="mb-3">
            ${ShopSphere.renderStars(p.average_rating)}
            <span class="ms-2 small text-muted">${Number(p.average_rating).toFixed(1)} (${p.review_count} reviews)</span>
          </div>
          <div class="d-flex align-items-baseline gap-3 mb-3">
            <span class="display-6 fw-bold text-primary">${ShopSphere.formatPrice(p.discounted_price)}</span>
            ${hasDisc ? `<span class="text-muted text-decoration-line-through fs-5">${ShopSphere.formatPrice(p.price)}</span>
                        <span class="badge bg-success">${Number(p.discount_percent).toFixed(0)}% OFF</span>` : ''}
          </div>
          <p class="text-secondary mb-4">${ShopSphere.escapeHtml(p.description)}</p>
          <div class="mb-4">
            ${
              p.in_stock
                ? `<span class="badge bg-success-subtle text-success px-3 py-2"><i class="fas fa-check-circle me-1"></i> In Stock (${p.stock_quantity} available)</span>`
                : `<span class="badge bg-danger-subtle text-danger px-3 py-2"><i class="fas fa-times-circle me-1"></i> Out of Stock</span>`
            }
          </div>
          <div class="d-flex flex-wrap align-items-center gap-3">
            <input type="number" id="detail-qty" class="form-control" value="1" min="1" max="${Math.max(1, p.stock_quantity)}" style="width:90px;" ${p.in_stock ? '' : 'disabled'} />
            <button class="btn btn-ss-primary px-4 py-2" ${p.in_stock ? '' : 'disabled'} onclick="addDetailToCart(${p.id})">
              <i class="fas fa-shopping-bag me-2"></i>Add to Cart
            </button>
            <button class="btn btn-dark px-4 py-2" ${p.in_stock ? '' : 'disabled'} onclick="buyDetailNow(${p.id})">
              <i class="fas fa-bolt me-2"></i>Buy Now
            </button>
            <button class="btn btn-ss-outline px-4 py-2" onclick="ShopSphere.quickAddToWishlist(${p.id})">
              <i class="far fa-heart me-2"></i>Wishlist
            </button>
          </div>
        </div>
      </div>
    `;
  } catch (err) {
    container.innerHTML = `<div class="text-danger">${ShopSphere.escapeHtml(err.message)}</div>`;
  }
}

function addDetailToCart(productId) {
  const qty = Math.max(1, Number(document.getElementById('detail-qty').value || 1));
  ShopSphere.quickAddToCart(productId, qty);
}

function buyDetailNow(productId) {
  const qty = Math.max(1, Number(document.getElementById('detail-qty').value || 1));
  ShopSphere.buyNow(productId, qty);
}

async function loadReviews(productId) {
  const list = document.getElementById('reviews-list');
  try {
    const reviews = await ShopSphere.request(`/products/${productId}/reviews`);
    if (!reviews.length) {
      list.innerHTML = '<div class="text-muted small">No reviews yet. Be the first to review!</div>';
      return;
    }
    list.innerHTML = reviews
      .map(
        (r) => `
      <div class="border-bottom pb-3 mb-3">
        <div class="d-flex justify-content-between align-items-center mb-1">
          <strong>${ShopSphere.escapeHtml(r.user_name)}</strong>
          <span class="small text-muted">${new Date(r.created_at).toLocaleDateString()}</span>
        </div>
        <div class="small mb-1">${ShopSphere.renderStars(r.rating)}</div>
        ${r.title ? `<div class="fw-semibold small">${ShopSphere.escapeHtml(r.title)}</div>` : ''}
        ${r.comment ? `<p class="text-muted small mb-0">${ShopSphere.escapeHtml(r.comment)}</p>` : ''}
      </div>`
      )
      .join('');
  } catch {
    list.innerHTML = '';
  }
}
