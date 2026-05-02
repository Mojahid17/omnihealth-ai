const state = {
  token: localStorage.getItem('token'),
  admin: null,
  stats: {},
  users: [],
  predictions: [],
  diseases: [],
  hospitals: [],
  feedback: [],
  analytics: {},
  charts: {},
};

const apiHeaders = () => ({
  'Content-Type': 'application/json',
  Authorization: `Bearer ${state.token}`,
});

document.addEventListener('DOMContentLoaded', () => {
  if (!state.token) {
    window.location = '/login.html';
    return;
  }

  bindNavigation();
  bindFilters();
  bindModals();
  bindHospitalForm();

  document.getElementById('logoutBtn').addEventListener('click', logoutAdmin);
  document.getElementById('refreshBtn').addEventListener('click', refreshCurrentSection);
  document.getElementById('addHospitalBtn').addEventListener('click', () => openHospitalModal());

  initializeAdmin();
});

async function initializeAdmin() {
  try {
    await loadProfile();
    await Promise.all([
      loadStats(),
      loadUsers(),
      loadPredictions(),
      loadHospitals(),
      loadFeedback(),
      loadAnalytics(),
    ]);
    renderAll();
  } catch (err) {
    showToast(err.message || 'Unable to load admin dashboard', 'error');
    if (/access|token|unauthorized|forbidden/i.test(err.message || '')) logoutAdmin();
  }
}

