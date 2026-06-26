/* ================================================================
   Community Hero – Main JavaScript
   Shared utilities, API helpers, and UI components
   ================================================================ */

'use strict';

// ── Config ────────────────────────────────────────────────────────
const API_BASE = 'http://localhost:5000/api';

const CATEGORY_ICONS = {
  'Pothole':                '🕳️',
  'Flooding':               '🌊',
  'Garbage':                '🗑️',
  'Streetlight':            '💡',
  'Graffiti':               '🎨',
  'Damaged Infrastructure': '🏗️',
  'Water Leak':             '💧',
  'Sewage':                 '🚽',
  'Tree Hazard':            '🌳',
  'Road Damage':            '🛣️',
  'Public Safety':          '🚨',
  'Other':                  '📌',
};

const SEVERITY_COLORS = {
  'Low':      '#34a853',
  'Medium':   '#f59e0b',
  'High':     '#ff6d00',
  'Critical': '#ea4335',
};

const STATUS_ICONS = {
  'Reported':    '📍',
  'In Progress': '🔧',
  'Resolved':    '✅',
};

// ── API Helpers ───────────────────────────────────────────────────
const API = {
  async get(path) {
    const res = await fetch(API_BASE + path);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return res.json();
  },

  async post(path, body) {
    const isFormData = body instanceof FormData;
    const res = await fetch(API_BASE + path, {
      method: 'POST',
      headers: isFormData ? {} : { 'Content-Type': 'application/json' },
      body: isFormData ? body : JSON.stringify(body),
    });
    return res.json();
  },

  async patch(path, body) {
    const res = await fetch(API_BASE + path, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    return res.json();
  },
};

// ── Toast Notifications ───────────────────────────────────────────
const Toast = (() => {
  let container = null;

  function getContainer() {
    if (!container) {
      container = document.createElement('div');
      container.className = 'toast-container';
      document.body.appendChild(container);
    }
    return container;
  }

  function show(message, type = 'info', duration = 4000) {
    const icons = { success: '✅', error: '❌', warning: '⚠️', info: 'ℹ️' };
    const el = document.createElement('div');
    el.className = `toast-notif ${type}`;
    el.innerHTML = `
      <span style="font-size:16px">${icons[type] || 'ℹ️'}</span>
      <span style="flex:1;font-weight:500">${message}</span>
      <button onclick="this.parentElement.remove()"
              style="background:none;border:none;cursor:pointer;color:#9ca3af;font-size:16px;padding:0;line-height:1">×</button>
    `;
    getContainer().appendChild(el);
    setTimeout(() => {
      el.classList.add('removing');
      setTimeout(() => el.remove(), 300);
    }, duration);
  }

  return { success: m => show(m, 'success'), error: m => show(m, 'error'),
           warning: m => show(m, 'warning'), info: m => show(m, 'info') };
})();

// ── Achievement Toast (special) ───────────────────────────────────
function showAchievementToast(badge) {
  const container = document.querySelector('.toast-container') ||
    (() => { const c = document.createElement('div'); c.className = 'toast-container'; document.body.appendChild(c); return c; })();

  const el = document.createElement('div');
  el.className = 'toast-notif';
  el.style.cssText = `
    border-left-color: ${badge.color || '#9c27b0'};
    background: linear-gradient(135deg, #fff, #f8f0ff);
    min-width: 300px;
  `;
  el.innerHTML = `
    <span style="font-size:28px">${badge.icon}</span>
    <div style="flex:1">
      <div style="font-weight:800;font-size:13px;color:#1a202c">🎉 Badge Unlocked!</div>
      <div style="font-weight:700;font-size:12px;color:${badge.color || '#9c27b0'}">${badge.name}</div>
      <div style="font-size:11px;color:#718096">${badge.desc}</div>
    </div>
    <button onclick="this.parentElement.remove()"
            style="background:none;border:none;cursor:pointer;color:#9ca3af;font-size:16px;padding:0;line-height:1">×</button>
  `;
  container.appendChild(el);
  setTimeout(() => { el.classList.add('removing'); setTimeout(() => el.remove(), 300); }, 6000);
}

// ── Points Toast ──────────────────────────────────────────────────
function showPointsToast(points, total, level, icon) {
  const container = document.querySelector('.toast-container') ||
    (() => { const c = document.createElement('div'); c.className = 'toast-container'; document.body.appendChild(c); return c; })();

  const el = document.createElement('div');
  el.className = 'toast-notif success';
  el.style.cssText = 'border-left-color: #9c27b0; min-width: 280px;';
  el.innerHTML = `
    <span style="font-size:22px">⚡</span>
    <div style="flex:1">
      <div style="font-weight:800;font-size:13px;color:#1a202c">+${points} Points Earned!</div>
      <div style="font-size:11px;color:#718096">${icon} ${level} · Total: <strong>${total}</strong> pts</div>
    </div>
    <button onclick="this.parentElement.remove()"
            style="background:none;border:none;cursor:pointer;color:#9ca3af;font-size:16px;padding:0;line-height:1">×</button>
  `;
  container.appendChild(el);
  setTimeout(() => { el.classList.add('removing'); setTimeout(() => el.remove(), 300); }, 4500);
}

// ── Handle Gamification Response ─────────────────────────────────
function handleGamification(gamification) {
  if (!gamification || !gamification.success) return;
  showPointsToast(
    gamification.points_earned,
    gamification.total_points,
    gamification.level,
    gamification.level_icon
  );
  (gamification.new_badges || []).forEach(badge => {
    setTimeout(() => showAchievementToast(badge), 800);
  });
}

// ── Loader ────────────────────────────────────────────────────────
const Loader = (() => {
  let overlay = null;

  function show(text = 'Processing…') {
    if (overlay) return;
    overlay = document.createElement('div');
    overlay.className = 'loader-overlay';
    overlay.innerHTML = `
      <div class="loader-box fade-in">
        <div class="loader-spinner"></div>
        <div class="loader-text">${text}</div>
      </div>`;
    document.body.appendChild(overlay);
  }

  function hide() {
    if (overlay) { overlay.remove(); overlay = null; }
  }

  return { show, hide };
})();

// ── Firebase Configuration & Init ─────────────────────────────────
// Configuration is now fetched dynamically from the backend

// ── Username Management (Firebase Auth) ───────────────────────────
const UserSession = (() => {
  let currentUser = null;
  let isAdminFlag = false;

  function getUsername()    { return currentUser ? currentUser.uid : ''; }
  function getDisplayName() { return currentUser ? currentUser.displayName : ''; }
  function getAdminId()     { return isAdminFlag ? 'admin_token' : ''; }
  function isAdmin()        { return isAdminFlag; }

  function isLoggedIn() { return !!currentUser; }

  async function logout() {
    if (firebase.apps.length) {
      await firebase.auth().signOut();
    }
    currentUser = null;
    isAdminFlag = false;
    window.location.reload();
  }

  async function promptIfNeeded() {
    // Rely on onAuthStateChanged to handle this, but if no user and on auth-required action:
    if (!isLoggedIn()) showUsernameModal();
  }

  function showUsernameModal() {
    const existing = document.getElementById('usernameModal');
    if (existing) return;

    const modal = document.createElement('div');
    modal.id = 'usernameModal';
    modal.style.cssText = `
      position:fixed;inset:0;background:rgba(15,25,35,0.75);
      display:flex;align-items:center;justify-content:center;
      z-index:99999;backdrop-filter:blur(6px);
    `;
    modal.innerHTML = `
      <div style="background:#fff;border-radius:16px;padding:36px;max-width:400px;width:90%;
                  box-shadow:0 20px 60px rgba(0,0,0,0.3);text-align:center">
        <div style="font-size:52px;margin-bottom:12px">🏙️</div>
        <h3 style="font-size:20px;font-weight:800;margin-bottom:6px;color:#1a202c">Welcome to Community Hero!</h3>
        <p style="font-size:13px;color:#718096;margin-bottom:24px">
          Sign in securely to earn points, report issues, and verify others.
        </p>
        
        <div style="display:flex;flex-direction:column;gap:12px;align-items:center">
          <button onclick="signInWithGoogle()"
                  style="background:#fff;color:#757575;border:1px solid #ddd;
                         padding:12px 24px;border-radius:4px;font-size:14px;font-weight:500;
                         cursor:pointer;font-family:inherit;display:flex;align-items:center;gap:12px;
                         box-shadow:0 1px 3px rgba(0,0,0,0.08);width:100%;justify-content:center">
            <img src="https://www.gstatic.com/firebasejs/ui/2.0.0/images/auth/google.svg" style="width:18px">
            Sign in with Google
          </button>
          <div style="margin-top:16px;font-size:12px;">
            <a href="#" onclick="adminCodeLogin(event)" style="color:#718096;text-decoration:underline;">City Official Login</a>
          </div>
        </div>
      </div>`;
    document.body.appendChild(modal);
  }

  // Handle Auth State Changes
  async function _handleAuthStateChange(user) {
    if (user) {
      currentUser = user;
      
      if (window.pendingAdmin) {
        isAdminFlag = true;
        window.pendingAdmin = false;
      }

      document.getElementById('usernameModal')?.remove();
      
      // Sync with backend gamification
      try {
        await API.post('/users/setup', { 
          username: user.uid, 
          display_name: user.displayName,
          email: user.email,
          is_admin: isAdminFlag
        });
      } catch(e) {}
      
      updateSidebarUser();
    } else {
      currentUser = null;
      updateSidebarUser();
    }
  }
  function setCurrentUserMock(user, isAdmin) {
     currentUser = user;
     isAdminFlag = isAdmin;
     updateSidebarUser();
  }

  return { getUsername, getDisplayName, getAdminId, isAdmin, isLoggedIn, promptIfNeeded, showUsernameModal, logout, setCurrentUserMock, _handleAuthStateChange };
})();

// Fetch config and init Firebase
window.initFirebaseAndAuth = async function() {
  try {
    const res = await API.get('/config/firebase');
    if (res.success && res.config && res.config.apiKey) {
      if (!firebase.apps.length) {
        firebase.initializeApp(res.config);
      }
      firebase.auth().onAuthStateChanged(async (user) => {
        UserSession._handleAuthStateChange(user);
      });
    }
  } catch(e) {
    console.error("Failed to initialize Firebase", e);
  }
};
initFirebaseAndAuth();

window.signInWithGoogle = async function() {
  if (typeof firebase === 'undefined' || !firebase.apps.length) {
    Toast.error('Firebase is not configured. Please add your API key in main.js');
    return;
  }
  const provider = new firebase.auth.GoogleAuthProvider();
  try {
    Loader.show('Signing in...');
    await firebase.auth().signInWithPopup(provider);
    Loader.hide();
    Toast.success('Signed in successfully!');
  } catch (error) {
    Loader.hide();
    Toast.error(error.message);
  }
};

window.adminCodeLogin = function(e) {
  e.preventDefault();
  const code = prompt("Enter City Official Admin Code:");
  if (code === "CITY_ADMIN_2026") {
    window.pendingAdmin = true;
    signInWithGoogle();
  } else if (code) {
    Toast.error("Invalid Admin Code");
  }
};

// ── Sidebar User Widget ───────────────────────────────────────────
function updateSidebarUser() {
  const el   = document.getElementById('sidebarUser');
  if (!el) return;
  const name = UserSession.getDisplayName();
  if (name) {
    el.innerHTML = `
      <div style="display:flex;flex-direction:column;gap:6px;">
        <div style="display:flex;align-items:center;gap:8px;padding:10px 12px;
                    background:rgba(26,115,232,0.1);border-radius:8px;cursor:pointer"
             onclick="window.location.href='profile.html'">
          <div style="width:30px;height:30px;background:linear-gradient(135deg,#1a73e8,#5b86e5);
                      border-radius:50%;display:flex;align-items:center;justify-content:center;
                      font-size:13px;font-weight:800;color:#fff;flex-shrink:0">
            ${name[0].toUpperCase()}
          </div>
          <div style="overflow:hidden">
            <div style="font-size:12px;font-weight:700;color:#fff;
                        white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${name}</div>
            <div style="font-size:10px;color:rgba(154,176,196,0.7)">View Profile →</div>
          </div>
        </div>
        <button onclick="UserSession.logout()"
                style="background:transparent;border:1px solid rgba(234,67,53,0.3);color:#ea4335;
                       padding:6px;border-radius:6px;font-size:11px;cursor:pointer;width:100%;transition:0.2s"
                onmouseover="this.style.background='rgba(234,67,53,0.1)'" onmouseout="this.style.background='transparent'">
          Log Out
        </button>
      </div>`;
  } else {
    el.innerHTML = `
      <button onclick="UserSession.showUsernameModal()"
              style="width:100%;background:rgba(26,115,232,0.1);border:1px dashed rgba(26,115,232,0.3);
                     color:#9ab0c4;padding:9px 12px;border-radius:8px;font-size:12px;
                     font-weight:600;cursor:pointer;font-family:inherit">
        👤 Sign In
      </button>`;
  }
}

// ── Sidebar Toggle ────────────────────────────────────────────────
function initSidebar() {
  const sidebar = document.querySelector('.sidebar');
  const toggle  = document.querySelector('.sidebar-toggle');
  const overlay = document.getElementById('sidebarOverlay');

  if (!sidebar || !toggle) return;

  toggle.addEventListener('click', () => {
    sidebar.classList.toggle('open');
    if (overlay) overlay.style.display = sidebar.classList.contains('open') ? 'block' : 'none';
  });

  if (overlay) {
    overlay.addEventListener('click', () => {
      sidebar.classList.remove('open');
      overlay.style.display = 'none';
    });
  }
}

// ── Active Nav Item ───────────────────────────────────────────────
function markActiveNav() {
  const currentPage = window.location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('.nav-item').forEach(a => {
    const href = a.getAttribute('href') || '';
    if (href === currentPage || (currentPage === '' && href === 'index.html')) {
      a.classList.add('active');
    }
  });
}

// ── Time Formatting ───────────────────────────────────────────────
function timeAgo(isoString) {
  if (!isoString) return 'Unknown';
  const diff = (Date.now() - new Date(isoString).getTime()) / 1000;
  if (diff < 60)    return 'Just now';
  if (diff < 3600)  return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
}

function formatDate(isoString) {
  if (!isoString) return '—';
  return new Date(isoString).toLocaleDateString('en-IN', {
    day: '2-digit', month: 'short', year: 'numeric'
  });
}

// ── Severity Badge ────────────────────────────────────────────────
function severityBadge(severity) {
  return `<span class="badge-severity sev-${severity}">${severity}</span>`;
}

// ── Status Badge ──────────────────────────────────────────────────
function statusBadge(status) {
  const cls = 'status-' + status.replace(' ', '-');
  return `<span class="badge-status ${cls}">${STATUS_ICONS[status] || ''} ${status}</span>`;
}

// ── Category Icon ─────────────────────────────────────────────────
function categoryIcon(cat) {
  return CATEGORY_ICONS[cat] || '📌';
}

function buildIssueCard(issue) {
  const imgEl = issue.image_b64
    ? `<img src="data:image/jpeg;base64,${issue.image_b64}" class="issue-card-img" alt="Issue photo">`
    : `<div class="issue-card-img-placeholder">${categoryIcon(issue.category)}</div>`;

  return `
    <div class="issue-card fade-in" onclick="openIssueDetail('${issue.id}')" id="card-${issue.id}">
      ${imgEl}
      <div class="issue-card-body">
        <div class="issue-card-title">${issue.title || 'Community Issue'}</div>
        <div class="issue-card-meta">
          <span>${categoryIcon(issue.category)}</span>
          <span>${issue.category || 'Other'}</span>
          <span>•</span>
          <span>📍 ${issue.location || 'Unknown'}</span>
        </div>
        <div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">
          ${severityBadge(issue.severity || 'Medium')}
          ${statusBadge(issue.status || 'Reported')}
        </div>
      </div>
      <div class="issue-card-footer">
        <span style="font-size:12px;color:var(--text-muted)">${timeAgo(issue.created_at)}</span>
        <button class="verify-btn" onclick="event.stopPropagation();verifyIssue('${issue.id}',this)">
          👍 <span class="vc-${issue.id}">${issue.verifications || 0}</span>
        </button>
      </div>
    </div>`;
}

// ── Verify Issue ──────────────────────────────────────────────────
async function verifyIssue(issueId, btn) {
  try {
    const body = { username: UserSession.getUsername(), display_name: UserSession.getDisplayName() };
    const res  = await API.post(`/issues/${issueId}/verify`, body);
    if (res.success) {
      const countEl = document.querySelector(`.vc-${issueId}`);
      if (countEl) countEl.textContent = res.verifications;
      btn.classList.add('verified');
      Toast.success('Issue verified! Thank you for your contribution.');
      if (res.gamification) handleGamification(res.gamification);
    } else {
      Toast.warning(res.error || 'Could not verify issue.');
    }
  } catch (e) {
    Toast.error('Network error. Please try again.');
  }
}

// ── Open Issue Detail ─────────────────────────────────────────────
function openIssueDetail(issueId) {
  window.location.href = `issue_detail.html?id=${issueId}`;
}

// ── Number Counter Animation ──────────────────────────────────────
function animateCounter(el, target, duration = 1200) {
  if (!el) return;
  let startTime = null;
  const step = (timestamp) => {
    if (!startTime) startTime = timestamp;
    const progress = Math.min((timestamp - startTime) / duration, 1);
    el.textContent = Math.floor(progress * target);
    if (progress < 1) requestAnimationFrame(step);
    else el.textContent = target;
  };
  requestAnimationFrame(step);
}

// ── Admin Live Notifications ────────────────────────────────────────
let lastSeenIssueId = sessionStorage.getItem('ch_last_issue_id') || null;

function showAdminNotification(issue) {
  const container = document.querySelector('.toast-container') ||
    (() => { const c = document.createElement('div'); c.className = 'toast-container'; document.body.appendChild(c); return c; })();

  const el = document.createElement('div');
  el.className = 'toast-notif';
  el.style.cssText = 'border-left-color: #ea4335; min-width: 300px; cursor: pointer; background: linear-gradient(135deg, #fff, #fef2f2); box-shadow: 0 10px 25px rgba(234,67,53,0.2)';
  el.onclick = () => window.location.href = `issue_detail.html?id=${issue.id}`;
  el.innerHTML = `
    <span style="font-size:24px">🚨</span>
    <div style="flex:1">
      <div style="font-weight:800;font-size:13px;color:#ea4335">New Issue Reported!</div>
      <div style="font-size:12px;font-weight:600;color:#1a202c">${issue.title || 'Community Issue'}</div>
      <div style="font-size:11px;color:#718096">📍 ${issue.location || 'Unknown location'}</div>
      <div style="font-size:10px;color:#ea4335;margin-top:4px;font-weight:700">Click to view & respond →</div>
    </div>
    <button onclick="event.stopPropagation(); this.parentElement.remove()"
            style="background:none;border:none;cursor:pointer;color:#9ca3af;font-size:16px;padding:0;line-height:1">×</button>
  `;
  container.appendChild(el);
  setTimeout(() => { el.classList.add('removing'); setTimeout(() => el.remove(), 300); }, 10000);
}

async function pollForNewIssues() {
  if (!UserSession.isAdmin()) return;
  try {
    const res = await API.get('/issues/latest');
    if (res.success && res.issue) {
      const issue = res.issue;
      if (!lastSeenIssueId) {
        lastSeenIssueId = issue.id;
        sessionStorage.setItem('ch_last_issue_id', issue.id);
        return;
      }
      if (issue.id !== lastSeenIssueId) {
        lastSeenIssueId = issue.id;
        sessionStorage.setItem('ch_last_issue_id', issue.id);
        showAdminNotification(issue);
      }
    }
  } catch (e) { /* silent fail */ }
}

// ── Init on DOM Ready ─────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  initSidebar();
  markActiveNav();
  updateSidebarUser();
  UserSession.promptIfNeeded();
  
  if (UserSession.isAdmin()) {
    setTimeout(pollForNewIssues, 2000);
    setInterval(pollForNewIssues, 10000);
  }
});
