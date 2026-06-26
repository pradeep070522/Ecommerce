/* =============================================
   ShopVerse — Main JavaScript
   ============================================= */

'use strict';

document.addEventListener('DOMContentLoaded', () => {

  // ── Initialize Toasts ──────────────────────────────
  document.querySelectorAll('.toast').forEach(el => {
    const toast = new bootstrap.Toast(el, { delay: 4000 });
    toast.show();
  });

  // ── Back to Top ────────────────────────────────────
  const backToTop = document.getElementById('backToTop');
  if (backToTop) {
    window.addEventListener('scroll', () => {
      backToTop.classList.toggle('visible', window.scrollY > 400);
    });
    backToTop.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
  }

  // ── Live Search Suggestions ────────────────────────
  const searchInput = document.getElementById('searchInput');
  const suggestionBox = document.getElementById('searchSuggestions');
  let searchTimeout;

  if (searchInput && suggestionBox) {
    searchInput.addEventListener('input', () => {
      clearTimeout(searchTimeout);
      const q = searchInput.value.trim();
      if (q.length < 2) { suggestionBox.classList.add('d-none'); return; }

      searchTimeout = setTimeout(async () => {
        try {
          const res = await fetch(`/products/search/?q=${encodeURIComponent(q)}`, {
            headers: { 'X-Requested-With': 'XMLHttpRequest' }
          });
          const data = await res.json();
          if (data.results && data.results.length > 0) {
            suggestionBox.innerHTML = data.results.map(p => `
              <a href="${p.url}" class="suggestion-item text-decoration-none">
                ${p.image ? `<img src="${p.image}" alt="${p.name}">` : '<div class="skeleton" style="width:44px;height:44px;border-radius:6px;flex-shrink:0"></div>'}
                <div>
                  <div class="fw-500 text-dark" style="font-size:0.875rem">${p.name}</div>
                  <div class="text-accent fw-600" style="font-size:0.8rem">₹${p.price}</div>
                </div>
              </a>`).join('');
            suggestionBox.classList.remove('d-none');
          } else {
            suggestionBox.innerHTML = '<div class="suggestion-item text-muted">No results found</div>';
            suggestionBox.classList.remove('d-none');
          }
        } catch (e) { suggestionBox.classList.add('d-none'); }
      }, 350);
    });

    document.addEventListener('click', e => {
      if (!e.target.closest('.sv-search-form')) suggestionBox.classList.add('d-none');
    });
  }

  // ── Add to Cart (AJAX) ─────────────────────────────
  document.querySelectorAll('[data-add-cart]').forEach(btn => {
    btn.addEventListener('click', async (e) => {
      e.preventDefault();
      const productId = btn.dataset.addCart;
      const variantId = btn.dataset.variantId || '';
      const qty = btn.dataset.quantity || 1;

      const formData = new FormData();
      formData.append('quantity', qty);
      if (variantId) formData.append('variant_id', variantId);
      formData.append('csrfmiddlewaretoken', getCookie('csrftoken'));

      try {
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';

        const res = await fetch(`/cart/add/${productId}/`, {
          method: 'POST',
          headers: { 'X-Requested-With': 'XMLHttpRequest' },
          body: formData
        });
        const data = await res.json();

        if (data.success) {
          // Update cart badge
          document.querySelectorAll('.cart-badge').forEach(b => {
            b.textContent = data.cart_count;
            b.style.display = data.cart_count > 0 ? 'flex' : 'none';
          });
          showToast(data.message, 'success');
          // Animate cart icon
          const cartBtn = document.querySelector('.cart-btn');
          if (cartBtn) { cartBtn.classList.add('cart-bump'); setTimeout(() => cartBtn.classList.remove('cart-bump'), 400); }
        } else {
          showToast(data.error || 'Failed to add to cart', 'error');
        }
      } catch (err) {
        showToast('Something went wrong', 'error');
      } finally {
        btn.disabled = false;
        btn.innerHTML = btn.dataset.originalText || '<i class="bi bi-bag-plus"></i>';
      }
    });
  });

  // ── Wishlist Toggle (AJAX) ─────────────────────────
  document.querySelectorAll('[data-wishlist-toggle]').forEach(btn => {
    btn.addEventListener('click', async (e) => {
      e.preventDefault();
      const productId = btn.dataset.wishlistToggle;
      const formData = new FormData();
      formData.append('csrfmiddlewaretoken', getCookie('csrftoken'));

      try {
        const res = await fetch(`/accounts/wishlist/toggle/${productId}/`, {
          method: 'POST',
          headers: { 'X-Requested-With': 'XMLHttpRequest' },
          body: formData
        });
        const data = await res.json();
        if (data.in_wishlist) {
          btn.classList.add('wishlisted');
          btn.querySelector('i')?.classList.replace('bi-heart', 'bi-heart-fill');
        } else {
          btn.classList.remove('wishlisted');
          btn.querySelector('i')?.classList.replace('bi-heart-fill', 'bi-heart');
        }
        showToast(data.message, 'success');
      } catch (err) {
        showToast('Login to use wishlist', 'warning');
      }
    });
  });

  // ── Cart Quantity Controls ─────────────────────────
  document.querySelectorAll('.qty-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      const input = btn.closest('.qty-control')?.querySelector('.qty-input');
      if (!input) return;
      let val = parseInt(input.value) || 1;
      if (btn.dataset.action === 'increase') val = Math.min(val + 1, 99);
      if (btn.dataset.action === 'decrease') val = Math.max(val - 1, 1);
      input.value = val;
      input.dispatchEvent(new Event('change'));
    });
  });

  // ── AJAX Cart Update ───────────────────────────────
  document.querySelectorAll('.cart-qty-input').forEach(input => {
    let updateTimeout;
    input.addEventListener('change', () => {
      clearTimeout(updateTimeout);
      updateTimeout = setTimeout(() => updateCartItem(input), 500);
    });
  });

  async function updateCartItem(input) {
    const itemId = input.dataset.itemId;
    const qty = parseInt(input.value);
    if (!itemId) return;

    const formData = new FormData();
    formData.append('quantity', qty);
    formData.append('csrfmiddlewaretoken', getCookie('csrftoken'));

    try {
      const res = await fetch(`/cart/update/${itemId}/`, {
        method: 'POST',
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
        body: formData
      });
      const data = await res.json();
      if (data.success) {
        const row = document.querySelector(`[data-cart-item="${itemId}"]`);
        if (row) {
          const totalEl = row.querySelector('.item-total');
          if (totalEl) totalEl.textContent = `₹${data.item_total}`;
        }
        const subtotalEl = document.getElementById('cartSubtotal');
        const totalEl = document.getElementById('cartTotal');
        const countEl = document.querySelector('.cart-badge');
        if (subtotalEl) subtotalEl.textContent = `₹${data.cart_subtotal}`;
        if (totalEl) totalEl.textContent = `₹${data.cart_total}`;
        if (countEl) countEl.textContent = data.cart_count;
      }
    } catch (e) { console.error(e); }
  }

  // ── Remove from Cart (AJAX) ────────────────────────
  document.querySelectorAll('[data-remove-item]').forEach(btn => {
    btn.addEventListener('click', async () => {
      const itemId = btn.dataset.removeItem;
      if (!confirm('Remove this item?')) return;

      const formData = new FormData();
      formData.append('csrfmiddlewaretoken', getCookie('csrftoken'));

      try {
        const res = await fetch(`/cart/remove/${itemId}/`, {
          method: 'POST',
          headers: { 'X-Requested-With': 'XMLHttpRequest' },
          body: formData
        });
        const data = await res.json();
        if (data.success) {
          const row = document.querySelector(`[data-cart-item="${itemId}"]`);
          if (row) { row.style.opacity = '0'; row.style.transform = 'translateX(20px)'; setTimeout(() => row.remove(), 300); }
          document.querySelectorAll('.cart-badge').forEach(b => b.textContent = data.cart_count);
          const subtotalEl = document.getElementById('cartSubtotal');
          const totalEl = document.getElementById('cartTotal');
          if (subtotalEl) subtotalEl.textContent = `₹${data.cart_subtotal}`;
          if (totalEl) totalEl.textContent = `₹${data.cart_total}`;
          showToast(data.message, 'success');
        }
      } catch (e) { showToast('Failed to remove item', 'error'); }
    });
  });

  // ── Payment Method Selection ───────────────────────
  document.querySelectorAll('.payment-method-card').forEach(card => {
    card.addEventListener('click', () => {
      document.querySelectorAll('.payment-method-card').forEach(c => c.classList.remove('selected'));
      card.classList.add('selected');
      const radio = card.querySelector('input[type="radio"]');
      if (radio) radio.checked = true;
    });
  });

  // ── Image Gallery (Product Detail) ─────────────────
  document.querySelectorAll('.gallery-thumb').forEach(thumb => {
    thumb.addEventListener('click', () => {
      const mainImg = document.getElementById('mainProductImg');
      if (mainImg) mainImg.src = thumb.dataset.full || thumb.src;
      document.querySelectorAll('.gallery-thumb').forEach(t => t.classList.remove('active'));
      thumb.classList.add('active');
    });
  });

  // ── Variant Selection ──────────────────────────────
  document.querySelectorAll('.variant-option').forEach(opt => {
    opt.addEventListener('click', () => {
      const group = opt.dataset.group;
      document.querySelectorAll(`[data-group="${group}"]`).forEach(o => o.classList.remove('selected'));
      opt.classList.add('selected');
      // Update hidden variant input
      const variantInput = document.getElementById('selectedVariant');
      if (variantInput) variantInput.value = opt.dataset.variantId || '';
    });
  });

  // ── Price Range Filter ─────────────────────────────
  const minPriceInput = document.getElementById('minPrice');
  const maxPriceInput = document.getElementById('maxPrice');
  if (minPriceInput && maxPriceInput) {
    [minPriceInput, maxPriceInput].forEach(inp => {
      inp.addEventListener('change', () => {
        document.getElementById('filterForm')?.submit();
      });
    });
  }

  // ── Dark Mode Toggle ───────────────────────────────
  const darkToggle = document.getElementById('darkModeToggle');
  if (darkToggle) {
    const saved = localStorage.getItem('theme');
    if (saved === 'dark') document.documentElement.setAttribute('data-theme', 'dark');

    darkToggle.addEventListener('click', () => {
      const current = document.documentElement.getAttribute('data-theme');
      const next = current === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem('theme', next);
      darkToggle.querySelector('i')?.classList.toggle('bi-moon-stars-fill');
      darkToggle.querySelector('i')?.classList.toggle('bi-sun-fill');
    });
  }

  // ── Coupon Apply ───────────────────────────────────
  const couponForm = document.getElementById('couponForm');
  if (couponForm) {
    couponForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const code = couponForm.querySelector('[name="code"]').value.trim();
      if (!code) return;

      const formData = new FormData(couponForm);
      try {
        const res = await fetch('/cart/apply-coupon/', { method: 'POST', body: formData });
        // Page reload to show updated totals
        location.reload();
      } catch (err) { showToast('Failed to apply coupon', 'error'); }
    });
  }

  // ── Intersection Observer for animations ──────────
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('animate-fade-up');
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.1 });

  document.querySelectorAll('.animate-on-scroll').forEach(el => observer.observe(el));

  // ── Confirm Dialogs ────────────────────────────────
  document.querySelectorAll('[data-confirm]').forEach(el => {
    el.addEventListener('click', (e) => {
      if (!confirm(el.dataset.confirm)) e.preventDefault();
    });
  });

  // ── Dashboard Charts ───────────────────────────────
  if (document.getElementById('revenueChart')) {
    initDashboardCharts();
  }

  function initDashboardCharts() {
    const revenueEl = document.getElementById('revenueChart');
    if (!revenueEl) return;

    const raw = revenueEl.dataset.chartData;
    if (!raw) return;

    try {
      const data = JSON.parse(raw);
      // Simple canvas chart without Chart.js dependency
      const canvas = revenueEl;
      const ctx = canvas.getContext('2d');
      if (!ctx || !data.labels || !data.revenue) return;

      const w = canvas.width, h = canvas.height;
      const padding = { top: 20, right: 20, bottom: 40, left: 60 };
      const chartW = w - padding.left - padding.right;
      const chartH = h - padding.top - padding.bottom;
      const max = Math.max(...data.revenue, 1);
      const points = data.revenue.map((v, i) => ({
        x: padding.left + (i / (data.labels.length - 1 || 1)) * chartW,
        y: padding.top + chartH - (v / max) * chartH
      }));

      ctx.clearRect(0, 0, w, h);

      // Grid lines
      ctx.strokeStyle = '#e8e6e1';
      ctx.lineWidth = 1;
      for (let i = 0; i <= 4; i++) {
        const y = padding.top + (i / 4) * chartH;
        ctx.beginPath(); ctx.moveTo(padding.left, y); ctx.lineTo(padding.left + chartW, y); ctx.stroke();
      }

      if (points.length < 2) return;

      // Area fill
      const gradient = ctx.createLinearGradient(0, padding.top, 0, padding.top + chartH);
      gradient.addColorStop(0, 'rgba(249,115,22,0.3)');
      gradient.addColorStop(1, 'rgba(249,115,22,0.02)');
      ctx.beginPath();
      ctx.moveTo(points[0].x, padding.top + chartH);
      points.forEach(p => ctx.lineTo(p.x, p.y));
      ctx.lineTo(points[points.length - 1].x, padding.top + chartH);
      ctx.closePath();
      ctx.fillStyle = gradient;
      ctx.fill();

      // Line
      ctx.beginPath();
      ctx.strokeStyle = '#f97316';
      ctx.lineWidth = 2.5;
      ctx.lineJoin = 'round';
      ctx.lineCap = 'round';
      points.forEach((p, i) => i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y));
      ctx.stroke();

      // Dots
      points.forEach(p => {
        ctx.beginPath();
        ctx.arc(p.x, p.y, 4, 0, Math.PI * 2);
        ctx.fillStyle = '#f97316';
        ctx.fill();
        ctx.strokeStyle = 'white';
        ctx.lineWidth = 2;
        ctx.stroke();
      });
    } catch (e) { console.error('Chart error:', e); }
  }

  // ── Helpers ───────────────────────────────────────
  function getCookie(name) {
    const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'));
    return match ? decodeURIComponent(match[2]) : '';
  }

  function showToast(message, type = 'info') {
    const icons = { success: 'check-circle-fill text-success', error: 'x-circle-fill text-danger', warning: 'exclamation-triangle-fill text-warning', info: 'info-circle-fill text-primary' };
    const icon = icons[type] || icons.info;

    const toastEl = document.createElement('div');
    toastEl.className = 'toast sv-toast align-items-center border-0';
    toastEl.innerHTML = `<div class="d-flex"><div class="toast-body"><i class="bi bi-${icon} me-2"></i>${message}</div><button type="button" class="btn-close me-2 m-auto" data-bs-dismiss="toast"></button></div>`;

    const container = document.getElementById('toastContainer');
    if (container) {
      container.appendChild(toastEl);
      const toast = new bootstrap.Toast(toastEl, { delay: 4000 });
      toast.show();
      toastEl.addEventListener('hidden.bs.toast', () => toastEl.remove());
    }
  }

  window.showToast = showToast;
});
