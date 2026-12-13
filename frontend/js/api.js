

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
    const data = contentType.includes('application/json')
      ? await res.json()
      : await res.text();

    if (!res.ok) {
      const msg =
        (data && data.message) ||
        (data && data.detail) ||
        `Request failed (${res.status})`;

      throw new Error(msg);
    }

    return data;
  },

  formatPrice(val) {
    const num = Number(val || 0);

    return `₹${num.toLocaleString('en-IN', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;
  },

  renderStars(rating) {
    const r = Math.round(Number(rating || 0) * 2) / 2;
    let html = '';

    for (let i = 1; i <= 5; i++) {
      if (r >= i) {
        html += '<i class="fas fa-star text-warning"></i>';
      } else if (r >= i - 0.5) {
        html += '<i class="fas fa-star-half-alt text-warning"></i>';
      } else {
        html += '<i class="far fa-star text-warning"></i>';
      }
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
      type === 'success'
        ? 'fa-check-circle text-success'
        : type === 'error'
          ? 'fa-exclamation-circle text-danger'
          : 'fa-info-circle text-primary';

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
      const cart = await this.request('/cart', {
        skipAuthRedirect: true,
      });

      badge.textContent = String(cart.item_count || 0);
    } catch {
      badge.textContent = '0';
    }
  },

  async quickAddToCart(productId, qty = 1) {
    if (!this.getToken()) {
      this.toast('Please sign in to add items to your cart.', 'info');
      setTimeout(() => {
        window.location.href = '/login.html';
      }, 700);
      return;
    }

    try {
      const cart = await this.request('/cart/items', {
        method: 'POST',
        body: JSON.stringify({
          product_id: productId,
          quantity: qty,
        }),
      });

      const badge = document.getElementById('nav-cart-count');

      if (badge) {
        badge.textContent = String(cart.item_count || 0);
      }

      this.toast('Added to cart!', 'success');
    } catch (err) {
      this.toast(err.message, 'error');
    }
  },

  async buyNow(productId, qty = 1) {
    if (!this.getToken()) {
      this.toast('Please sign in to buy items.', 'info');
      setTimeout(() => {
        window.location.href = '/login.html';
      }, 700);
      return;
    }

    try {
      const cart = await this.request('/cart/items', {
        method: 'POST',
        body: JSON.stringify({
          product_id: productId,
          quantity: qty,
        }),
      });

      const badge = document.getElementById('nav-cart-count');

      if (badge) {
        badge.textContent = String(cart.item_count || 0);
      }

      window.location.href = '/checkout.html';
    } catch (err) {
      this.toast(err.message, 'error');
    }
  },

  async quickAddToWishlist(productId) {
    if (!this.getToken()) {
      this.toast('Please sign in to save items to your wishlist.', 'info');
      setTimeout(() => {
        window.location.href = '/login.html';
      }, 700);
      return;
    }

    try {
      await this.request('/wishlist', {
        method: 'POST',
        body: JSON.stringify({
          product_id: productId,
        }),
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
            ${
              hasDisc
                ? `<span class="discount-pill">-${Number(p.discount_percent).toFixed(0)}%</span>`
                : ''
            }

            <button
              class="wishlist-fab"
              title="Add to Wishlist"
              onclick="ShopSphere.quickAddToWishlist(${p.id})"
            >
              <i class="far fa-heart"></i>
            </button>

            <a
              href="/product-details.html?id=${p.id}"
              class="d-flex align-items-center justify-content-center w-100 h-100"
            >
              <img
                src="${this.escapeHtml(imgSrc)}"
                alt="${this.escapeHtml(p.name)}"
              />
            </a>
          </div>

          <div class="p-3 d-flex flex-column flex-grow-1">

            <div class="small text-muted mb-1">
              ${this.escapeHtml(p.brand)} &middot;
              ${this.escapeHtml(p.category_name || '')}
            </div>

            <a
              href="/product-details.html?id=${p.id}"
              class="fw-semibold text-dark mb-2 d-block"
            >
              ${this.escapeHtml(p.name)}
            </a>

            <div class="small mb-2">
              ${this.renderStars(p.average_rating)}
              <span class="text-muted ms-1">
                (${p.review_count || 0})
              </span>
            </div>

            <div class="mt-auto">

              <div class="d-flex align-items-baseline gap-2 mb-2">
                <span class="fw-bold fs-5 text-primary">
                  ${this.formatPrice(p.discounted_price)}
                </span>

                ${
                  hasDisc
                    ? `<span class="text-muted text-decoration-line-through small">
                         ${this.formatPrice(p.price)}
                       </span>`
                    : ''
                }
              </div>

              ${
                p.in_stock
                  ? `
                    <div class="d-flex gap-2">

                      <button
                        class="btn btn-ss-primary flex-fill btn-sm"
                        onclick="ShopSphere.quickAddToCart(${p.id})"
                      >
                        <i class="fas fa-shopping-bag me-1"></i>
                        Add to Cart
                      </button>

                      <button
                        class="btn btn-ss-outline flex-fill btn-sm"
                        onclick="ShopSphere.buyNow(${p.id})"
                      >
                        <i class="fas fa-bolt me-1"></i>
                        Buy Now
                      </button>

                    </div>
                  `
                  : `
                    <button class="btn btn-secondary w-100 btn-sm" disabled>
                      Out of Stock
                    </button>
                  `
              }

            </div>
          </div>
        </div>
      </div>
    `;
  },

  POPULAR_LOCATIONS: [
    'Bengaluru',
    'Mumbai',
    'Delhi',
    'Hyderabad',
    'Chennai',
    'Pune',
    'Kolkata',
    'Ahmedabad',
    'Jaipur',
    'Kochi',
    'Chandigarh',
    'Lucknow',
  ],

  // NAVBAR WITH SIGN IN AND PROFILE DROPDOWN
  renderNavbar(activePage = '') {
    const header = document.getElementById('ss-navbar-mount');

    if (!header) return;

    const user = this.getUser();
    const isSignedIn = Boolean(this.getToken() && user);
    const isAdmin = user && user.role === 'admin';
    const isSeller = user && user.role === 'seller';

    const profileName = isSignedIn
      ? (
          user.full_name ||
          user.name ||
          user.username ||
          (user.email ? user.email.split('@')[0] : '') ||
          'My Account'
        )
      : '';

    header.innerHTML = `
      <nav class="navbar navbar-expand-lg ss-navbar sticky-top">

        <div class="container">

          <!-- LOGO AND LOCATION -->
          <div class="d-flex align-items-center gap-2 me-lg-3">

            <a class="navbar-brand ss-brand mb-0" href="/index.html">
              <span class="ss-logo-mark" aria-hidden="true">
                <i class="fas fa-bag-shopping"></i>
              </span>

              <span class="ss-logo-word">
                Shop<span>Sphere</span>
              </span>
            </a>

            <!-- LOCATION SELECTOR -->
            <div class="dropdown ss-location" data-bs-auto-close="outside">

              <button
                class="ss-location-btn"
                type="button"
                data-bs-toggle="dropdown"
                aria-expanded="false"
                title="Choose your location"
              >
                <i class="fas fa-location-dot"></i>

                <span id="ss-location-label" class="ss-location-label">
                  Select location
                </span>

                <i class="fas fa-chevron-down ss-location-caret"></i>
              </button>

              <div class="dropdown-menu ss-location-menu">

                <div class="px-3 pb-2">
                  <input
                    id="ss-location-search"
                    type="search"
                    class="form-control form-control-sm ss-location-search"
                    placeholder="Search a city"
                    autocomplete="off"
                  />
                </div>

                <button
                  type="button"
                  class="dropdown-item ss-location-current"
                  onclick="ShopSphere.useCurrentLocation()"
                >
                  <i class="fas fa-location-crosshairs me-2"></i>
                  Use current location
                </button>

                <div class="dropdown-header">
                  Popular locations
                </div>

                <div id="ss-location-list"></div>

              </div>
            </div>
          </div>

          <!-- MOBILE MENU BUTTON -->
          <button
            class="navbar-toggler"
            type="button"
            data-bs-toggle="collapse"
            data-bs-target="#ssMainNav"
            aria-controls="ssMainNav"
            aria-expanded="false"
            aria-label="Toggle navigation"
          >
            <span class="navbar-toggler-icon"></span>
          </button>

          <!-- NAVIGATION LINKS -->
          <div class="collapse navbar-collapse" id="ssMainNav">

            <ul class="navbar-nav me-auto mb-2 mb-lg-0 gap-1">

              <li class="nav-item">
                <a
                  class="nav-link ss-nav-link ${activePage === 'categories' ? 'active' : ''}"
                  href="/index.html#categories"
                >
                  Categories
                </a>
              </li>

              <li class="nav-item">
                <a
                  class="nav-link ss-nav-link ${activePage === 'deals' ? 'active' : ''}"
                  href="/index.html#offers"
                >
                  Deals
                </a>
              </li>

              ${
                isSeller || isAdmin
                  ? `
                    <li class="nav-item">
                      <a
                        class="nav-link ss-nav-link text-primary fw-bold"
                        href="/seller/index.html"
                      >
                        <i class="fas fa-store me-1"></i>
                        Seller Portal
                      </a>
                    </li>
                  `
                  : ''
              }

              ${
                isAdmin
                  ? `
                    <li class="nav-item">
                      <a
                        class="nav-link ss-nav-link text-primary fw-bold"
                        href="/admin/index.html"
                      >
                        <i class="fas fa-shield-alt me-1"></i>
                        Admin
                      </a>
                    </li>
                  `
                  : ''
              }

            </ul>

            <!-- RIGHT SIDE -->
            <div class="d-flex align-items-center gap-3">

              <!-- CART -->
              <a
                href="/cart.html"
                class="position-relative text-dark fs-5"
                title="Shopping Cart"
                aria-label="Shopping Cart"
              >
                <i class="fas fa-shopping-cart"></i>

                <span id="nav-cart-count" class="cart-badge">
                  0
                </span>
              </a>

              ${
                isSignedIn
                  ? `
                    <!-- PROFILE DROPDOWN -->
                    <div class="dropdown">

                      <button
                        class="btn btn-ss-primary rounded-pill px-3 btn-sm fw-semibold dropdown-toggle"
                        type="button"
                        data-bs-toggle="dropdown"
                        aria-expanded="false"
                      >
                        <i class="fas fa-user-circle me-2"></i>
                        ${this.escapeHtml(profileName)}
                      </button>

                      <ul class="dropdown-menu dropdown-menu-end shadow-sm">

                        <li>
                          <a class="dropdown-item" href="/profile.html">
                            <i class="fas fa-id-card me-2 text-muted"></i>
                            My Profile
                          </a>
                        </li>

                        <li>
                          <a class="dropdown-item" href="/orders.html">
                            <i class="fas fa-box me-2 text-muted"></i>
                            My Orders
                          </a>
                        </li>

                        <li>
                          <a class="dropdown-item" href="/tracking.html">
                            <i class="fas fa-truck me-2 text-muted"></i>
                            Track Order
                          </a>
                        </li>

                        <li>
                          <a class="dropdown-item" href="/wishlist.html">
                            <i class="fas fa-heart me-2 text-muted"></i>
                            Wishlist
                          </a>
                        </li>

                        <li>
                          <a class="dropdown-item" href="/help.html">
                            <i class="fas fa-circle-question me-2 text-muted"></i>
                            Help
                          </a>
                        </li>

                        <li>
                          <hr class="dropdown-divider">
                        </li>

                        <li>
                          <button
                            class="dropdown-item text-danger"
                            type="button"
                            onclick="ShopSphere.logout()"
                          >
                            <i class="fas fa-right-from-bracket me-2"></i>
                            Sign Out
                          </button>
                        </li>

                      </ul>
                    </div>
                  `
                  : `
                    <!-- SIGN IN BUTTON -->
                    <a
                      href="/login.html"
                      class="btn btn-ss-primary rounded-pill px-4 btn-sm fw-semibold"
                    >
                      <i class="fas fa-user me-2"></i>
                      Sign In
                    </a>
                  `
              }

            </div>
          </div>
        </div>
      </nav>
    `;

    this.updateCartBadge();
    this.bindLocationPicker();
  },

  // LOCATION PICKER
  bindLocationPicker() {
    const saved = localStorage.getItem('ss_location') || '';
    const label = document.getElementById('ss-location-label');

    if (label) {
      label.textContent = saved || 'Select location';
    }

    this.renderLocationList('');

    const input = document.getElementById('ss-location-search');
    const list = document.getElementById('ss-location-list');

    if (list) {
      list.addEventListener('click', (event) => {
        const btn = event.target.closest('button[data-location]');

        if (btn) {
          this.setDeliveryLocation(
            btn.getAttribute('data-location')
          );
        }
      });
    }

    if (!input) return;

    input.addEventListener('input', () => {
      this.renderLocationList(input.value);
    });

    input.addEventListener('keydown', (event) => {
      event.stopPropagation();

      if (event.key === 'Enter') {
        event.preventDefault();

        const typed = input.value.trim();

        if (typed) {
          this.setDeliveryLocation(typed);
        }
      }
    });
  },

  // DISPLAY LOCATION SEARCH RESULTS
  renderLocationList(query) {
    const list = document.getElementById('ss-location-list');

    if (!list) return;

    const rawQuery = (query || '').trim();
    const q = rawQuery.toLowerCase();

    const matches = this.POPULAR_LOCATIONS.filter((name) =>
      name.toLowerCase().includes(q)
    );

    let html = matches
      .map(
        (name) => `
          <button
            type="button"
            class="dropdown-item"
            data-location="${this.escapeHtml(name)}"
          >
            <i class="fas fa-map-marker-alt me-2 text-muted"></i>
            ${this.escapeHtml(name)}
          </button>
        `
      )
      .join('');

    if (
      rawQuery &&
      !matches.some((m) => m.toLowerCase() === q)
    ) {
      html += `
        <button
          type="button"
          class="dropdown-item text-primary fw-semibold"
          data-location="${this.escapeHtml(rawQuery)}"
        >
          <i class="fas fa-check-circle me-2"></i>
          Deliver to "${this.escapeHtml(rawQuery)}"
        </button>
      `;
    }

    list.innerHTML =
      html ||
      `<div class="px-3 py-2 small text-muted">
        Type a city or pincode
      </div>`;
  },

  // SAVE DELIVERY LOCATION
  setDeliveryLocation(name) {
    localStorage.setItem('ss_location', name);

    const label = document.getElementById('ss-location-label');

    if (label) {
      label.textContent = name;
    }

    const input = document.getElementById('ss-location-search');

    if (input) {
      input.value = '';
    }

    this.renderLocationList('');

    const toggleBtn = document.querySelector('.ss-location-btn');

    if (
      toggleBtn &&
      window.bootstrap &&
      bootstrap.Dropdown
    ) {
      bootstrap.Dropdown.getOrCreateInstance(toggleBtn).hide();
    }
  },

  // USE CURRENT LOCATION
  useCurrentLocation() {
    const label = document.getElementById('ss-location-label');

    if (!navigator.geolocation) {
      this.toast(
        'Location is not available in this browser.',
        'info'
      );
      return;
    }

    if (label) {
      label.textContent = 'Locating…';
    }

    navigator.geolocation.getCurrentPosition(
      async (position) => {
        const { latitude, longitude } = position.coords;
        let name = 'Current location';

        try {
          const res = await fetch(
            `https://nominatim.openstreetmap.org/reverse?format=jsonv2&lat=${latitude}&lon=${longitude}`,
            {
              headers: {
                Accept: 'application/json',
              },
            }
          );

          if (res.ok) {
            const data = await res.json();
            const address = data.address || {};

            name =
              address.city ||
              address.town ||
              address.village ||
              address.suburb ||
              address.state ||
              'Current location';
          }
        } catch {
          name = 'Current location';
        }

        this.setDeliveryLocation(name);
        this.toast(`Delivering to ${name}`, 'success');
      },

      () => {
        if (label) {
          label.textContent =
            localStorage.getItem('ss_location') ||
            'Select location';
        }

        this.toast(
          'Allow location access to use your current location.',
          'info'
        );
      },

      {
        enableHighAccuracy: false,
        timeout: 8000,
      }
    );
  },

  // FOOTER
  renderFooter() {
    const footer = document.getElementById('ss-footer-mount');

    if (!footer) return;

    footer.innerHTML = `
      <footer class="ss-footer">
        <div class="container">

          <div class="row g-4">

            <div class="col-lg-4">
              <h4 class="text-white fw-bold mb-2">
                ShopSphere
              </h4>

              <p class="small text-secondary mb-3">
                Discover More. Shop Smarter. Live Better.
                Your trusted destination for curated electronics,
                fashion, home living, and lifestyle essentials.
              </p>

              <div class="d-flex gap-3 fs-5">
                <a href="#"><i class="fab fa-instagram"></i></a>
                <a href="#"><i class="fab fa-twitter"></i></a>
                <a href="#"><i class="fab fa-linkedin"></i></a>
                <a href="#"><i class="fab fa-github"></i></a>
              </div>
            </div>

            <div class="col-6 col-lg-2">
              <h6 class="text-white fw-semibold mb-3">
                Shop
              </h6>

              <ul class="list-unstyled small d-flex flex-column gap-2">
                <li><a href="/products.html">All Products</a></li>
                <li><a href="/products.html?category=electronics">Electronics</a></li>
                <li><a href="/products.html?category=fashion">Fashion</a></li>
                <li><a href="/products.html?category=home-living">Home &amp; Living</a></li>
              </ul>
            </div>

            <div class="col-6 col-lg-3">
              <h6 class="text-white fw-semibold mb-3">
                Customer Support
              </h6>

              <ul class="list-unstyled small d-flex flex-column gap-2">
                <li><a href="/orders.html">Order History</a></li>
                <li><a href="/tracking.html">Track Your Order</a></li>
                <li><a href="/wishlist.html">Saved Wishlist</a></li>
                <li><a href="/profile.html">Account &amp; Privacy</a></li>
              </ul>
            </div>

            <div class="col-lg-3">
              <h6 class="text-white fw-semibold mb-3">
                Contact Us
              </h6>

              <p class="small text-secondary mb-1">
                <i class="fas fa-envelope me-2"></i>
                support@shopsphere.com
              </p>

              <p class="small text-secondary mb-1">
                <i class="fas fa-phone me-2"></i>
                +91 80 4567 8900
              </p>

              <p class="small text-secondary mb-0">
                <i class="fas fa-map-marker-alt me-2"></i>
                Bengaluru, India
              </p>
            </div>

          </div>

          <hr class="border-secondary my-4 opacity-25" />

          <div class="d-flex flex-wrap justify-content-between small text-secondary">
            <span>
              &copy; 2026 ShopSphere. All rights reserved.
            </span>

            <span>
              Privacy Policy &middot; Terms of Service
            </span>
          </div>

        </div>
      </footer>
    `;
  },

  // LOGOUT
  async logout() {
    try {
      if (this.getToken()) {
        await this.request('/auth/logout', {
          method: 'POST',
          skipAuthRedirect: true,
        });
      }
    } catch {
      // Ignore logout API errors
    }

    this.clearSession();
    window.location.href = '/login.html';
  },
};
