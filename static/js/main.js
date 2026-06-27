/* ============================================================
   ParkFinder — Main JavaScript
   ============================================================ */

// ── Flash Messages ──────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  // Auto-dismiss flash messages
  document.querySelectorAll('.flash').forEach(el => {
    setTimeout(() => el.style.opacity = '0', 4000);
    setTimeout(() => el.remove(), 4400);
    el.querySelector('.flash-close')?.addEventListener('click', () => el.remove());
  });

  // Hamburger menu
  const hamburger = document.querySelector('.hamburger');
  const mobileMenu = document.querySelector('.mobile-menu');
  if (hamburger && mobileMenu) {
    hamburger.addEventListener('click', () => mobileMenu.classList.toggle('open'));
  }

  // Live search
  initLiveSearch();

  // Carousel
  initCarousels();

  // Confirm modals
  initConfirmModals();

  // File drop zones
  initFileDrops();

  // Booking price calculator
  initBookingCalc();
});

// ── Live Search ──────────────────────────────────────────────
function initLiveSearch() {
  const input = document.getElementById('search-input');
  const cards = document.querySelectorAll('.parking-card-wrap');
  if (!input || !cards.length) return;

  input.addEventListener('input', () => {
    const q = input.value.toLowerCase().trim();
    cards.forEach(wrap => {
      const name = wrap.dataset.name?.toLowerCase() || '';
      const addr = wrap.dataset.address?.toLowerCase() || '';
      wrap.style.display = (!q || name.includes(q) || addr.includes(q)) ? '' : 'none';
    });
  });
}

// ── Carousels ────────────────────────────────────────────────
function initCarousels() {
  document.querySelectorAll('.carousel').forEach(initCarousel);
}

function initCarousel(el) {
  const track  = el.querySelector('.carousel-track');
  const slides = el.querySelectorAll('.carousel-slide');
  const dots   = el.querySelectorAll('.dot');
  if (!track || slides.length < 2) return;

  let current = 0;

  function go(idx) {
    current = (idx + slides.length) % slides.length;
    track.style.transform = `translateX(-${current * 100}%)`;
    dots.forEach((d, i) => d.classList.toggle('active', i === current));
  }

  el.querySelector('.carousel-btn.prev')?.addEventListener('click', () => go(current - 1));
  el.querySelector('.carousel-btn.next')?.addEventListener('click', () => go(current + 1));
  dots.forEach((d, i) => d.addEventListener('click', () => go(i)));

  // Auto-play
  let timer = setInterval(() => go(current + 1), 4000);
  el.addEventListener('mouseenter', () => clearInterval(timer));
  el.addEventListener('mouseleave', () => { timer = setInterval(() => go(current + 1), 4000); });

  go(0);
}

// ── Confirm Modals ───────────────────────────────────────────
function initConfirmModals() {
  document.querySelectorAll('[data-confirm]').forEach(btn => {
    btn.addEventListener('click', e => {
      e.preventDefault();
      const msg    = btn.dataset.confirm || 'Are you sure?';
      const form   = btn.closest('form') || document.getElementById(btn.dataset.form);
      openConfirm(msg, () => form?.submit());
    });
  });
}

function openConfirm(message, onConfirm) {
  const overlay = document.getElementById('confirm-modal');
  if (!overlay) return onConfirm();
  overlay.querySelector('.modal-text').textContent = message;
  overlay.classList.add('open');

  const yes = overlay.querySelector('#confirm-yes');
  const no  = overlay.querySelector('#confirm-no');

  const cleanup = () => overlay.classList.remove('open');
  yes.onclick = () => { cleanup(); onConfirm(); };
  no.onclick  = cleanup;
  overlay.onclick = e => { if (e.target === overlay) cleanup(); };
}

// ── File Drop Zones ──────────────────────────────────────────
function initFileDrops() {
  document.querySelectorAll('.file-drop').forEach(zone => {
    const input   = zone.querySelector('input[type=file]');
    const preview = zone.nextElementSibling;

    zone.addEventListener('click', () => input.click());
    zone.addEventListener('dragover', e => { e.preventDefault(); zone.style.borderColor = 'var(--amber)'; });
    zone.addEventListener('dragleave', () => zone.style.borderColor = '');
    zone.addEventListener('drop', e => {
      e.preventDefault();
      zone.style.borderColor = '';
      if (input) { input.files = e.dataTransfer.files; updatePreview(input, preview); }
    });
    input?.addEventListener('change', () => updatePreview(input, preview));
  });
}

function updatePreview(input, container) {
  if (!container) return;
  container.innerHTML = '';
  Array.from(input.files).forEach(file => {
    if (!file.type.startsWith('image/')) return;
    const reader = new FileReader();
    reader.onload = e => {
      const div = document.createElement('div');
      div.className = 'image-preview-item';
      div.innerHTML = `<img src="${e.target.result}" alt="preview">`;
      container.appendChild(div);
    };
    reader.readAsDataURL(file);
  });
}

// ── Booking Price Calculator ─────────────────────────────────
function initBookingCalc() {
  const startEl = document.getElementById('start_time');
  const endEl   = document.getElementById('end_time');
  const priceEl = document.getElementById('price-per-hour');
  const totalEl = document.getElementById('calc-total');
  const hoursEl = document.getElementById('calc-hours');
  if (!startEl || !endEl || !totalEl) return;

  const pricePerHour = parseFloat(priceEl?.dataset.price || priceEl?.textContent || 0);

  function calc() {
    const s = new Date(startEl.value);
    const e = new Date(endEl.value);
    if (isNaN(s) || isNaN(e) || e <= s) {
      if (totalEl) totalEl.textContent = '—';
      return;
    }
    const ms    = e - s;
    const hours = Math.max(1, Math.ceil(ms / 3600000));
    const total = (hours * pricePerHour).toFixed(2);
    if (hoursEl) hoursEl.textContent = hours + ' hr' + (hours > 1 ? 's' : '');
    if (totalEl) totalEl.textContent = '₹' + total;
  }

  startEl.addEventListener('change', calc);
  endEl.addEventListener('change', calc);

  // Set minimum datetime to now
  const now = new Date();
  now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
  const iso = now.toISOString().slice(0, 16);
  startEl.min = iso;
  endEl.min   = iso;

  startEl.addEventListener('change', () => { endEl.min = startEl.value; });
}

