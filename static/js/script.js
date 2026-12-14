/* =========================================================
   script.js - Semua logic frontend
   ========================================================= */

// ---------- Sidebar toggle ----------
document.addEventListener('DOMContentLoaded', function() {
  const toggleBtn = document.getElementById('toggleSidebar');
  const wrapper = document.getElementById('wrapper');
  if (toggleBtn && wrapper) {
    toggleBtn.addEventListener('click', () => {
      if (window.innerWidth <= 768) {
        wrapper.querySelector('.sidebar').classList.toggle('show');
      } else {
        wrapper.querySelector('.sidebar').classList.toggle('hidden');
        wrapper.classList.toggle('sidebar-hidden');
      }
    });
  }

  // ---------- Dark mode ----------
  const darkBtn = document.getElementById('toggleDark');
  const darkIcon = document.getElementById('darkIcon');
  const savedTheme = localStorage.getItem('theme') || 'light';
  document.documentElement.setAttribute('data-bs-theme', savedTheme);
  updateDarkIcon(savedTheme);

  if (darkBtn) {
    darkBtn.addEventListener('click', () => {
      const current = document.documentElement.getAttribute('data-bs-theme');
      const next = current === 'light' ? 'dark' : 'light';
      document.documentElement.setAttribute('data-bs-theme', next);
      localStorage.setItem('theme', next);
      updateDarkIcon(next);
    });
  }

  // ---------- Chat form ----------
  const chatForm = document.getElementById('chatForm');
  if (chatForm) {
    chatForm.addEventListener('submit', function(e) {
      e.preventDefault();
      const input = document.getElementById('chatInput');
      const msg = input.value.trim();
      if (!msg) return;
      appendChat('user', msg);
      input.value = '';
      fetch('/api/chatbot', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: msg })
      })
      .then(r => r.json())
      .then(d => appendChat('bot', d.response))
      .catch(() => appendChat('bot', 'Maaf, terjadi kesalahan.'));
    });
  }

  // ---------- Promo form ----------
  const promoForm = document.getElementById('promoForm');
  if (promoForm) {
    promoForm.addEventListener('submit', function(e) {
      e.preventDefault();
      const code = document.getElementById('promoInput').value.trim();
      if (!code) return;
      const fd = new FormData();
      fd.append('code', code);
      fetch('/cart/apply-promo', { method: 'POST', body: fd })
        .then(r => r.json())
        .then(d => {
          if (d.success) {
            Swal.fire({ icon: 'success', title: 'Berhasil', text: d.message,
                        timer: 1500, showConfirmButton: false })
              .then(() => location.reload());
          } else {
            Swal.fire({ icon: 'error', title: 'Gagal', text: d.message });
          }
        });
    });
  }

  // ---------- Checkout form ----------
  const checkoutForm = document.getElementById('checkoutForm');
  if (checkoutForm) {
    const paymentMethod = document.getElementById('paymentMethod');
    const installmentBox = document.getElementById('installmentBox');
    const cashBox = document.getElementById('cashBox');

    paymentMethod.addEventListener('change', function() {
      installmentBox.classList.toggle('d-none', this.value !== 'credit');
      cashBox.classList.toggle('d-none', this.value !== 'cash');
    });

    checkoutForm.addEventListener('submit', function(e) {
      e.preventDefault();
      const fd = new FormData(checkoutForm);
      fetch('/cart/checkout', { method: 'POST', body: fd })
        .then(r => r.json())
        .then(d => {
          if (d.success) {
            Swal.fire({
              icon: 'success',
              title: 'Transaksi Berhasil!',
              text: `Invoice: ${d.invoice_no}`,
              showCancelButton: true,
              confirmButtonText: 'Lihat Invoice',
              cancelButtonText: 'Tetap di Sini'
            }).then(res => {
              if (res.isConfirmed) {
                window.location.href = '/transactions/' + d.transaction_id;
              } else {
                window.location.reload();
              }
            });
          } else {
            Swal.fire({ icon: 'error', title: 'Gagal', text: d.message });
          }
        })
        .catch(() => Swal.fire({ icon: 'error', title: 'Error', text: 'Terjadi kesalahan' }));
    });
  }
});

// ---------- Helper: update dark icon ----------
function updateDarkIcon(theme) {
  const icon = document.getElementById('darkIcon');
  if (!icon) return;
  icon.className = theme === 'dark' ? 'fas fa-sun' : 'fas fa-moon';
}

// ---------- Chatbot toggle ----------
function toggleChat() {
  const win = document.getElementById('chatWindow');
  if (win) win.classList.toggle('d-none');
}

// ---------- Append chat message ----------
function appendChat(sender, text) {
  const body = document.getElementById('chatBody');
  if (!body) return;
  const div = document.createElement('div');
  div.className = 'chat-msg ' + sender;
  div.textContent = text;
  body.appendChild(div);
  body.scrollTop = body.scrollHeight;
}

// ---------- Add to cart (dari halaman produk) ----------
function addToCart(productId) {
  const fd = new FormData();
  fd.append('qty', 1);
  fetch('/cart/add/' + productId, { method: 'POST', body: fd })
    .then(r => r.json())
    .then(d => {
      if (d.success) {
        Swal.fire({
          icon: 'success',
          title: 'Ditambahkan!',
          text: d.message,
          timer: 1200,
          showConfirmButton: false
        });
      } else {
        Swal.fire({ icon: 'error', title: 'Gagal', text: d.message });
      }
    });
}

// ---------- Update qty ----------
function updateQty(productId, qty) {
  const fd = new FormData();
  fd.append('qty', qty);
  fetch('/cart/update/' + productId, { method: 'POST', body: fd })
    .then(r => r.json())
    .then(() => location.reload());
}

// ---------- Remove item ----------
function removeItem(productId) {
  Swal.fire({
    title: 'Hapus item?',
    icon: 'warning',
    showCancelButton: true,
    confirmButtonText: 'Ya, hapus',
    cancelButtonText: 'Batal'
  }).then(res => {
    if (res.isConfirmed) {
      fetch('/cart/remove/' + productId, { method: 'POST' })
        .then(r => r.json())
        .then(() => location.reload());
    }
  });
}

// ---------- Clear cart ----------
function clearCart() {
  Swal.fire({
    title: 'Kosongkan keranjang?',
    icon: 'warning',
    showCancelButton: true,
    confirmButtonText: 'Ya, kosongkan',
    cancelButtonText: 'Batal'
  }).then(res => {
    if (res.isConfirmed) {
      fetch('/cart/clear', { method: 'POST' })
        .then(r => r.json())
        .then(() => location.reload());
    }
  });
}