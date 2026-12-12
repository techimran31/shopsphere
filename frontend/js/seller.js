/**
 * ShopSphere Seller Portal — Product Listing, Inventory & Sales Tracking
 */
document.addEventListener('DOMContentLoaded', async () => {
  const user = ShopSphere.getUser();
  if (!ShopSphere.getToken() || !user || (user.role !== 'seller' && user.role !== 'admin')) {
    ShopSphere.toast('Seller account access required.', 'error');
    setTimeout(() => (window.location.href = '/login.html'), 700);
    return;
  }

  const nameEl = document.getElementById('seller-user-name');
  if (nameEl) nameEl.textContent = user.full_name;

  await Promise.all([
    loadSellerDashboard(),
    populateSellerCategories(),
    loadSellerProducts(),
    loadSellerOrders(),
  ]);

  document.getElementById('seller-product-form').addEventListener('submit', saveSellerProduct);
});

function switchToAddProduct() {
  const tabBtn = document.querySelector('[data-bs-target="#tab-products"]');
  if (tabBtn) bootstrap.Tab.getOrCreateInstance(tabBtn).show();
  resetSellerProductForm();
}

async function loadSellerDashboard() {
  try {
    const data = await ShopSphere.request('/seller/dashboard');
    const k = data.kpis;
    const cards = [
      { label: 'My Products', val: k.total_products, icon: 'fa-box', color: 'primary' },
      { label: 'Active Listings', val: k.active_products, icon: 'fa-check-circle', color: 'success' },
      { label: 'Units Sold', val: k.total_units_sold, icon: 'fa-shopping-bag', color: 'info' },
      { label: 'Total Revenue', val: ShopSphere.formatPrice(k.total_revenue), icon: 'fa-indian-rupee-sign', color: 'dark' },
      { label: 'Orders', val: k.total_orders, icon: 'fa-receipt', color: 'warning' },
      { label: 'Low-Stock Items', val: k.low_stock_products, icon: 'fa-exclamation-triangle', color: 'danger' },
    ];
    document.getElementById('seller-kpi-cards').innerHTML = cards
      .map(
        (c) => `
      <div class="col-6 col-md-4 col-xl-2">
        <div class="ss-card-static p-3 h-100">
          <div class="d-flex justify-content-between align-items-center mb-1">
            <span class="small text-muted">${c.label}</span>
            <i class="fas ${c.icon} text-${c.color}"></i>
          </div>
          <div class="fs-5 fw-bold">${c.val}</div>
        </div>
      </div>`
      )
      .join('');
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function populateSellerCategories() {
  try {
    const cats = await ShopSphere.request('/categories');
    document.getElementById('sp-category').innerHTML = cats
      .map((c) => `<option value="${c.id}">${ShopSphere.escapeHtml(c.name)}</option>`)
      .join('');
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function loadSellerProducts() {
  const tbody = document.getElementById('seller-products-tbody');
  try {
    const items = await ShopSphere.request('/seller/products');
    if (!items.length) {
      tbody.innerHTML = '<tr><td colspan="9" class="text-center text-muted py-4">No products listed yet. Add your first product above!</td></tr>';
      return;
    }
    tbody.innerHTML = items
      .map(
        (p) => `
      <tr>
        <td>#${p.id}</td>
        <td>
          <div class="d-flex align-items-center gap-2">
            <img src="${ShopSphere.escapeHtml(p.image_url || '/assets/images/prod-headphones.svg')}" width="36" height="36" class="rounded object-fit-cover" alt="" />
            <div>
              <div class="fw-semibold">${ShopSphere.escapeHtml(p.name)}</div>
              <div class="text-muted" style="font-size:0.75rem">${ShopSphere.escapeHtml(p.brand)}</div>
            </div>
          </div>
        </td>
        <td><code>${ShopSphere.escapeHtml(p.sku)}</code></td>
        <td>${ShopSphere.escapeHtml(p.category_name || '')}</td>
        <td>
          ${ShopSphere.formatPrice(p.discounted_price)}
          ${Number(p.discount_percent) > 0 ? `<span class="badge bg-success-subtle text-success ms-1">-${Number(p.discount_percent)}%</span>` : ''}
        </td>
        <td><span class="badge ${p.stock_quantity <= 10 ? 'bg-danger-subtle text-danger' : 'bg-light text-dark'}">${p.stock_quantity}</span></td>
        <td>${p.sales_count}</td>
        <td><span class="badge ${p.is_active ? 'bg-success-subtle text-success' : 'bg-secondary-subtle text-secondary'}">${p.is_active ? 'Active' : 'Inactive'}</span></td>
        <td>
          <button class="btn btn-sm btn-light border me-1" onclick='editSellerProduct(${JSON.stringify(p).replace(/'/g, '&#39;')})' title="Edit">
            <i class="fas fa-edit"></i>
          </button>
          <button class="btn btn-sm btn-outline-danger" onclick="deleteSellerProduct(${p.id})" title="Delete">
            <i class="fas fa-trash"></i>
          </button>
        </td>
      </tr>`
      )
      .join('');
  } catch (err) {
    tbody.innerHTML = `<tr><td colspan="9" class="text-danger">${ShopSphere.escapeHtml(err.message)}</td></tr>`;
  }
}

function editSellerProduct(p) {
  document.getElementById('seller-prod-form-title').textContent = `Edit Product #${p.id}`;
  document.getElementById('sp-id').value = p.id;
  document.getElementById('sp-name').value = p.name;
  document.getElementById('sp-sku').value = p.sku;
  document.getElementById('sp-brand').value = p.brand;
  document.getElementById('sp-category').value = p.category_id;
  document.getElementById('sp-price').value = p.price;
  document.getElementById('sp-discount').value = p.discount_percent;
  document.getElementById('sp-stock').value = p.stock_quantity;
  document.getElementById('sp-image').value = p.image_url || '';
  document.getElementById('sp-desc').value = p.description;
  document.getElementById('sp-active').checked = Boolean(p.is_active);
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function resetSellerProductForm() {
  document.getElementById('seller-prod-form-title').textContent = 'Add New Product';
  document.getElementById('seller-product-form').reset();
  document.getElementById('sp-id').value = '';
  document.getElementById('sp-active').checked = true;
}

async function saveSellerProduct(e) {
  e.preventDefault();
  const id = document.getElementById('sp-id').value;
  let imageUrl = document.getElementById('sp-image').value.trim() || null;

  const fileInput = document.getElementById('sp-file');
  if (fileInput.files && fileInput.files[0]) {
    const fd = new FormData();
    fd.append('file', fileInput.files[0]);
    try {
      const uploadRes = await ShopSphere.request('/seller/products/upload-image', {
        method: 'POST',
        body: fd,
      });
      imageUrl = uploadRes.image_url;
    } catch (err) {
      ShopSphere.toast(`Image upload failed: ${err.message}`, 'error');
      return;
    }
  }

  const payload = {
    name: document.getElementById('sp-name').value,
    sku: document.getElementById('sp-sku').value,
    brand: document.getElementById('sp-brand').value,
    category_id: Number(document.getElementById('sp-category').value),
    price: Number(document.getElementById('sp-price').value),
    discount_percent: Number(document.getElementById('sp-discount').value || 0),
    stock_quantity: Number(document.getElementById('sp-stock').value),
    image_url: imageUrl,
    description: document.getElementById('sp-desc').value,
    is_active: document.getElementById('sp-active').checked,
  };

  try {
    if (id) {
      await ShopSphere.request(`/seller/products/${id}`, {
        method: 'PUT',
        body: JSON.stringify(payload),
      });
      ShopSphere.toast('Product updated!', 'success');
    } else {
      await ShopSphere.request('/seller/products', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      ShopSphere.toast('Product listed for sale!', 'success');
    }
    resetSellerProductForm();
    await Promise.all([loadSellerProducts(), loadSellerDashboard()]);
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function deleteSellerProduct(id) {
  if (!confirm('Delete this product listing?')) return;
  try {
    await ShopSphere.request(`/seller/products/${id}`, { method: 'DELETE' });
    ShopSphere.toast('Product deleted.', 'success');
    await Promise.all([loadSellerProducts(), loadSellerDashboard()]);
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function loadSellerOrders() {
  const tbody = document.getElementById('seller-orders-tbody');
  const recentTbody = document.getElementById('seller-recent-orders-tbody');
  try {
    const rows = await ShopSphere.request('/seller/orders');
    if (!rows.length) {
      const empty = '<tr><td colspan="8" class="text-center text-muted py-4">No orders for your products yet.</td></tr>';
      if (tbody) tbody.innerHTML = empty;
      if (recentTbody) recentTbody.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-3">No sales yet.</td></tr>';
      return;
    }

    if (tbody) {
      tbody.innerHTML = rows
        .map(
          (r) => `
        <tr>
          <td class="fw-semibold">${ShopSphere.escapeHtml(r.order_number)}</td>
          <td>${ShopSphere.escapeHtml(r.customer_name)}</td>
          <td>${ShopSphere.escapeHtml(r.product_name)}</td>
          <td>${r.quantity}</td>
          <td>${ShopSphere.formatPrice(r.unit_price)}</td>
          <td class="fw-semibold">${ShopSphere.formatPrice(r.line_total)}</td>
          <td><span class="badge bg-primary-subtle text-primary">${ShopSphere.escapeHtml(r.status)}</span></td>
          <td class="text-muted">${r.created_at ? new Date(r.created_at).toLocaleDateString() : ''}</td>
        </tr>`
        )
        .join('');
    }

    if (recentTbody) {
      recentTbody.innerHTML = rows
        .slice(0, 5)
        .map(
          (r) => `
        <tr>
          <td class="fw-semibold">${ShopSphere.escapeHtml(r.order_number)}</td>
          <td>${ShopSphere.escapeHtml(r.product_name)}</td>
          <td>${r.quantity}</td>
          <td class="fw-semibold">${ShopSphere.formatPrice(r.line_total)}</td>
          <td><span class="badge bg-primary-subtle text-primary">${ShopSphere.escapeHtml(r.status)}</span></td>
          <td class="text-muted">${r.created_at ? new Date(r.created_at).toLocaleDateString() : ''}</td>
        </tr>`
        )
        .join('');
    }
  } catch (err) {
    if (tbody) tbody.innerHTML = `<tr><td colspan="8" class="text-danger">${ShopSphere.escapeHtml(err.message)}</td></tr>`;
  }
}
