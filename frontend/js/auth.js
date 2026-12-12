/**
 * Authentication, Forgot Password, Profile & Address Book JS
 */
document.addEventListener('DOMContentLoaded', async () => {
  ShopSphere.renderNavbar();
  ShopSphere.renderFooter();

  const loginForm = document.getElementById('login-form');
  if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        const res = await ShopSphere.request('/auth/login', {
          method: 'POST',
          body: JSON.stringify({
            email: document.getElementById('login-email').value,
            password: document.getElementById('login-password').value,
          }),
        });
        ShopSphere.setSession(res.access_token, res.user);
        ShopSphere.toast(`Welcome back, ${res.user.full_name}!`, 'success');
        setTimeout(() => {
          if (res.user.role === 'admin') window.location.href = '/admin/index.html';
          else if (res.user.role === 'seller') window.location.href = '/seller/index.html';
          else window.location.href = '/index.html';
        }, 500);
      } catch (err) {
        ShopSphere.toast(err.message, 'error');
      }
    });
  }

  const regForm = document.getElementById('register-form');
  if (regForm) {
    const roleSelect = document.getElementById('reg-role');
    const urlRole = new URLSearchParams(window.location.search).get('role');
    if (roleSelect && (urlRole === 'seller' || urlRole === 'customer' || urlRole === 'admin')) {
      roleSelect.value = urlRole;
    }
    regForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const selectedRole = roleSelect ? roleSelect.value : 'customer';
      try {
        const res = await ShopSphere.request('/auth/register', {
          method: 'POST',
          body: JSON.stringify({
            full_name: document.getElementById('reg-name').value,
            email: document.getElementById('reg-email').value,
            phone: document.getElementById('reg-phone').value || null,
            password: document.getElementById('reg-password').value,
            role: selectedRole,
          }),
        });
        ShopSphere.setSession(res.access_token, res.user);
        ShopSphere.toast('Account created! Welcome to ShopSphere.', 'success');
        setTimeout(() => {
          if (res.user.role === 'admin') window.location.href = '/admin/index.html';
          else if (res.user.role === 'seller') window.location.href = '/seller/index.html';
          else window.location.href = '/index.html';
        }, 600);
      } catch (err) {
        ShopSphere.toast(err.message, 'error');
      }
    });
  }

  const forgotForm = document.getElementById('forgot-form');
  if (forgotForm) {
    forgotForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        const res = await ShopSphere.request('/auth/forgot-password', {
          method: 'POST',
          body: JSON.stringify({ email: document.getElementById('forgot-email').value }),
        });
        const box = document.getElementById('reset-token-box');
        box.classList.remove('d-none');
        if (res.reset_token) {
          box.innerHTML = `Sandbox Reset Token: <code>${ShopSphere.escapeHtml(res.reset_token)}</code>`;
          document.getElementById('reset-token').value = res.reset_token;
        } else {
          box.textContent = res.message;
        }
      } catch (err) {
        ShopSphere.toast(err.message, 'error');
      }
    });
  }

  const resetForm = document.getElementById('reset-form');
  if (resetForm) {
    resetForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        const res = await ShopSphere.request('/auth/reset-password', {
          method: 'POST',
          body: JSON.stringify({
            token: document.getElementById('reset-token').value,
            new_password: document.getElementById('reset-new-password').value,
          }),
        });
        ShopSphere.toast(res.message, 'success');
        setTimeout(() => (window.location.href = '/login.html'), 900);
      } catch (err) {
        ShopSphere.toast(err.message, 'error');
      }
    });
  }

  const profileForm = document.getElementById('profile-form');
  if (profileForm) {
    if (!ShopSphere.getToken()) {
      window.location.href = '/login.html';
      return;
    }
    await loadProfile();
    await loadAddresses();

    profileForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        const updated = await ShopSphere.request('/auth/me', {
          method: 'PUT',
          body: JSON.stringify({
            full_name: document.getElementById('prof-name').value,
            phone: document.getElementById('prof-phone').value || null,
          }),
        });
        ShopSphere.setSession(ShopSphere.getToken(), updated);
        ShopSphere.renderNavbar();
        ShopSphere.toast('Profile updated!', 'success');
      } catch (err) {
        ShopSphere.toast(err.message, 'error');
      }
    });

    document.getElementById('change-password-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        const res = await ShopSphere.request('/auth/change-password', {
          method: 'POST',
          body: JSON.stringify({
            current_password: document.getElementById('cp-current').value,
            new_password: document.getElementById('cp-new').value,
          }),
        });
        ShopSphere.toast(res.message, 'success');
        e.target.reset();
      } catch (err) {
        ShopSphere.toast(err.message, 'error');
      }
    });

    document.getElementById('address-form').addEventListener('submit', async (e) => {
      e.preventDefault();
      try {
        await ShopSphere.request('/auth/addresses', {
          method: 'POST',
          body: JSON.stringify({
            label: document.getElementById('addr-label').value,
            recipient_name: document.getElementById('addr-recipient').value,
            phone: document.getElementById('addr-phone').value,
            street_line1: document.getElementById('addr-line1').value,
            city: document.getElementById('addr-city').value,
            state: document.getElementById('addr-state').value,
            postal_code: document.getElementById('addr-postal').value,
          }),
        });
        ShopSphere.toast('Address saved!', 'success');
        e.target.reset();
        await loadAddresses();
      } catch (err) {
        ShopSphere.toast(err.message, 'error');
      }
    });
  }
});

async function loadProfile() {
  const user = await ShopSphere.request('/auth/me');
  document.getElementById('prof-name').value = user.full_name;
  document.getElementById('prof-email').value = user.email;
  document.getElementById('prof-phone').value = user.phone || '';
}

async function loadAddresses() {
  const list = document.getElementById('addresses-list');
  const addrs = await ShopSphere.request('/auth/addresses');
  if (!addrs.length) {
    list.innerHTML = '<div class="text-muted small">No saved addresses yet.</div>';
    return;
  }
  list.innerHTML = addrs
    .map(
      (a) => `
    <div class="p-3 border rounded-3 mb-2 d-flex justify-content-between align-items-start">
      <div class="small">
        <span class="badge bg-primary-subtle text-primary me-1">${ShopSphere.escapeHtml(a.label)}</span>
        <strong>${ShopSphere.escapeHtml(a.recipient_name)}</strong> &middot; ${ShopSphere.escapeHtml(a.phone)}<br/>
        <span class="text-muted">${ShopSphere.escapeHtml(a.street_line1)}, ${ShopSphere.escapeHtml(a.city)}, ${ShopSphere.escapeHtml(a.state)} - ${ShopSphere.escapeHtml(a.postal_code)}</span>
      </div>
      <button class="btn btn-sm btn-outline-danger" onclick="deleteAddress(${a.id})"><i class="fas fa-trash"></i></button>
    </div>`
    )
    .join('');
}

async function deleteAddress(id) {
  try {
    await ShopSphere.request(`/auth/addresses/${id}`, { method: 'DELETE' });
    ShopSphere.toast('Address removed.', 'info');
    await loadAddresses();
  } catch (err) {
    ShopSphere.toast(err.message, 'error');
  }
}
