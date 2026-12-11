/**
 * Shop page: search, category/price/stock filters, sorting, and pagination
 */
let currentPage = 1;

document.addEventListener('DOMContentLoaded', async () => {
  ShopSphere.renderNavbar('shop');
  ShopSphere.renderFooter();

  await loadFilterCategories();

  const params = new URLSearchParams(window.location.search);
  if (params.get('category')) document.getElementById('filter-category').value = params.get('category');
  if (params.get('search')) document.getElementById('filter-search').value = params.get('search');
  if (params.get('sort_by')) document.getElementById('sort-select').value = params.get('sort_by');

  document.getElementById('apply-filters-btn').addEventListener('click', () => {
    currentPage = 1;
    fetchAndRenderProducts();
  });
  document.getElementById('reset-filters-btn').addEventListener('click', () => {
    document.getElementById('filter-search').value = '';
    document.getElementById('filter-category').value = '';
    document.getElementById('filter-min-price').value = '';
    document.getElementById('filter-max-price').value = '';
    document.getElementById('filter-in-stock').checked = false;
    document.getElementById('sort-select').value = 'newest';
    currentPage = 1;
    fetchAndRenderProducts();
  });
  document.getElementById('sort-select').addEventListener('change', () => {
    currentPage = 1;
    fetchAndRenderProducts();
  });
  document.getElementById('filter-search').addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      currentPage = 1;
      fetchAndRenderProducts();
    }
  });

  await fetchAndRenderProducts();
});

async function loadFilterCategories() {
  const sel = document.getElementById('filter-category');
  try {
    const cats = await ShopSphere.request('/categories');
    cats.forEach((c) => {
      const opt = document.createElement('option');
      opt.value = c.slug;
      opt.textContent = `${c.name} (${c.product_count})`;
      sel.appendChild(opt);
    });
  } catch {
    // ignore
  }
}

async function fetchAndRenderProducts() {
  const grid = document.getElementById('products-grid');
  const countEl = document.getElementById('results-count');
  const query = new URLSearchParams();

  const search = document.getElementById('filter-search').value.trim();
  const catSlug = document.getElementById('filter-category').value;
  const minP = document.getElementById('filter-min-price').value;
  const maxP = document.getElementById('filter-max-price').value;
  const inStock = document.getElementById('filter-in-stock').checked;
  const sortBy = document.getElementById('sort-select').value;

  if (search) query.set('search', search);
  if (catSlug) query.set('category_slug', catSlug);
  if (minP) query.set('min_price', minP);
  if (maxP) query.set('max_price', maxP);
  if (inStock) query.set('in_stock_only', 'true');
  query.set('sort_by', sortBy);
  query.set('page', String(currentPage));
  query.set('page_size', '8');

  try {
    const data = await ShopSphere.request(`/products?${query.toString()}`);
    countEl.textContent = `Showing ${data.items.length} of ${data.total} products`;
    if (!data.items.length) {
      grid.innerHTML = `<div class="col-12 text-center py-5 text-muted">No products match your filters.</div>`;
    } else {
      grid.innerHTML = data.items.map((p) => ShopSphere.productCardHtml(p)).join('');
    }
    renderPagination(data.page, data.total_pages);
  } catch (err) {
    grid.innerHTML = `<div class="col-12 text-danger">${ShopSphere.escapeHtml(err.message)}</div>`;
  }
}

function renderPagination(page, totalPages) {
  const ul = document.getElementById('pagination');
  if (totalPages <= 1) {
    ul.innerHTML = '';
    return;
  }
  let html = '';
  for (let i = 1; i <= totalPages; i++) {
    html += `<li class="page-item ${i === page ? 'active' : ''}">
      <button class="page-link" onclick="goToPage(${i})">${i}</button>
    </li>`;
  }
  ul.innerHTML = html;
}

function goToPage(p) {
  currentPage = p;
  fetchAndRenderProducts();
  window.scrollTo({ top: 0, behavior: 'smooth' });
}