// ── Map Initialization (called from map.html) ────────────────
let map, userMarker, routeControl;

function initMap(parkings) {
  map = L.map('map', { zoomControl: false }).setView([13.0827, 80.2707], 12);

  L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
    attribution: '© OpenStreetMap, © CARTO', maxZoom: 19
  }).addTo(map);

  L.control.zoom({ position: 'bottomright' }).addTo(map);

  // Custom marker icon factory
  function makeIcon(color) {
    return L.divIcon({
      html: `<div style="
        width:32px;height:32px;background:${color};
        border-radius:50% 50% 50% 0;transform:rotate(-45deg);
        border:3px solid rgba(255,255,255,.4);
        box-shadow:0 4px 12px rgba(0,0,0,.4)
      "></div>`,
      iconSize: [32, 32], iconAnchor: [16, 32], popupAnchor: [0, -32],
      className: ''
    });
  }

  // Add parking markers
  parkings.forEach(p => {
    const color = p.available_slots > 0 ? '#f59e0b' : '#ef4444';
    const icon  = makeIcon(color);
    const marker = L.marker([p.lat, p.lng], { icon }).addTo(map);

    marker.bindPopup(`
      <div style="min-width:200px">
        <div style="font-weight:700;font-size:1rem;margin-bottom:.4rem">${p.name}</div>
        <div style="font-size:.82rem;color:#94a3b8;margin-bottom:.6rem">${p.address || ''}</div>
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:.8rem">
          <span style="color:#f59e0b;font-weight:700">₹${p.price}/hr</span>
          <span style="color:${p.available_slots > 0 ? '#22c55e' : '#ef4444'};font-size:.8rem;font-weight:600">
            ${p.available_slots > 0 ? p.available_slots + ' slots free' : 'FULL'}
          </span>
        </div>
        <a href="/parking/${p.id}" style="
          display:block;background:#f59e0b;color:#0d1b2a;
          text-align:center;padding:.5rem;border-radius:8px;
          font-weight:700;font-size:.85rem;text-decoration:none
        ">View Details</a>
        <button onclick="navigateTo(${p.lat},${p.lng},'${p.name.replace("'","\\'")}') " style="
          display:block;width:100%;background:transparent;border:1px solid rgba(255,255,255,.15);
          color:#94a3b8;text-align:center;padding:.5rem;border-radius:8px;
          font-size:.82rem;margin-top:.4rem;cursor:pointer
        ">📍 Navigate</button>
      </div>
    `);

    // Side list click
    const item = document.querySelector(`[data-pid="${p.id}"]`);
    if (item) {
      item.addEventListener('click', () => {
        map.setView([p.lat, p.lng], 15);
        marker.openPopup();
      });
    }
  });
}

function locateUser() {
  if (!navigator.geolocation) return alert('Geolocation not supported');
  navigator.geolocation.getCurrentPosition(pos => {
    const { latitude: lat, longitude: lng } = pos.coords;
    if (userMarker) map.removeLayer(userMarker);
    userMarker = L.marker([lat, lng], {
      icon: L.divIcon({
        html: `<div style="
          width:16px;height:16px;background:#0ea5e9;border-radius:50%;
          border:3px solid #fff;box-shadow:0 0 0 6px rgba(14,165,233,.25)
        "></div>`,
        iconSize: [16, 16], iconAnchor: [8, 8], className: ''
      })
    }).addTo(map).bindPopup('📍 You are here').openPopup();
    map.setView([lat, lng], 14);
  }, () => alert('Could not get your location.'));
}

function navigateTo(lat, lng, name) {
  if (!userMarker) {
    navigator.geolocation.getCurrentPosition(pos => {
      drawRoute(pos.coords.latitude, pos.coords.longitude, lat, lng);
    }, () => alert('Enable location to get directions.'));
  } else {
    const ul = userMarker.getLatLng();
    drawRoute(ul.lat, ul.lng, lat, lng);
  }
}

function drawRoute(fromLat, fromLng, toLat, toLng) {
  if (routeControl) map.removeControl(routeControl);
  routeControl = L.Routing.control({
    waypoints: [L.latLng(fromLat, fromLng), L.latLng(toLat, toLng)],
    router: L.Routing.osrmv1({ serviceUrl: 'https://router.project-osrm.org/route/v1' }),
    lineOptions: { styles: [{ color: '#f59e0b', weight: 5, opacity: .8 }] },
    show: false, addWaypoints: false, draggableWaypoints: false,
    createMarker: () => null
  }).addTo(map);
}

function searchLocation() {
  const q = document.getElementById('map-search')?.value?.trim();
  if (!q) return;
  fetch(`https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(q)}&format=json&limit=1`)
    .then(r => r.json())
    .then(data => {
      if (data.length) {
        map.setView([data[0].lat, data[0].lon], 15);
      } else {
        alert('Location not found.');
      }
    });
}

// ── Admin: delete image via AJAX ─────────────────────────────
function deleteImage(iid, el) {
  openConfirm('Delete this image?', () => {
    fetch(`/admin/image/delete/${iid}`, { method: 'POST' })
      .then(r => r.json())
      .then(d => { if (d.ok) el.closest('.image-preview-item').remove(); });
  });
}
