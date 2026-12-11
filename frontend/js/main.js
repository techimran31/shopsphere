/**
 * Homepage logic: Categories, Featured, Trending, Coupons, Newsletter
 */
document.addEventListener('DOMContentLoaded', async () => {
  ShopSphere.renderNavbar('home');
  ShopSphere.renderFooter();

  await Promise.all([
    loadCategories(),
    loadFeatured(),
    loadTrending(),
    loadOffers(),
  ]);

  const newsletterForm = document.getElementById('newsletter-form');
  if (newsletterForm) {
    newsletterForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const emailInput = document.getElementById('newsletter-email');
      try {
        const res = await ShopSphere.request('/newsletter/subscribe', {
          method: 'POST',
          body: JSON.stringify({ email: emailInput.value }),
        });
        ShopSphere.toast(res.message, 'success');
        emailInput.value = '';
      } catch (err) {
        ShopSphere.toast(err.message, 'error');
      }
    });
  }
});

async function loadCategories() {
  const grid = document.getElementById('categories-grid');
  try {
    const categories = await ShopSphere.request('/categories');
    grid.innerHTML = categories
      .map(
        (c) => `
      <div class="col-6 col-md-4 col-lg-2">
        <a href="/products.html?category=${encodeURIComponent(c.slug)}" class="ss-card category-card d-block text-dark h-100">
          <img src="${ShopSphere.escapeHtml(c.image_url || '/assets/images/cat-electronics.svg')}" alt="${ShopSphere.escapeHtml(c.name)}" />
          <div class="fw-semibold">${ShopSphere.escapeHtml(c.name)}</div>
          <div class="text-muted small">${c.product_count} items</div>
        </a>
      </div>`
      )
      .join('');
  } catch (err) {
    grid.innerHTML = `<div class="col-12 text-danger small">${ShopSphere.escapeHtml(err.message)}</div>`;
  }
}

async function loadFeatured() {
  const grid = document.getElementById('featured-grid');
  try {
    const res = await ShopSphere.request('/products?featured=true&page_size=4');
    grid.innerHTML = res.items.map((p) => ShopSphere.productCardHtml(p)).join('');
  } catch (err) {
    grid.innerHTML = `<div class="col-12 text-danger small">${ShopSphere.escapeHtml(err.message)}</div>`;
  }
}

async function loadTrending() {
  const grid = document.getElementById('trending-grid');
  try {
    const res = await ShopSphere.request('/products?trending=true&page_size=4');
    grid.innerHTML = res.items.map((p) => ShopSphere.productCardHtml(p)).join('');
  } catch (err) {
    grid.innerHTML = `<div class="col-12 text-danger small">${ShopSphere.escapeHtml(err.message)}</div>`;
  }
}

async function loadOffers() {
  const container = document.getElementById('coupons-list');
  try {
    const coupons = await ShopSphere.request('/coupons');
    if (!coupons.length) {
      container.innerHTML = '<div class="col-12 text-muted small">Check back soon for new offers!</div>';
      return;
    }
    container.innerHTML = coupons
      .slice(0, 3)
      .map(
        (c) => `
      <div class="col-md-4">
        <div class="bg-white rounded-3 p-3 border h-100 d-flex flex-column justify-content-between">
          <div>
            <div class="d-flex justify-content-between align-items-center mb-1">
              <span class="badge bg-primary-subtle text-primary fw-bold">${ShopSphere.escapeHtml(c.code)}</span>
              <button class="btn btn-link btn-sm p-0 text-decoration-none" onclick="navigator.clipboard.writeText('${ShopSphere.escapeHtml(c.code)}'); ShopSphere.toast('Copied ${ShopSphere.escapeHtml(c.code)}!', 'success');">
                <i class="far fa-copy"></i>
              </button>
            </div>
            <div class="small text-muted">${ShopSphere.escapeHtml(c.description || '')}</div>
          </div>
          <div class="mt-2 small fw-semibold text-dark">Min order: ${ShopSphere.formatPrice(c.min_order_amount)}</div>
        </div>
      </div>`
      )
      .join('');
  } catch {
    container.innerHTML = '';
  }
}
