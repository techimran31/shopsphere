/**
 * ShopSphere Admin Dashboard, Chart.js Analytics & Full CRUD Management
 */
const charts = {};

document.addEventListener('DOMContentLoaded', async () => {
  const user = ShopSphere.getUser();
  if (!ShopSphere.getToken() || !user || user.role !== 'admin') {
    ShopSphere.toast('Administrator access required.', 'error');
    setTimeout(() => (window.location.href = '/login.html'), 700);
    return;
  }
  const nameEl = document.getElementById('admin-user-name');
  if (nameEl) nameEl.textContent = user.full_name;

  await loadDashboardAnalytics();
  await populateCategoryDropdown();

  document.getElementById('admin-product-form').addEventListener('submit', saveAdminProduct);
  document.getElementById('admin-category-form').addEventListener('submit', createAdminCategory);
  document.getElementById('admin-coupon-form').addEventListener('submit', createAdminCoupon);
});

async function loadDashboardAnalytics() {
  try {
    const data = await ShopSphere.request('/admin/dashboard');
    const k = data.kpis;
    const kpiCards = [
      { label: 'Total Revenue', val: ShopSphere.formatPrice(k.total_revenue), icon: 'fa-indian-rupee-sign', color: 'primary' },
      { label: 'Total Orders', val: k.total_orders, icon: 'fa-shopping-bag', color: 'success' },
      { label: 'Customers', val: k.total_customers, icon: 'fa-users', color: 'info' },
      { label: 'Products', val: k.total_products, icon: 'fa-box', color: 'dark' },
      { label: 'Pending Orders', val: k.pending_orders, icon: 'fa-clock', color: 'warning' },
      { label: 'Low-Stock Items', val: k.low_stock_products, icon: 'fa-exclamation-triangle', color: 'danger' },
    ];
    document.getElementById('kpi-cards').innerHTML = kpiCards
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

    renderChart('chart-monthly-sales', 'line', data.monthly_sales.map((p) => p.label), data.monthly_sales.map((p) => p.value), 'Revenue (₹)', '#4f46e5');
    renderChart('chart-weekly-orders', 'bar', data.weekly_orders.map((p) => p.label), data.weekly_orders.map((p) => p.count), 'Orders', '#7c3aed');
    renderChart('chart-best-products', 'bar', data.best_selling_products.map((p) => p.label), data.best_selling_products.map((p) => p.count), 'Units Sold', '#10b981');
    renderChart('chart-category-sales', 'doughnut', data.category_sales.map((p) => p.label), data.category_sales.map((p) => p.value), 'Category Sales (₹)');
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

function renderChart(canvasId, type, labels, values, label, color = '#4f46e5') {
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  if (charts[canvasId]) charts[canvasId].destroy();

  const palette = ['#4f46e5', '#7c3aed', '#0ea5e9', '#10b981', '#f59e0b', '#ec4899'];
  charts[canvasId] = new Chart(ctx, {
    type,
    data: {
      labels,
      datasets: [
        {
          label,
          data: values,
          backgroundColor: type === 'doughnut' ? palette : color,
          borderColor: type === 'line' ? color : undefined,
          tension: 0.35,
          fill: type === 'line',
        },
      ],
    },
    options: { responsive: true, plugins: { legend: { display: type === 'doughnut' } } },
  });
}

async function populateCategoryDropdown() {
  const sel = document.getElementById('ap-category');
  const cats = await ShopSphere.request('/categories?include_inactive=true');
  sel.innerHTML = cats.map((c) => `<option value="${c.id}">${ShopSphere.escapeHtml(c.name)}</option>`).join('');
}

async function loadAdminProducts() {
  const tbody = document.getElementById('admin-products-tbody');
  const res = await ShopSphere.request('/products?include_inactive=true&page_size=100');
  tbody.innerHTML = res.items
    .map(
      (p) => `
    <tr>
      <td>${p.id}</td>
      <td><strong>${ShopSphere.escapeHtml(p.name)}</strong><div class="text-muted">${ShopSphere.escapeHtml(p.brand)}</div></td>
      <td><code>${ShopSphere.escapeHtml(p.sku)}</code></td>
      <td>${ShopSphere.escapeHtml(p.category_name || '')}</td>
      <td>${ShopSphere.formatPrice(p.discounted_price)}</td>
      <td>${p.stock_quantity}</td>
      <td>
        <button class="btn btn-sm btn-outline-primary me-1" onclick='editProduct(${JSON.stringify(p)})'><i class="fas fa-edit"></i></button>
        <button class="btn btn-sm btn-outline-danger" onclick="deleteProduct(${p.id})"><i class="fas fa-trash"></i></button>
      </td>
    </tr>`
    )
    .join('');
}

function editProduct(p) {
  document.getElementById('prod-form-title').textContent = `Edit Product #${p.id}`;
  document.getElementById('ap-id').value = p.id;
  document.getElementById('ap-name').value = p.name;
  document.getElementById('ap-sku').value = p.sku;
  document.getElementById('ap-brand').value = p.brand;
  document.getElementById('ap-category').value = p.category_id;
  document.getElementById('ap-price').value = p.price;
  document.getElementById('ap-discount').value = p.discount_percent;
  document.getElementById('ap-stock').value = p.stock_quantity;
  document.getElementById('ap-image').value = p.image_url || '';
  document.getElementById('ap-desc').value = p.description;
  document.getElementById('ap-featured').checked = p.is_featured;
  document.getElementById('ap-trending').checked = p.is_trending;
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

function resetProductForm() {
  document.getElementById('prod-form-title').textContent = 'Add New Product';
  document.getElementById('admin-product-form').reset();
  document.getElementById('ap-id').value = '';
}

async function saveAdminProduct(e) {
  e.preventDefault();
  try {
    let imageUrl = document.getElementById('ap-image').value.trim() || null;
    const fileInput = document.getElementById('ap-file');
    if (fileInput.files && fileInput.files[0]) {
      const fd = new FormData();
      fd.append('file', fileInput.files[0]);
      const up = await ShopSphere.request('/products/upload-image', { method: 'POST', body: fd });
      imageUrl = up.image_url;
    }

    const payload = {
      name: document.getElementById('ap-name').value,
      sku: document.getElementById('ap-sku').value,
      brand: document.getElementById('ap-brand').value,
      category_id: Number(document.getElementById('ap-category').value),
      price: Number(document.getElementById('ap-price').value),
      discount_percent: Number(document.getElementById('ap-discount').value || 0),
      stock_quantity: Number(document.getElementById('ap-stock').value || 0),
      image_url: imageUrl,
      description: document.getElementById('ap-desc').value,
      is_featured: document.getElementById('ap-featured').checked,
      is_trending: document.getElementById('ap-trending').checked,
    };

    const id = document.getElementById('ap-id').value;
    if (id) {
      await ShopSphere.request(`/products/${id}`, { method: 'PUT', body: JSON.stringify(payload) });
      ShopSphere.toast('Product updated!', 'success');
    } else {
      await ShopSphere.request('/products', { method: 'POST', body: JSON.stringify(payload) });
      ShopSphere.toast('Product created!', 'success');
    }
    resetProductForm();
    await loadAdminProducts();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function deleteProduct(id) {
  if (!confirm('Delete this product?')) return;
  try {
    await ShopSphere.request(`/products/${id}`, { method: 'DELETE' });
    ShopSphere.toast('Product deleted.', 'info');
    await loadAdminProducts();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function loadAdminCategories() {
  const cats = await ShopSphere.request('/categories?include_inactive=true');
  document.getElementById('admin-categories-tbody').innerHTML = cats
    .map(
      (c) => `
    <tr>
      <td>${c.id}</td>
      <td><strong>${ShopSphere.escapeHtml(c.name)}</strong></td>
      <td><code>${ShopSphere.escapeHtml(c.slug)}</code></td>
      <td>${c.product_count}</td>
      <td><button class="btn btn-sm btn-outline-danger" onclick="deleteCategory(${c.id})"><i class="fas fa-trash"></i></button></td>
    </tr>`
    )
    .join('');
}

async function createAdminCategory(e) {
  e.preventDefault();
  try {
    await ShopSphere.request('/categories', {
      method: 'POST',
      body: JSON.stringify({
        name: document.getElementById('ac-name').value,
        description: document.getElementById('ac-desc').value || null,
      }),
    });
    ShopSphere.toast('Category created!', 'success');
    e.target.reset();
    await loadAdminCategories();
    await populateCategoryDropdown();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function deleteCategory(id) {
  if (!confirm('Delete this category?')) return;
  try {
    await ShopSphere.request(`/categories/${id}`, { method: 'DELETE' });
    ShopSphere.toast('Category deleted.', 'info');
    await loadAdminCategories();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function loadAdminOrders() {
  const statusFilter = document.getElementById('admin-order-filter').value;
  const query = statusFilter ? `?status=${encodeURIComponent(statusFilter)}` : '';
  const orders = await ShopSphere.request(`/admin/orders${query}`);
  const statuses = ['Pending', 'Confirmed', 'Processing', 'Shipped', 'Out for Delivery', 'Delivered', 'Cancelled'];
  document.getElementById('admin-orders-tbody').innerHTML = orders
    .map(
      (o) => `
    <tr>
      <td><strong>${ShopSphere.escapeHtml(o.order_number)}</strong><div class="text-muted">${new Date(o.created_at).toLocaleDateString()}</div></td>
      <td>${ShopSphere.escapeHtml(o.shipping_name)}<div class="text-muted">${ShopSphere.escapeHtml(o.customer_email || '')}</div></td>
      <td class="fw-bold">${ShopSphere.formatPrice(o.total_amount)}</td>
      <td>${ShopSphere.escapeHtml(o.payment_method.toUpperCase())} (${ShopSphere.escapeHtml(o.payment_status)})</td>
      <td><span class="badge bg-primary">${ShopSphere.escapeHtml(o.status)}</span></td>
      <td>
        <select class="form-select form-select-sm" onchange="updateOrderStatus(${o.id}, this.value)">
          ${statuses.map((s) => `<option value="${s}" ${s === o.status ? 'selected' : ''}>${s}</option>`).join('')}
        </select>
      </td>
    </tr>`
    )
    .join('');
}

async function updateOrderStatus(orderId, newStatus) {
  try {
    await ShopSphere.request(`/admin/orders/${orderId}/status`, {
      method: 'PUT',
      body: JSON.stringify({ status: newStatus }),
    });
    ShopSphere.toast(`Order updated to ${newStatus}`, 'success');
    await loadDashboardAnalytics();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function exportOrdersCsv() {
  try {
    const csv = await ShopSphere.request('/admin/orders/export/csv');
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'shopsphere-orders-report.csv';
    a.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function loadAdminInventory() {
  const lowOnly = document.getElementById('low-stock-toggle').checked;
  const items = await ShopSphere.request(`/admin/inventory?low_stock_only=${lowOnly}`);
  document.getElementById('admin-inventory-tbody').innerHTML = items
    .map(
      (i) => `
    <tr>
      <td><code>${ShopSphere.escapeHtml(i.sku)}</code></td>
      <td>${ShopSphere.escapeHtml(i.product_name)}</td>
      <td>${ShopSphere.escapeHtml(i.category_name)}</td>
      <td class="fw-bold">${i.stock_quantity}</td>
      <td>${i.is_low_stock ? '<span class="badge bg-danger">Low Stock</span>' : '<span class="badge bg-success">Healthy</span>'}</td>
      <td>
        <div class="input-group input-group-sm" style="max-width:150px;">
          <input type="number" id="inv-${i.product_id}" class="form-control" value="${i.stock_quantity}" min="0" />
          <button class="btn btn-ss-primary" onclick="updateStock(${i.product_id})">Save</button>
        </div>
      </td>
    </tr>`
    )
    .join('');
}

async function updateStock(productId) {
  const qty = Number(document.getElementById(`inv-${productId}`).value);
  try {
    await ShopSphere.request(`/admin/inventory/${productId}`, {
      method: 'PUT',
      body: JSON.stringify({ stock_quantity: qty }),
    });
    ShopSphere.toast('Stock updated!', 'success');
    await loadAdminInventory();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function loadAdminCustomers() {
  const customers = await ShopSphere.request('/admin/customers');
  document.getElementById('admin-customers-tbody').innerHTML = customers
    .map(
      (c) => `
    <tr>
      <td><strong>${ShopSphere.escapeHtml(c.full_name)}</strong></td>
      <td>${ShopSphere.escapeHtml(c.email)}</td>
      <td>${c.orders_count}</td>
      <td>${ShopSphere.formatPrice(c.total_spent)}</td>
      <td>${c.is_active ? '<span class="badge bg-success">Active</span>' : '<span class="badge bg-secondary">Disabled</span>'}</td>
      <td>
        <button class="btn btn-sm ${c.is_active ? 'btn-outline-danger' : 'btn-outline-success'}" onclick="toggleCustomer(${c.id}, ${!c.is_active})">
          ${c.is_active ? 'Deactivate' : 'Activate'}
        </button>
      </td>
    </tr>`
    )
    .join('');
}

async function toggleCustomer(id, active) {
  try {
    await ShopSphere.request(`/admin/customers/${id}/status`, {
      method: 'PUT',
      body: JSON.stringify({ is_active: active }),
    });
    ShopSphere.toast('Customer status updated.', 'success');
    await loadAdminCustomers();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function loadAdminCoupons() {
  const coupons = await ShopSphere.request('/admin/coupons');
  document.getElementById('admin-coupons-tbody').innerHTML = coupons
    .map(
      (c) => `
    <tr>
      <td><span class="badge bg-primary">${ShopSphere.escapeHtml(c.code)}</span></td>
      <td>${ShopSphere.escapeHtml(c.discount_type)}</td>
      <td>${c.discount_value}</td>
      <td>${ShopSphere.formatPrice(c.min_order_amount)}</td>
      <td>${c.used_count}</td>
      <td><button class="btn btn-sm btn-outline-danger" onclick="deleteCoupon(${c.id})"><i class="fas fa-trash"></i></button></td>
    </tr>`
    )
    .join('');
}

async function createAdminCoupon(e) {
  e.preventDefault();
  try {
    await ShopSphere.request('/coupons', {
      method: 'POST',
      body: JSON.stringify({
        code: document.getElementById('cpn-code').value,
        discount_type: document.getElementById('cpn-type').value,
        discount_value: Number(document.getElementById('cpn-val').value),
        min_order_amount: Number(document.getElementById('cpn-min').value || 0),
        description: document.getElementById('cpn-desc').value || null,
      }),
    });
    ShopSphere.toast('Coupon created!', 'success');
    e.target.reset();
    await loadAdminCoupons();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}

async function deleteCoupon(id) {
  try {
    await ShopSphere.request(`/admin/coupons/${id}`, { method: 'DELETE' });
    ShopSphere.toast('Coupon deleted.', 'info');
    await loadAdminCoupons();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}