async function apiFetch(url, options = {}) {
  const response = await fetch(url, {
    ...options,
    headers: { ...apiHeaders(), ...(options.headers || {}) },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok || data.success === false) {
    throw new Error(data.message || data.msg || `Request failed: ${response.status}`);
  }
  return data;
}

async function loadProfile() {
  const data = await apiFetch('/api/auth/profile');
  if (data.user?.role !== 'admin') throw new Error('Admin access required');
  state.admin = data.user;
  setText('adminEmail', data.user.email);
  localStorage.setItem('userEmail', data.user.email);
}

async function loadStats() {
  const data = await apiFetch('/api/admin/stats');
  state.stats = data.stats || {};
}

async function loadUsers() {
  const data = await apiFetch('/api/admin/users');
  state.users = data.users || [];
}

async function loadPredictions() {
  const disease = document.getElementById('diseaseFilter')?.value || '';
  const suffix = disease ? `?disease=${encodeURIComponent(disease)}` : '';
  const data = await apiFetch(`/api/admin/predictions${suffix}`);
  state.predictions = data.predictions || [];
  state.diseases = data.diseases || [];
}

async function loadHospitals() {
  const data = await apiFetch('/api/admin/hospitals');
  state.hospitals = data.hospitals || [];
}

async function loadFeedback() {
  const data = await apiFetch('/api/admin/feedback');
  state.feedback = data.feedback || [];
}

async function loadAnalytics() {
  const data = await apiFetch('/api/admin/analytics');
  state.analytics = data.analytics || {};
}

function renderAll() {
  renderStats();
  renderUsers();
  renderDiseaseFilter();
  renderPredictions();
  renderHospitals();
  renderFeedback();
  renderDashboardLists();
  renderCharts();
}

function renderStats() {
  const s = state.stats;
  setText('usersCount', s.total_users || 0);
  setText('predictionsCount', s.total_predictions || 0);
  setText('hospitalsCount', s.total_hospitals || 0);
  setText('feedbackCount', s.total_feedback || 0);
  setText('todayPredictions', s.predictions_today || 0);
}

function renderUsers() {
  const search = document.getElementById('userSearch').value.trim().toLowerCase();
  const role = document.getElementById('roleFilter').value;
  const users = state.users.filter(user => {
    const text = `${user.id} ${user.first_name} ${user.last_name} ${user.email} ${user.role}`.toLowerCase();
    return (!search || text.includes(search)) && (!role || user.role === role);
  });

  document.getElementById('usersTable').innerHTML = users.map(user => `
    <tr>
      <td>${user.id}</td>
      <td>${escapeHtml(user.first_name)}</td>
      <td>${escapeHtml(user.last_name)}</td>
      <td>${escapeHtml(user.email)}</td>
      <td><span class="pill ${user.role === 'admin' ? 'admin' : 'user'}">${escapeHtml(user.role)}</span></td>
      <td>${formatDateTime(user.created_at)}</td>
      <td>${formatDateTime(user.last_login)}</td>
      <td><span class="pill ${user.is_active ? 'active' : 'inactive'}">${user.is_active ? 'Active' : 'Inactive'}</span></td>
      <td>
        <div class="actions">
          <button class="action-btn" onclick="viewUser(${user.id})">View</button>
          <button class="action-btn ${user.is_active ? 'danger' : 'success'}" onclick="toggleUserActive(${user.id}, ${!user.is_active})">${user.is_active ? 'Deactivate' : 'Activate'}</button>
          <button class="action-btn danger" onclick="deleteUser(${user.id})">Delete</button>
        </div>
      </td>
    </tr>
  `).join('') || emptyRow(9, 'No users match your filters.');
}

function renderDiseaseFilter() {
  const select = document.getElementById('diseaseFilter');
  const current = select.value;
  select.innerHTML = '<option value="">All diseases</option>' + state.diseases.map(disease => (
    `<option value="${escapeAttr(disease)}">${escapeHtml(disease)}</option>`
  )).join('');
  select.value = current;
}

function renderPredictions() {
  document.getElementById('predictionsTable').innerHTML = state.predictions.map(item => {
    const user = item.user || {};
    const risk = Number(item.risk_percent || 0);
    const riskClass = risk > 60 ? 'high' : risk > 35 ? 'moderate' : 'low';
    return `
      <tr>
        <td>${escapeHtml(user.name || `User #${item.user_id}`)}</td>
        <td>${escapeHtml(user.email || 'N/A')}</td>
        <td>${escapeHtml(item.disease_type)}</td>
        <td>${Number(item.prediction_result) === 1 ? 'Detected' : 'Not Detected'}</td>
        <td><span class="pill ${riskClass}">${Math.round(risk)}%</span></td>
        <td>${escapeHtml(item.model_used || 'Unknown')}</td>
        <td>${formatDateTime(item.created_at)}</td>
      </tr>
    `;
  }).join('') || emptyRow(7, 'No prediction history found.');
}

function renderHospitals() {
  document.getElementById('hospitalsTable').innerHTML = state.hospitals.map(hospital => `
    <tr>
      <td><strong>${escapeHtml(hospital.name)}</strong><span>${escapeHtml(hospital.address || '')}</span></td>
      <td>${escapeHtml(hospital.city || '')}</td>
      <td>${escapeHtml(hospital.state || '')}</td>
      <td>${escapeHtml(hospital.phone || '')}</td>
      <td>${escapeHtml((hospital.specialties || []).join(', '))}</td>
      <td>${Number(hospital.rating || 0).toFixed(1)}</td>
      <td><span class="pill ${hospital.is_active ? 'active' : 'inactive'}">${hospital.is_active ? 'Active' : 'Inactive'}</span></td>
      <td>
        <div class="actions">
          <button class="action-btn" onclick="openHospitalModal(${hospital.id})">Edit</button>
          <button class="action-btn danger" onclick="deleteHospital(${hospital.id})">Delete</button>
        </div>
      </td>
    </tr>
  `).join('') || emptyRow(8, 'No hospitals found.');
}

function renderFeedback() {
  document.getElementById('feedbackList').innerHTML = state.feedback.map(item => `
    <article class="feedback-card">
      <div>
        <strong>${escapeHtml(item.name || 'Anonymous')}</strong>
        <span>${escapeHtml(item.email || 'No email')} - ${formatDateTime(item.created_at)}</span>
      </div>
      <button class="action-btn ${item.is_read ? '' : 'success'}" onclick="toggleFeedbackRead(${item.id}, ${!item.is_read})">${item.is_read ? 'Mark Unread' : 'Mark Read'}</button>
      <p>${escapeHtml(item.message || 'No message')}</p>
      <span class="pill ${item.is_read ? 'read' : 'unread'}">${item.is_read ? 'Read' : 'Unread'}</span>
    </article>
  `).join('') || '<p class="empty">No feedback messages yet.</p>';
}

function renderDashboardLists() {
  document.getElementById('dashboardUsers').innerHTML = state.users.slice(0, 6).map(user => `
    <div class="activity-item">
      <div><strong>${escapeHtml(`${user.first_name} ${user.last_name}`)}</strong><span>${escapeHtml(user.email)} - ${formatDateTime(user.created_at)}</span></div>
      <b>${escapeHtml(user.role)}</b>
    </div>
  `).join('') || '<p class="empty">No users yet.</p>';

  document.getElementById('dashboardPredictions').innerHTML = state.predictions.slice(0, 6).map(item => `
    <div class="activity-item">
      <div><strong>${escapeHtml(item.disease_type)}</strong><span>${escapeHtml(item.user?.email || 'Unknown user')} - ${formatDateTime(item.created_at)}</span></div>
      <b>${Math.round(item.risk_percent || 0)}%</b>
    </div>
  `).join('') || '<p class="empty">No predictions yet.</p>';
}

function renderCharts() {
  renderChart('diseaseChart', 'doughnut', labelsAndData(state.analytics.disease_counts), ['#14b8a6', '#2563eb', '#6366f1', '#f59e0b', '#f43f5e']);
  renderChart('dailyChart', 'bar', labelsAndData(state.analytics.daily_predictions, 'date'), ['#14b8a6']);
  renderChart('growthChart', 'line', labelsAndData(state.analytics.user_growth, 'date'), ['#2563eb']);
}

function renderChart(id, type, chartData, colors) {
  const canvas = document.getElementById(id);
  if (!canvas) return;
  if (typeof Chart === 'undefined') {
    drawFallbackChart(canvas, type, chartData, colors);
    return;
  }
  if (state.charts[id]) state.charts[id].destroy();

  state.charts[id] = new Chart(canvas, {
    type,
    data: {
      labels: chartData.labels,
      datasets: [{
        data: chartData.data,
        backgroundColor: type === 'line' ? 'rgba(37,99,235,0.14)' : colors,
        borderColor: colors,
        borderWidth: 2,
        fill: type === 'line',
        tension: 0.35,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: type === 'doughnut', position: 'bottom' } },
      scales: type === 'doughnut' ? {} : { y: { beginAtZero: true, ticks: { precision: 0 } } },
    },
  });
}

function drawFallbackChart(canvas, type, chartData, colors) {
  const ctx = canvas.getContext('2d');
  const rect = canvas.getBoundingClientRect();
  const width = Math.max(320, Math.floor(rect.width || 520));
  const height = 300;
  canvas.width = width;
  canvas.height = height;
  ctx.clearRect(0, 0, width, height);
  ctx.font = '12px DM Sans, Arial';
  ctx.fillStyle = '#64748b';

  const max = Math.max(...chartData.data, 1);
  if (type === 'doughnut') {
    const total = chartData.data.reduce((sum, value) => sum + value, 0) || 1;
    let start = -Math.PI / 2;
    chartData.data.forEach((value, index) => {
      const angle = (value / total) * Math.PI * 2;
      ctx.beginPath();
      ctx.moveTo(width / 2, 130);
      ctx.arc(width / 2, 130, 95, start, start + angle);
      ctx.fillStyle = colors[index % colors.length];
      ctx.fill();
      start += angle;
    });
    ctx.globalCompositeOperation = 'destination-out';
    ctx.beginPath();
    ctx.arc(width / 2, 130, 54, 0, Math.PI * 2);
    ctx.fill();
    ctx.globalCompositeOperation = 'source-over';
  } else {
    const gap = 14;
    const usable = width - 52;
    const barWidth = Math.max(20, usable / chartData.data.length - gap);
    chartData.data.forEach((value, index) => {
      const barHeight = (value / max) * 190;
      const x = 28 + index * (barWidth + gap);
      const y = 230 - barHeight;
      ctx.fillStyle = colors[index % colors.length];
      ctx.fillRect(x, y, barWidth, barHeight);
      ctx.fillStyle = '#64748b';
      ctx.fillText(String(chartData.labels[index]).slice(0, 10), x, 258);
    });
  }
}

function labelsAndData(rows = [], labelKey = 'label') {
  return {
    labels: rows.length ? rows.map(row => row[labelKey] || 'Unknown') : ['No data'],
    data: rows.length ? rows.map(row => row.count || 0) : [0],
  };
}

function bindNavigation() {
  document.querySelectorAll('.nav-link').forEach(button => {
    button.addEventListener('click', () => showSection(button.dataset.section));
  });
}

function showSection(section) {
  document.querySelectorAll('.nav-link').forEach(button => button.classList.toggle('active', button.dataset.section === section));
  document.querySelectorAll('.admin-section').forEach(panel => panel.classList.toggle('active', panel.id === `section-${section}`));
  const titles = {
    dashboard: 'Dashboard Overview',
    users: 'Users Management',
    predictions: 'Prediction Records',
    feedback: 'Feedback Messages',
    hospitals: 'Hospitals Data',
  };
  setText('pageTitle', titles[section] || 'Dashboard Overview');
  if (section === 'dashboard') renderCharts();
}

function bindFilters() {
  document.getElementById('userSearch').addEventListener('input', renderUsers);
  document.getElementById('roleFilter').addEventListener('change', renderUsers);
  document.getElementById('diseaseFilter').addEventListener('change', async () => {
    await loadPredictions();
    renderPredictions();
    renderDashboardLists();
  });
}

function bindModals() {
  document.querySelectorAll('[data-close-modal]').forEach(button => button.addEventListener('click', closeModals));
  document.querySelectorAll('.modal-overlay').forEach(overlay => {
    overlay.addEventListener('click', event => {
      if (event.target === overlay) closeModals();
    });
  });
}

function bindHospitalForm() {
  document.getElementById('hospitalForm').addEventListener('submit', async event => {
    event.preventDefault();
    const id = document.getElementById('hospitalId').value;
    const payload = {
      name: value('hospitalName'),
      address: value('hospitalAddress'),
      city: value('hospitalCity'),
      state: value('hospitalState'),
      phone: value('hospitalPhone'),
      email: value('hospitalEmail'),
      website: value('hospitalWebsite'),
      rating: Number(value('hospitalRating') || 0),
      specialties: value('hospitalSpecialties'),
      is_active: document.getElementById('hospitalActive').checked,
    };

    await apiFetch(id ? `/api/admin/hospitals/${id}` : '/api/admin/hospitals', {
      method: id ? 'PUT' : 'POST',
      body: JSON.stringify(payload),
    });
    closeModals();
    await Promise.all([loadHospitals(), loadStats()]);
    renderHospitals();
    renderStats();
    showToast('Hospital saved successfully', 'success');
  });
}

async function refreshCurrentSection() {
  const section = document.querySelector('.admin-section.active')?.id.replace('section-', '') || 'dashboard';
  const loaders = {
    dashboard: async () => Promise.all([loadStats(), loadUsers(), loadPredictions(), loadAnalytics()]),
    users: loadUsers,
    predictions: loadPredictions,
    hospitals: loadHospitals,
    feedback: loadFeedback,
  };
  await (loaders[section] || initializeAdmin)();
  renderAll();
  showToast('Admin data refreshed', 'success');
}

async function viewUser(id) {
  const data = await apiFetch(`/api/admin/users/${id}`);
  const user = data.user;
  document.getElementById('userModalBody').innerHTML = `
    <div class="detail-grid">
      ${detail('User ID', user.id)}
      ${detail('First Name', user.first_name)}
      ${detail('Last Name', user.last_name)}
      ${detail('Email', user.email)}
      ${detail('Phone', user.phone || 'N/A')}
      ${detail('Role', user.role)}
      ${detail('Status', user.is_active ? 'Active' : 'Inactive')}
      ${detail('Created', formatDateTime(user.created_at))}
      ${detail('Last Login', formatDateTime(user.last_login))}
      ${detail('Prediction Count', user.prediction_count)}
    </div>
    <h3>Recent Predictions</h3>
    <div class="activity-list">
      ${(user.recent_predictions || []).map(item => `
        <div class="activity-item">
          <div><strong>${escapeHtml(item.disease_type)}</strong><span>${formatDateTime(item.created_at)}</span></div>
          <b>${Math.round(item.risk_percent || 0)}%</b>
        </div>
      `).join('') || '<p class="empty">No predictions for this user.</p>'}
    </div>
  `;
  openModal('userModal');
}

async function toggleUserActive(id, isActive) {
  await apiFetch(`/api/admin/users/${id}/active`, {
    method: 'PATCH',
    body: JSON.stringify({ is_active: isActive }),
  });
  await Promise.all([loadUsers(), loadStats()]);
  renderUsers();
  renderStats();
  renderDashboardLists();
  showToast(`User ${isActive ? 'activated' : 'deactivated'}`, 'success');
}

async function deleteUser(id) {
  if (!confirm('Delete this user and their prediction history? This cannot be undone.')) return;
  await apiFetch(`/api/admin/users/${id}`, { method: 'DELETE' });
  await Promise.all([loadUsers(), loadStats(), loadPredictions(), loadAnalytics()]);
  renderAll();
  showToast('User deleted', 'success');
}

function openHospitalModal(id) {
  const hospital = id ? state.hospitals.find(item => item.id === id) : null;
  setText('hospitalModalTitle', hospital ? 'Edit Hospital' : 'Add Hospital');
  document.getElementById('hospitalId').value = hospital?.id || '';
  document.getElementById('hospitalName').value = hospital?.name || '';
  document.getElementById('hospitalAddress').value = hospital?.address || '';
  document.getElementById('hospitalCity').value = hospital?.city || '';
  document.getElementById('hospitalState').value = hospital?.state || '';
  document.getElementById('hospitalPhone').value = hospital?.phone || '';
  document.getElementById('hospitalEmail').value = hospital?.email || '';
  document.getElementById('hospitalWebsite').value = hospital?.website || '';
  document.getElementById('hospitalRating').value = hospital?.rating || '';
  document.getElementById('hospitalSpecialties').value = (hospital?.specialties || []).join(', ');
  document.getElementById('hospitalActive').checked = hospital ? Boolean(hospital.is_active) : true;
  openModal('hospitalModal');
}

async function deleteHospital(id) {
  if (!confirm('Delete this hospital?')) return;
  await apiFetch(`/api/admin/hospitals/${id}`, { method: 'DELETE' });
  await Promise.all([loadHospitals(), loadStats()]);
  renderHospitals();
  renderStats();
  showToast('Hospital deleted', 'success');
}

async function toggleFeedbackRead(id, isRead) {
  await apiFetch(`/api/admin/feedback/${id}/read`, {
    method: 'PATCH',
    body: JSON.stringify({ is_read: isRead }),
  });
  await Promise.all([loadFeedback(), loadStats(), loadAnalytics()]);
  renderFeedback();
  renderStats();
  renderCharts();
  showToast(`Feedback marked ${isRead ? 'read' : 'unread'}`, 'success');
}

function openModal(id) {
  document.getElementById(id).classList.add('open');
}

function closeModals() {
  document.querySelectorAll('.modal-overlay').forEach(modal => modal.classList.remove('open'));
}

function logoutAdmin() {
  localStorage.removeItem('token');
  localStorage.removeItem('userEmail');
  window.location = '/login.html';
}

function setText(id, valueText) {
  const el = document.getElementById(id);
  if (el) el.textContent = valueText;
}

function value(id) {
  return document.getElementById(id).value.trim();
}

function detail(label, valueText) {
  return `<div class="detail-item"><span>${escapeHtml(label)}</span><strong>${escapeHtml(valueText ?? 'N/A')}</strong></div>`;
}

function emptyRow(cols, message) {
  return `<tr><td colspan="${cols}"><p class="empty">${escapeHtml(message)}</p></td></tr>`;
}

function formatDateTime(valueText) {
  if (!valueText) return 'N/A';
  const date = new Date(valueText);
  if (Number.isNaN(date.getTime())) return 'N/A';
  return date.toLocaleString(undefined, { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
}

function escapeHtml(valueText) {
  const div = document.createElement('div');
  div.appendChild(document.createTextNode(valueText ?? ''));
  return div.innerHTML;
}

function escapeAttr(valueText) {
  return escapeHtml(valueText).replace(/"/g, '&quot;');
}

function showToast(message, type = 'info') {
  const toast = document.getElementById('adminToast');
  toast.textContent = message;
  toast.className = `toast ${type} show`;
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.remove('show'), 3000);
}
