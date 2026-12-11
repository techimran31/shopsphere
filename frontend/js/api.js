/**
 * ShopSphere Shared API Client, Auth State, Navbar/Footer Renderer & UI Helpers
 */
const API_BASE = '/api';

const ShopSphere = {
  getToken() {
    return localStorage.getItem('ss_token');
  },

  getUser() {
    try {
      const raw = localStorage.getItem('ss_user');
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  },

  setSession(token, user) {
    localStorage.setItem('ss_token', token);
    localStorage.setItem('ss_user', JSON.stringify(user));
  },

  clearSession() {
    localStorage.removeItem('ss_token');
    localStorage.removeItem('ss_user');
  },

  async request(path, options = {}) {
    const headers = { ...(options.headers || {}) };
    const token = this.getToken();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }
    if (!(options.body instanceof FormData) && !headers['Content-Type']) {
      headers['Content-Type'] = 'application/json';
    }

    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });

    if (res.status === 401 && !options.skipAuthRedirect) {
      this.clearSession();
    }

    const contentType = res.headers.get('content-type') || '';
    const data = contentType.includes('application/json') ? await res.json() : await res.text();

    if (!res.ok) {
      const msg = (data && data.message) || (data && data.detail) || `Request failed (${res.status})`;
      throw new Error(msg);
    }
    return data;
  },

  formatPrice(val) {
    const num = Number(val || 0);
    return `₹${num.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
  },

  renderStars(rating) {
    const r = Math.round(Number(rating || 0) * 2) / 2;
    let html = '';
    for (let i = 1; i <= 5; i++) {
      if (r >= i) html += '<i class="fas fa-star text-warning"></i>';
      else if (r >= i - 0.5) html += '<i class="fas fa-star-half-alt text-warning"></i>';
      else html += '<i class="far fa-star text-warning"></i>';
    }
    return html;
  },

  toast(message, type = 'info') {
    let container = document.getElementById('ss-toast-container');
    if (!container) {
      container = document.createElement('div');
      container.id = 'ss-toast-container';
      document.body.appendChild(container);
    }
    const el = document.createElement('div');
    el.className = `ss-toast ${type}`;
    const icon =
      type === 'success' ? 'fa-check-circle text-success' :
      type === 'error' ? 'fa-exclamation-circle text-danger' : 'fa-info-circle text-primary';
    el.innerHTML = `<i class="fas ${icon}"></i><span>${this.escapeHtml(message)}</span>`;
    container.appendChild(el);
    setTimeout(() => el.remove(), 3500);
  },

  escapeHtml(str) {
    return String(str ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  },

  async updateCartBadge() {
    const badge = document.getElementById('nav-cart-count');
    if (!badge) return;
    if (!this.getToken()) {
      badge.textContent = '0';
      return;
    }
    try {
      const cart = await this.request('/cart', { skipAuthRedirect: true });
      badge.textContent = String(cart.item_count || 0);
    } catch {
      badge.textContent = '0';
    }
  },

  async quickAddToCart(productId, qty = 1) {
    if (!this.getToken()) {
      this.toast('Please sign in to add items to your cart.', 'info');
      setTimeout(() => (window.location.href = '/login.html'), 700);
      return;
    }
    try {
      const cart = await this.request('/cart/items', {
        method: 'POST',
        body: JSON.stringify({ product_id: productId, quantity: qty }),
      });
      const badge = document.getElementById('nav-cart-count');
      if (badge) badge.textContent = String(cart.item_count || 0);
      this.toast('Added to cart!', 'success');
    } catch (err) {
      this.toast(err.message, 'error');
    }
  },

  async quickAddToWishlist(productId) {
    if (!this.getToken()) {
      this.toast('Please sign in to save items to your wishlist.', 'info');
      setTimeout(() => (window.location.href = '/login.html'), 700);
      return;
    }
    try {
      await this.request('/wishlist', {
        method: 'POST',
        body: JSON.stringify({ product_id: productId }),
      });
      this.toast('Saved to wishlist!', 'success');
    } catch (err) {
      this.toast(err.message, 'error');
    }
  },

  productCardHtml(p) {
    const hasDisc = Number(p.discount_percent) > 0;
    const imgSrc = p.image_url || '/assets/images/prod-headphones.svg';
    return `
      <div class="col-sm-6 col-lg-3">
        <div class="ss-card h-100 d-flex flex-column">
          <div class="product-img-wrap">
            ${hasDisc ? `<span class="discount-pill">-${Number(p.discount_percent).toFixed(0)}%</span>` : ''}
            <button class="wishlist-fab" title="Add to Wishlist" onclick="ShopSphere.quickAddToWishlist(${p.id})">
              <i class="far fa-heart"></i>
            </button>
            <a href="/product-details.html?id=${p.id}" class="d-flex align-items-center justify-content-center w-100 h-100">
              <img src="${this.escapeHtml(imgSrc)}" alt="${this.escapeHtml(p.name)}" />
            </a>
          </div>
          <div class="p-3 d-flex flex-column flex-grow-1">
            <div class="small text-muted mb-1">${this.escapeHtml(p.brand)} &middot; ${this.escapeHtml(p.category_name || '')}</div>
            <a href="/product-details.html?id=${p.id}" class="fw-semibold text-dark mb-2 d-block">${this.escapeHtml(p.name)}</a>
            <div class="small mb-2">
              ${this.renderStars(p.average_rating)}
              <span class="text-muted ms-1">(${p.review_count || 0})</span>
            </div>
            <div class="mt-auto">
              <div class="d-flex align-items-baseline gap-2 mb-2">
                <span class="fw-bold fs-5 text-primary">${this.formatPrice(p.discounted_price)}</span>
                ${hasDisc ? `<span class="text-muted text-decoration-line-through small">${this.formatPrice(p.price)}</span>` : ''}
              </div>
              ${
                p.in_stock
                  ? `<button class="btn btn-ss-primary w-100 btn-sm" onclick="ShopSphere.quickAddToCart(${p.id})">
                       <i class="fas fa-shopping-bag me-1"></i> Add to Cart
                     </button>`
                  : `<button class="btn btn-secondary w-100 btn-sm" disabled>Out of Stock</button>`
              }
            </div>
          </div>
        </div>
      </div>
    `;
  },

  renderNavbar(activePage = '') {
    const header = document.getElementById('ss-navbar-mount');
    if (!header) return;
    const user = this.getUser();
    const isAdmin = user && user.role === 'admin';

    header.innerHTML = `
      <nav class="navbar navbar-expand-lg ss-navbar sticky-top">
        <div class="container">
          <a class="navbar-brand ss-brand" href="/index.html">
            <i class="fas fa-globe-americas me-1"></i>ShopSphere
          </a>
          <button class="navbar-toggler" type="button" data-bs-toggle="collapse" data-bs-target="#ssMainNav">
            <span class="navbar-toggler-icon"></span>
          </button>
          <div class="collapse navbar-collapse" id="ssMainNav">
            <ul class="navbar-nav me-auto mb-2 mb-lg-0 ms-lg-3 gap-1">
              <li class="nav-item"><a class="nav-link ss-nav-link ${activePage === 'home' ? 'active' : ''}" href="/index.html">Home</a></li>
              <li class="nav-item"><a class="nav-link ss-nav-link ${activePage === 'shop' ? 'active' : ''}" href="/products.html">Shop</a></li>
              <li class="nav-item"><a class="nav-link ss-nav-link ${activePage === 'categories' ? 'active' : ''}" href="/index.html#categories">Categories</a></li>
              <li class="nav-item"><a class="nav-link ss-nav-link ${activePage === 'orders' ? 'active' : ''}" href="/orders.html">My Orders</a></li>
              <li class="nav-item"><a class="nav-link ss-nav-link ${activePage === 'wishlist' ? 'active' : ''}" href="/wishlist.html">Wishlist</a></li>
              ${isAdmin ? `<li class="nav-item"><a class="nav-link ss-nav-link text-primary fw-bold" href="/admin/index.html"><i class="fas fa-shield-alt me-1"></i>Admin</a></li>` : ''}
            </ul>
            <div class="d-flex align-items-center gap-3">
              <a href="/cart.html" class="position-relative text-dark fs-5" title="Shopping Cart">
                <i class="fas fa-shopping-cart"></i>
                <span id="nav-cart-count" class="cart-badge">0</span>
              </a>
              ${
                user
                  ? `<div class="dropdown">
                       <button class="btn btn-light border dropdown-toggle rounded-pill px-3 btn-sm fw-semibold" data-bs-toggle="dropdown">
                         <i class="fas fa-user-circle me-1 text-primary"></i>${this.escapeHtml(user.full_name.split(' ')[0])}
                       </button>
                       <ul class="dropdown-menu dropdown-menu-end shadow-sm border-0">
                         <li><a class="dropdown-item" href="/profile.html"><i class="fas fa-id-card me-2"></i>My Profile</a></li>
                         <li><a class="dropdown-item" href="/orders.html"><i class="fas fa-box me-2"></i>My Orders</a></li>
                         <li><a class="dropdown-item" href="/tracking.html"><i class="fas fa-truck me-2"></i>Track Order</a></li>
                         ${isAdmin ? `<li><a class="dropdown-item text-primary fw-semibold" href="/admin/index.html"><i class="fas fa-chart-line me-2"></i>Admin Dashboard</a></li>` : ''}
                         <li><hr class="dropdown-divider"></li>
                         <li><button class="dropdown-item text-danger" onclick="ShopSphere.logout()"><i class="fas fa-sign-out-alt me-2"></i>Logout</button></li>
                       </ul>
                     </div>`
                  : `<a href="/login.html" class="btn btn-ss-outline btn-sm px-3">Login</a>
                     <a href="/register.html" class="btn btn-ss-primary btn-sm px-3">Register</a>`
              }
            </div>
          </div>
        </div>
      </nav>
    `;
    this.updateCartBadge();
  },

  renderFooter() {
    const footer = document.getElementById('ss-footer-mount');
    if (!footer) return;
    footer.innerHTML = `
      <footer class="ss-footer">
        <div class="container">
          <div class="row g-4">
            <div class="col-lg-4">
              <h4 class="text-white fw-bold mb-2">ShopSphere</h4>
              <p class="small text-secondary mb-3">Discover More. Shop Smarter. Live Better. Your trusted destination for curated electronics, fashion, home living, and lifestyle essentials.</p>
              <div class="d-flex gap-3 fs-5">
                <a href="#"><i class="fab fa-instagram"></i></a>
                <a href="#"><i class="fab fa-twitter"></i></a>
                <a href="#"><i class="fab fa-linkedin"></i></a>
                <a href="#"><i class="fab fa-github"></i></a>
              </div>
            </div>
            <div class="col-6 col-lg-2">
              <h6 class="text-white fw-semibold mb-3">Shop</h6>
              <ul class="list-unstyled small d-flex flex-column gap-2">
                <li><a href="/products.html">All Products</a></li>
                <li><a href="/products.html?category=electronics">Electronics</a></li>
                <li><a href="/products.html?category=fashion">Fashion</a></li>
                <li><a href="/products.html?category=home-living">Home &amp; Living</a></li>
              </ul>
            </div>
            <div class="col-6 col-lg-3">
              <h6 class="text-white fw-semibold mb-3">Customer Support</h6>
              <ul class="list-unstyled small d-flex flex-column gap-2">
                <li><a href="/orders.html">Order History</a></li>
                <li><a href="/tracking.html">Track Your Order</a></li>
                <li><a href="/wishlist.html">Saved Wishlist</a></li>
                <li><a href="/profile.html">Account &amp; Privacy</a></li>
              </ul>
            </div>
            <div class="col-lg-3">
              <h6 class="text-white fw-semibold mb-3">Contact Us</h6>
              <p class="small text-secondary mb-1"><i class="fas fa-envelope me-2"></i>support@shopsphere.com</p>
              <p class="small text-secondary mb-1"><i class="fas fa-phone me-2"></i>+91 80 4567 8900</p>
              <p class="small text-secondary mb-0"><i class="fas fa-map-marker-alt me-2"></i>Bengaluru, India</p>
            </div>
          </div>
          <hr class="border-secondary my-4 opacity-25" />
          <div class="d-flex flex-wrap justify-content-between small text-secondary">
            <span>&copy; 2026 ShopSphere. All rights reserved.</span>
            <span>Privacy Policy &middot; Terms of Service</span>
          </div>
        </div>
      </footer>
    `;
  },

  async logout() {
    try {
      if (this.getToken()) {
        await this.request('/auth/logout', { method: 'POST', skipAuthRedirect: true });
      }
    } catch {
      // ignore
    }
    this.clearSession();
    window.location.href = '/login.html';
  },
};
