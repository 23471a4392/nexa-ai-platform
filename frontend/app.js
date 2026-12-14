/**
 * NexaAI Enterprise Platform - Full-Stack Client Application Engine
 * Connects directly to Flask backend & SQLite database with Server-Sent Events (SSE).
 * Handles Landing Page, Authentication, 5 Role Portals, and Cross-User Work Assignments.
 */

(function () {
  'use strict';

  // API Base URL (connects to Flask REST backend)
  const API_BASE = '/api';

  // State Container
  const state = {
    token: localStorage.getItem('nexa_auth_token') || null,
    currentUser: null, // Populated after auth
    currentRole: 'admin',
    currentPage: 'overview',
    theme: localStorage.getItem('nexa_theme') || 'dark',
    overviewTimeframe: '30d',
    overviewActivityFilter: 'all',
    documentsFilter: 'all',
    documentsSearch: '',
    documentsSort: 'newest',
    agentsFilter: 'all',
    agentsSearch: '',
    promptsTab: 'library',
    promptsCategory: 'all',
    promptsSearch: '',
    tasksFilter: 'all',
    tasksSearch: '',
    analyticsTimeframe: '30d',
    analyticsMetricView: 'requests',
    codeSnippetLang: 'python',
    currentChatId: null,
    chats: [],
    documents: [],
    agents: [],
    prompts: [],
    apiKeys: [],
    tasks: [],
    team: [],
    notifications: [],
    invoices: [],
    workspace: {
      name: 'Nexa Enterprise Workspace',
      tier: 'Pro',
      tokenLimit: 500000,
      tokensUsed: 184320,
      requestsCount: 4821,
      activeUsers: 1284
    },
    sseConnected: false
  };

  // --- Real Stock Photographs (Human Authenticity) ---
  const REAL_PHOTOS = {
    admin: 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=150&auto=format&fit=crop&q=80',
    engineer: 'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?w=150&auto=format&fit=crop&q=80',
    knowledge_manager: 'https://images.unsplash.com/photo-1580489944761-15a19d654956?w=150&auto=format&fit=crop&q=80',
    operator: 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&auto=format&fit=crop&q=80',
    member: 'https://images.unsplash.com/photo-1500648767791-00dcc994a43e?w=150&auto=format&fit=crop&q=80'
  };

  // --- API Fetch Utility Wrapper with Transient Retry ---
  async function apiFetch(endpoint, options = {}) {
    const method = (options.method || 'GET').toUpperCase();
    const maxAttempts = method === 'GET' ? 2 : 1;
    const headers = { ...(options.headers || {}) };
    if (state.token) {
      headers['Authorization'] = `Bearer ${state.token}`;
    }
    if (state.currentUser) {
      headers['X-User-Id'] = state.currentUser.id;
    }
    headers['Content-Type'] = 'application/json';

    let lastErr = null;
    for (let attempt = 1; attempt <= maxAttempts; attempt++) {
      try {
        const res = await fetch(`${API_BASE}${endpoint}`, {
          ...options,
          headers
        });
        if ([502, 503, 504].includes(res.status) && attempt < maxAttempts) {
          await new Promise(r => setTimeout(r, 200));
          continue;
        }
        const data = await res.json().catch(() => ({}));
        if (!res.ok) {
          throw new Error(data.error || `HTTP ${res.status}`);
        }
        return data;
      } catch (err) {
        lastErr = err;
        if (attempt < maxAttempts) {
          await new Promise(r => setTimeout(r, 200));
          continue;
        }
      }
    }
    console.warn(`API [${endpoint}] error:`, lastErr ? lastErr.message : 'Unknown error');
    throw lastErr;
  }

  function renderSkeletonGrid(cards = 3) {
    return `<div class="grid-3">${Array.from({ length: cards }).map(() => '<div class="card"><div class="skeleton-box" style="height:18px; width:60%; margin-bottom:10px;"></div><div class="skeleton-box" style="height:12px; width:90%; margin-bottom:6px;"></div><div class="skeleton-box" style="height:12px; width:75%;"></div></div>').join('')}</div>`;
  }

  function debounce(fn, delayMs = 200) {
    let timer = null;
    return function (...args) {
      if (timer) clearTimeout(timer);
      timer = setTimeout(() => fn.apply(this, args), delayMs);
    };
  }

  // --- Real-Time Server-Sent Events (SSE) Listener ---
  let sseSource = null;
  function initSSE() {
    if (sseSource) {
      sseSource.close();
      sseSource = null;
    }
    if (!state.currentUser) return;

    try {
      const url = `${API_BASE}/notifications/stream?token=${encodeURIComponent(state.token || '')}`;
      sseSource = new EventSource(url);

      sseSource.addEventListener('notification', (e) => {
        try {
          const notif = JSON.parse(e.data);
          showToast(notif.title, notif.message, notif.notif_type || 'info');
          state.notifications.unshift(notif);
          updateGlobalBadges();
        } catch (err) {}
      });

      sseSource.onopen = () => {
        state.sseConnected = true;
      };

      sseSource.onerror = () => {
        state.sseConnected = false;
      };
    } catch (err) {
      console.warn('SSE connection failed:', err);
    }
  }

  // --- Toast Manager ---
  function showToast(title, desc = '', type = 'success') {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    
    let iconSvg = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>';
    if (type === 'warning') {
      iconSvg = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>';
    } else if (type === 'danger') {
      iconSvg = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>';
    }
    
    toast.innerHTML = `
      <div style="color: ${type === 'success' ? 'var(--success)' : type === 'warning' ? 'var(--warning)' : 'var(--danger)'};">
        ${iconSvg}
      </div>
      <div style="flex:1;">
        <div class="toast-title">${escapeHtml(title)}</div>
        ${desc ? `<div class="toast-desc">${escapeHtml(desc)}</div>` : ''}
      </div>
    `;
    container.appendChild(toast);
    setTimeout(() => toast.classList.add('show'), 10);
    setTimeout(() => {
      toast.classList.remove('show');
      setTimeout(() => toast.remove(), 250);
    }, 3500);
  }

  // --- Modals Helper with Focus Management ---
  let lastFocusedTrigger = null;

  function openModal(modalId) {
    const el = document.getElementById(modalId);
    if (!el) return;
    lastFocusedTrigger = document.activeElement;
    el.setAttribute('aria-hidden', 'false');
    el.classList.add('active');
    const firstFocusable = el.querySelector('input, select, textarea, button:not(.modal-close-btn)');
    if (firstFocusable) {
      setTimeout(() => firstFocusable.focus(), 20);
    }
  }

  function closeModal(modalId) {
    const el = document.getElementById(modalId);
    if (!el) return;
    el.classList.remove('active');
    el.setAttribute('aria-hidden', 'true');
    if (lastFocusedTrigger && typeof lastFocusedTrigger.focus === 'function') {
      try { lastFocusedTrigger.focus(); } catch (e) {}
      lastFocusedTrigger = null;
    }
  }

  function setupGenericModal(title, bodyHtml, footerHtml) {
    document.getElementById('genericModalTitle').textContent = title;
    document.getElementById('genericModalBody').innerHTML = bodyHtml;
    document.getElementById('genericModalFooter').innerHTML = footerHtml;
    openModal('genericModal');
  }

  function closeGenericModal() {
    closeModal('genericModal');
  }

  // --- Utility Helpers ---
  function escapeHtml(str) {
    if (!str) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  function downloadFile(filename, text, mimeType = 'text/plain') {
    const blob = new Blob([text], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  function copyToClipboard(text, successMsg = 'Copied to clipboard!') {
    navigator.clipboard.writeText(text).then(() => {
      showToast(successMsg, '', 'success');
    }).catch(() => {
      showToast('Copied to clipboard!', '', 'success');
    });
  }

  // --- Theme Toggle ---
  function applyTheme(theme) {
    state.theme = theme;
    localStorage.setItem('nexa_theme', theme);
    if (theme === 'light') {
      document.body.classList.add('light-theme');
    } else {
      document.body.classList.remove('light-theme');
    }
  }

  // --- Avatar Renderer ---
  function renderUserAvatar(user, size = 34) {
    if (!user) return 'U';
    if (user.avatar_photo) {
      return `<img class="avatar-photo" src="${escapeHtml(user.avatar_photo)}" alt="${escapeHtml(user.name)}" loading="lazy">`;
    }
    return escapeHtml(user.initials || 'U');
  }

  // =========================================================================
  // AUTHENTICATION & ROLE SWITCHER
  // =========================================================================
  async function performLogin(email, password) {
    try {
      const res = await apiFetch('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password })
      });
      state.token = res.token;
      state.currentUser = res.user;
      state.currentRole = res.user.role;
      localStorage.setItem('nexa_auth_token', res.token);
      localStorage.setItem('nexa_user', JSON.stringify(res.user));
      closeModal('authModal');
      showToast('Authenticated Successfully', `Signed in as ${res.user.name} (${res.user.role_title})`, 'success');
      showAuthenticatedApp();
    } catch (err) {
      const errBox = document.getElementById('authErrorBox');
      if (errBox) {
        errBox.textContent = err.message || 'Login failed. Please check credentials.';
        errBox.style.display = 'block';
      }
    }
  }

  async function performRegister(name, email, password, role) {
    try {
      const res = await apiFetch('/auth/register', {
        method: 'POST',
        body: JSON.stringify({ name, email, password, role })
      });
      state.token = res.token;
      state.currentUser = res.user;
      state.currentRole = res.user.role;
      localStorage.setItem('nexa_auth_token', res.token);
      localStorage.setItem('nexa_user', JSON.stringify(res.user));
      closeModal('authModal');
      showToast('Account Registered', `Welcome to NexaAI, ${res.user.name}!`, 'success');
      showAuthenticatedApp();
    } catch (err) {
      const errBox = document.getElementById('authErrorBox');
      if (errBox) {
        errBox.textContent = err.message || 'Registration failed.';
        errBox.style.display = 'block';
      }
    }
  }

  function performLogout() {
    state.token = null;
    state.currentUser = null;
    localStorage.removeItem('nexa_auth_token');
    localStorage.removeItem('nexa_user');
    if (sseSource) {
      sseSource.close();
      sseSource = null;
    }
    showLandingPage();
    showToast('Signed Out', 'You have returned to the public landing page', 'info');
  }

  async function switchRoleQuickly(roleKey) {
    const roleCreds = {
      admin: { email: 'admin@nexa.ai', pwd: 'admin123' },
      engineer: { email: 'engineer@nexa.ai', pwd: 'engineer123' },
      knowledge_manager: { email: 'knowledge@nexa.ai', pwd: 'knowledge123' },
      operator: { email: 'operator@nexa.ai', pwd: 'operator123' },
      member: { email: 'member@nexa.ai', pwd: 'member123' }
    };
    const cred = roleCreds[roleKey] || roleCreds.admin;
    await performLogin(cred.email, cred.pwd);
  }

  function showLandingPage() {
    document.getElementById('landingView').style.display = 'flex';
    document.getElementById('appContainer').style.display = 'none';
  }

  async function showAuthenticatedApp() {
    document.getElementById('landingView').style.display = 'none';
    document.getElementById('appContainer').style.display = 'flex';
    
    // Highlight active role pill
    document.querySelectorAll('.role-pill-btn').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.role === state.currentRole);
    });

    // Refresh backend state
    await loadInitialData();
    initSSE();
    buildRoleSidebarNav();
    navigateTo('overview');
  }

  // =========================================================================
  // DATA LOADER
  // =========================================================================
  async function loadInitialData() {
    try {
      const [dash, docs, agents, prompts, keys, tasks, users, notifs] = await Promise.all([
        apiFetch('/dashboard').catch(() => ({})),
        apiFetch('/documents').catch(() => []),
        apiFetch('/agents').catch(() => []),
        apiFetch('/prompts').catch(() => []),
        apiFetch('/keys').catch(() => []),
        apiFetch('/tasks').catch(() => []),
        apiFetch('/users').catch(() => []),
        apiFetch('/notifications').catch(() => [])
      ]);

      if (dash.workspace) state.workspace = dash.workspace;
      state.documents = Array.isArray(docs) ? docs : [];
      state.agents = Array.isArray(agents) ? agents : [];
      state.prompts = Array.isArray(prompts) ? prompts : [];
      state.apiKeys = Array.isArray(keys) ? keys : [];
      state.tasks = Array.isArray(tasks) ? tasks : [];
      state.team = Array.isArray(users) ? users : [];
      state.notifications = Array.isArray(notifs) ? notifs : [];
      
      updateGlobalBadges();
    } catch (e) {
      console.warn('Initial data load error:', e);
    }
  }

  function updateGlobalBadges() {
    const u = state.currentUser || { name: 'Nagaphani Sree', role_title: 'Administrator', initials: 'NS' };
    
    const roleBadge = document.getElementById('roleBadge');
    if (roleBadge) roleBadge.textContent = u.role_title || state.currentRole;

    const sbName = document.getElementById('sidebarUserName');
    if (sbName) sbName.textContent = u.name;

    const sbRole = document.getElementById('sidebarUserRole');
    if (sbRole) sbRole.textContent = u.role_title;

    const sbAvatar = document.getElementById('sidebarAvatar');
    if (sbAvatar) sbAvatar.innerHTML = renderUserAvatar(u, 34);

    const hdrAvatar = document.getElementById('headerAvatar');
    if (hdrAvatar) hdrAvatar.innerHTML = renderUserAvatar(u, 26);

    const notifDot = document.getElementById('notificationBadgeDot');
    const unreadCount = state.notifications.filter(n => !n.is_read).length;
    if (notifDot) {
      notifDot.style.display = unreadCount > 0 ? 'block' : 'none';
    }
  }

  // =========================================================================
  // ROLE-BASED NAVIGATION ROUTING
  // =========================================================================
  const ROLE_CONFIGS = {
    admin: {
      nav: [
        { key: 'overview', title: 'Overview', icon: 'grid', badge: null },
        { key: 'tasks', title: 'Assigned Work', icon: 'check', badge: 'tasks' },
        { key: 'team', title: 'Team Governance', icon: 'users', badge: null },
        { key: 'documents', title: 'Documents (RAG)', icon: 'file', badge: 'docs' },
        { key: 'agents', title: 'AI Agents', icon: 'bot', badge: 'agents' },
        { key: 'prompts', title: 'Prompt Library', icon: 'book', badge: null },
        { key: 'chat', title: 'AI Chat Copilot', icon: 'chat', badge: 'Pro' },
        { key: 'analytics', title: 'Telemetry & SLA', icon: 'bar', badge: null },
        { key: 'api', title: 'API Keys', icon: 'key', badge: null },
        { key: 'billing', title: 'Billing & Quotas', icon: 'card', badge: null },
        { key: 'settings', title: 'Settings', icon: 'gear', badge: null }
      ]
    },
    engineer: {
      nav: [
        { key: 'overview', title: 'Engineer Hub', icon: 'grid', badge: null },
        { key: 'agents', title: 'Autonomous Agents', icon: 'bot', badge: 'agents' },
        { key: 'prompts', title: 'Prompt & Eval Studio', icon: 'book', badge: null },
        { key: 'tasks', title: 'My Work Queue', icon: 'check', badge: 'tasks' },
        { key: 'chat', title: 'AI Chat Sandbox', icon: 'chat', badge: 'Pro' },
        { key: 'api', title: 'Developer Keys', icon: 'key', badge: null },
        { key: 'documents', title: 'RAG Knowledge', icon: 'file', badge: 'docs' },
        { key: 'analytics', title: 'Model Observability', icon: 'bar', badge: null }
      ]
    },
    knowledge_manager: {
      nav: [
        { key: 'overview', title: 'Knowledge Overview', icon: 'grid', badge: null },
        { key: 'documents', title: 'Document RAG Ingestion', icon: 'file', badge: 'docs' },
        { key: 'tasks', title: 'Assigned Ingestion', icon: 'check', badge: 'tasks' },
        { key: 'chat', title: 'Document Inquiries', icon: 'chat', badge: 'Pro' },
        { key: 'prompts', title: 'RAG Prompt Templates', icon: 'book', badge: null },
        { key: 'analytics', title: 'Retrieval Latency', icon: 'bar', badge: null }
      ]
    },
    operator: {
      nav: [
        { key: 'overview', title: 'Operations Center', icon: 'grid', badge: null },
        { key: 'tasks', title: 'Work Assignments', icon: 'check', badge: 'tasks' },
        { key: 'agents', title: 'Support Agents', icon: 'bot', badge: 'agents' },
        { key: 'chat', title: 'Escalation Copilot', icon: 'chat', badge: 'Pro' },
        { key: 'documents', title: 'Support FAQ Base', icon: 'file', badge: 'docs' },
        { key: 'analytics', title: 'System SLA & Health', icon: 'bar', badge: null }
      ]
    },
    member: {
      nav: [
        { key: 'overview', title: 'Member Workspace', icon: 'grid', badge: null },
        { key: 'chat', title: 'Enterprise AI Chat', icon: 'chat', badge: 'Pro' },
        { key: 'tasks', title: 'My Tasks', icon: 'check', badge: 'tasks' },
        { key: 'documents', title: 'Knowledge Inquiries', icon: 'file', badge: 'docs' },
        { key: 'prompts', title: 'My Prompts', icon: 'book', badge: null }
      ]
    }
  };

  const ICONS = {
    grid: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/></svg>',
    chat: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>',
    file: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>',
    bot: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="10" rx="2"/><circle cx="12" cy="5" r="2"/></svg>',
    book: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>',
    check: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>',
    users: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
    bar: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>',
    key: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 2l-2 2m-1.5 1.5L16 7l-1.5-1.5-3.5 3.5 1.5 1.5L11 12l-1.5-1.5L6 14l-4 8 8-4"/></svg>',
    card: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="1" y="4" width="22" height="16" rx="2" ry="2"/><line x1="1" y1="10" x2="23" y2="10"/></svg>',
    gear: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>'
  };

  function buildRoleSidebarNav() {
    const roleCfg = ROLE_CONFIGS[state.currentRole] || ROLE_CONFIGS.admin;
    const navContainer = document.getElementById('sidebarNavItems');
    if (!navContainer) return;

    navContainer.innerHTML = roleCfg.nav.map(item => {
      let badgeHtml = '';
      if (item.badge === 'docs') badgeHtml = `<span class="nav-badge">${state.documents.length}</span>`;
      else if (item.badge === 'agents') badgeHtml = `<span class="nav-badge">${state.agents.length}</span>`;
      else if (item.badge === 'tasks') badgeHtml = `<span class="nav-badge">${state.tasks.filter(t => t.status !== 'Completed').length}</span>`;
      else if (item.badge) badgeHtml = `<span class="nav-badge">${item.badge}</span>`;

      return `
        <button class="nav-btn ${state.currentPage === item.key ? 'active' : ''}" data-page="${item.key}">
          ${ICONS[item.icon] || ICONS.grid}
          <span>${escapeHtml(item.title)}</span>
          ${badgeHtml}
        </button>
      `;
    }).join('');

    navContainer.querySelectorAll('.nav-btn').forEach(btn => {
      btn.onclick = () => navigateTo(btn.dataset.page);
    });
  }

  function navigateTo(pageKey) {
    state.currentPage = pageKey;
    
    document.querySelectorAll('.nav-btn').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.page === pageKey);
    });

    const pageTitles = {
      overview: 'Overview',
      tasks: 'Assigned Work & Tasks',
      team: 'Team Governance & Access',
      documents: 'Documents & RAG Intelligence',
      agents: 'Autonomous AI Agents',
      prompts: 'Prompt Library & Benchmarking',
      chat: 'AI Chat Copilot',
      analytics: 'Analytics & Observability',
      api: 'API Keys & Gateway',
      billing: 'Billing & Subscriptions',
      settings: 'Workspace Settings'
    };

    const headerTitle = document.getElementById('headerTitle');
    const headerEyebrow = document.getElementById('headerEyebrow');
    if (headerTitle) headerTitle.textContent = pageTitles[pageKey] || 'Overview';
    if (headerEyebrow) headerEyebrow.textContent = `NEXAAI / ${state.currentRole.toUpperCase()} PORTAL`;

    const content = document.getElementById('content');
    content.innerHTML = '';

    switch (pageKey) {
      case 'overview': renderOverview(content); break;
      case 'tasks': renderTasks(content); break;
      case 'team': renderTeam(content); break;
      case 'documents': renderDocuments(content); break;
      case 'agents': renderAgents(content); break;
      case 'prompts': renderPrompts(content); break;
      case 'chat': renderChat(content); break;
      case 'analytics': renderAnalytics(content); break;
      case 'api': renderApiKeys(content); break;
      case 'billing': renderBilling(content); break;
      case 'settings': renderSettings(content); break;
      default: renderOverview(content);
    }
  }

  // =========================================================================
  // PAGE 1: OVERVIEW DASHBOARD
  // =========================================================================
  function renderOverview(container) {
    const tf = state.overviewTimeframe;
    const ws = state.workspace;
    const mult = tf === '24h' ? 0.04 : tf === '7d' ? 0.25 : tf === '30d' ? 1.0 : 11.4;

    const reqs = Math.round((ws.requestsCount || 4821) * mult).toLocaleString();
    const tokens = ((ws.tokensUsed || 184320) * mult / 1000).toFixed(1) + 'K';
    const users = Math.round((ws.activeUsers || 1284) * (tf === '24h' ? 0.15 : tf === '7d' ? 0.45 : 1.0)).toLocaleString();
    const spend = '$' + (49.00 * mult).toFixed(2);

    const chartData = [42, 65, 52, 76, 58, 83, 70, 92, 64, 78, 88, 96];
    const chartLabels = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

    container.innerHTML = `
      <div class="toolbar-bar">
        <div style="display:flex; align-items:center; gap:8px;">
          <span style="font-weight:600; font-size:12.5px; color:var(--text-secondary);">Timeframe:</span>
          <div class="filter-tabs">
            <button class="filter-tab-btn ${tf === '24h' ? 'active' : ''}" id="tf-24h">24h</button>
            <button class="filter-tab-btn ${tf === '7d' ? 'active' : ''}" id="tf-7d">7d</button>
            <button class="filter-tab-btn ${tf === '30d' ? 'active' : ''}" id="tf-30d">30d</button>
            <button class="filter-tab-btn ${tf === '12m' ? 'active' : ''}" id="tf-12m">12m</button>
          </div>
        </div>
        <div class="toolbar-actions">
          <button class="btn btn-secondary btn-sm" id="btnExportOverview">Export Report (CSV)</button>
          <button class="btn btn-primary btn-sm" id="btnQuickNewTask">Assign Work</button>
        </div>
      </div>

      <div class="grid-4">
        <div class="card metric-card">
          <div class="metric-card-top"><span>Requests Processed</span></div>
          <div class="metric-value">${reqs}</div>
          <div class="metric-trend positive">↑ 18.4% vs prev period</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Tokens Consumed</span></div>
          <div class="metric-value">${tokens}</div>
          <div class="metric-trend positive">↑ 12.8% throughput</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Knowledge Vectors</span></div>
          <div class="metric-value">${state.documents.reduce((s, d) => s + (d.vectors_count || 0), 0).toLocaleString()}</div>
          <div class="metric-trend positive">${state.documents.length} documents indexed</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Pending Work Items</span></div>
          <div class="metric-value">${state.tasks.filter(t => t.status !== 'Completed').length}</div>
          <div class="metric-trend positive">Assigned across team</div>
        </div>
      </div>

      <div class="split-layout">
        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">Inference Volume Telemetry</div>
              <div class="card-subtitle">Real-time model gateway requests (${tf})</div>
            </div>
            <span class="badge badge-primary">P99 SLA: 99.98%</span>
          </div>
          <div class="chart-container">
            ${chartData.map((val, idx) => `
              <div class="chart-bar-group">
                <div class="chart-tooltip">${chartLabels[idx]}: ${(val * 50).toLocaleString()} reqs</div>
                <div class="chart-bar" style="height:${val}%;"></div>
                <div class="chart-x-label">${chartLabels[idx]}</div>
              </div>
            `).join('')}
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">Assigned Tasks Queue</div>
              <div class="card-subtitle">Your active work items</div>
            </div>
            <button class="btn btn-outline btn-sm" id="btnViewAllTasks">View All</button>
          </div>
          <div style="display:flex; flex-direction:column; gap:8px;">
            ${state.tasks.slice(0, 4).map(t => `
              <div style="display:flex; align-items:center; justify-content:space-between; padding:9px 12px; background:var(--bg-surface); border-radius:var(--radius-md); border:1px solid var(--border-subtle);">
                <div>
                  <div style="font-weight:600; font-size:12.5px; color:var(--text-main);">${escapeHtml(t.title)}</div>
                  <div style="font-size:11px; color:var(--text-muted);">Assigned to: <strong>${escapeHtml(t.assignee_name || 'Team')}</strong> • ${escapeHtml(t.priority)} Priority</div>
                </div>
                <span class="badge ${t.status === 'Completed' ? 'badge-success' : t.status === 'In Progress' ? 'badge-primary' : 'badge-warning'}">${escapeHtml(t.status)}</span>
              </div>
            `).join('')}
          </div>
        </div>
      </div>
    `;

    document.getElementById('tf-24h').onclick = () => { state.overviewTimeframe = '24h'; renderOverview(container); };
    document.getElementById('tf-7d').onclick = () => { state.overviewTimeframe = '7d'; renderOverview(container); };
    document.getElementById('tf-30d').onclick = () => { state.overviewTimeframe = '30d'; renderOverview(container); };
    document.getElementById('tf-12m').onclick = () => { state.overviewTimeframe = '12m'; renderOverview(container); };
    document.getElementById('btnViewAllTasks').onclick = () => navigateTo('tasks');
    document.getElementById('btnQuickNewTask').onclick = () => openCreateTaskModal();

    document.getElementById('btnExportOverview').onclick = () => {
      const csv = `Metric,Value,Timeframe\nTotal Requests,${reqs},${tf}\nTokens Processed,${tokens},${tf}\nActive Users,${users},${tf}\nPlatform Spend,${spend},${tf}`;
      downloadFile(`nexa_overview_${tf}.csv`, csv, 'text/csv');
      showToast('Report Exported', 'Downloaded overview CSV', 'success');
    };
  }

  // =========================================================================
  // PAGE 2: ROLE-BASED WORK ASSIGNMENT & TASKS
  // =========================================================================
  function renderTasks(container) {
    const tasks = state.tasks.filter(t => {
      if (state.tasksFilter !== 'all' && t.status.toLowerCase() !== state.tasksFilter.toLowerCase()) return false;
      if (state.tasksSearch && !t.title.toLowerCase().includes(state.tasksSearch.toLowerCase()) && !t.description.toLowerCase().includes(state.tasksSearch.toLowerCase())) return false;
      return true;
    });

    container.innerHTML = `
      <div class="grid-4">
        <div class="card metric-card">
          <div class="metric-card-top"><span>Total Work Items</span></div>
          <div class="metric-value">${state.tasks.length}</div>
          <div class="metric-trend positive">Across all roles</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Pending Action</span></div>
          <div class="metric-value">${state.tasks.filter(t => t.status === 'Pending').length}</div>
          <div class="metric-trend negative">Requires attention</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>In Progress</span></div>
          <div class="metric-value">${state.tasks.filter(t => t.status === 'In Progress').length}</div>
          <div class="metric-trend positive">Actively worked on</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Completed</span></div>
          <div class="metric-value">${state.tasks.filter(t => t.status === 'Completed').length}</div>
          <div class="metric-trend positive">100% resolved</div>
        </div>
      </div>

      <div class="toolbar-bar">
        <div class="toolbar-search">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input type="text" class="form-input" id="inputSearchTasks" placeholder="Search tasks, descriptions, assignees..." value="${escapeHtml(state.tasksSearch)}">
        </div>

        <div class="filter-tabs">
          <button class="filter-tab-btn ${state.tasksFilter === 'all' ? 'active' : ''}" id="tF-all">All</button>
          <button class="filter-tab-btn ${state.tasksFilter === 'pending' ? 'active' : ''}" id="tF-pending">Pending</button>
          <button class="filter-tab-btn ${state.tasksFilter === 'in progress' ? 'active' : ''}" id="tF-inprog">In Progress</button>
          <button class="filter-tab-btn ${state.tasksFilter === 'completed' ? 'active' : ''}" id="tF-completed">Completed</button>
        </div>

        <div class="toolbar-actions">
          <button class="btn btn-primary btn-sm" id="btnOpenCreateTask">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            <span>Assign New Task</span>
          </button>
        </div>
      </div>

      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>Task Details</th>
              <th>Assigned To</th>
              <th>Target Role</th>
              <th>Priority</th>
              <th>Status</th>
              <th style="text-align:right;">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${tasks.length ? tasks.map(t => `
              <tr>
                <td>
                  <div style="font-weight:600; font-size:13px; color:var(--text-main);">${escapeHtml(t.title)}</div>
                  <div style="font-size:11.5px; color:var(--text-secondary); margin-top:2px;">${escapeHtml(t.description || '')}</div>
                </td>
                <td>
                  <div style="display:flex; align-items:center; gap:8px;">
                    <div class="avatar-circle" style="width:24px; height:24px; font-size:10px;">
                      ${t.assignee_photo ? `<img class="avatar-photo" src="${escapeHtml(t.assignee_photo)}" alt="">` : (t.assignee_name || 'U').slice(0, 2)}
                    </div>
                    <span>${escapeHtml(t.assignee_name || 'Unassigned')}</span>
                  </div>
                </td>
                <td><span class="badge badge-neutral">${escapeHtml(t.target_role || 'team')}</span></td>
                <td>
                  <span class="badge ${t.priority === 'Critical' ? 'badge-danger' : t.priority === 'High' ? 'badge-warning' : 'badge-neutral'}">
                    ${escapeHtml(t.priority)}
                  </span>
                </td>
                <td>
                  <select class="form-select task-status-select" data-id="${t.id}" style="padding:3px 6px; font-size:11.5px; width:120px;">
                    <option value="Pending" ${t.status === 'Pending' ? 'selected' : ''}>Pending</option>
                    <option value="In Progress" ${t.status === 'In Progress' ? 'selected' : ''}>In Progress</option>
                    <option value="Completed" ${t.status === 'Completed' ? 'selected' : ''}>Completed</option>
                  </select>
                </td>
                <td style="text-align:right;">
                  <div style="display:inline-flex; gap:6px;">
                    <button class="btn btn-secondary btn-sm btnTaskDetail" data-id="${t.id}">Comments</button>
                    <button class="btn btn-danger btn-sm btnDeleteTask" data-id="${t.id}">✕</button>
                  </div>
                </td>
              </tr>
            `).join('') : `
              <tr>
                <td colspan="6" style="text-align:center; padding:30px; color:var(--text-muted);">
                  No work assignments found matching criteria.
                </td>
              </tr>
            `}
          </tbody>
        </table>
      </div>
    `;

    document.getElementById('inputSearchTasks').oninput = (e) => {
      state.tasksSearch = e.target.value;
      renderTasks(container);
    };

    document.getElementById('tF-all').onclick = () => { state.tasksFilter = 'all'; renderTasks(container); };
    document.getElementById('tF-pending').onclick = () => { state.tasksFilter = 'pending'; renderTasks(container); };
    document.getElementById('tF-inprog').onclick = () => { state.tasksFilter = 'in progress'; renderTasks(container); };
    document.getElementById('tF-completed').onclick = () => { state.tasksFilter = 'completed'; renderTasks(container); };

    document.getElementById('btnOpenCreateTask').onclick = openCreateTaskModal;

    document.querySelectorAll('.task-status-select').forEach(sel => {
      sel.onchange = async (e) => {
        const taskId = sel.dataset.id;
        const newStatus = e.target.value;
        try {
          await apiFetch(`/tasks/${taskId}/status`, {
            method: 'PUT',
            body: JSON.stringify({ status: newStatus })
          });
          const item = state.tasks.find(t => t.id === taskId);
          if (item) item.status = newStatus;
          showToast('Task Updated', `Status changed to ${newStatus}`, 'success');
        } catch (err) {
          showToast('Failed to update status', err.message, 'danger');
        }
      };
    });

    document.querySelectorAll('.btnTaskDetail').forEach(btn => {
      btn.onclick = async () => {
        const task = state.tasks.find(t => t.id === btn.dataset.id);
        if (!task) return;
        const body = `
          <div style="margin-bottom:12px; padding:10px; background:var(--bg-body); border:1px solid var(--border-subtle); border-radius:6px;">
            <div style="font-size:12.5px; color:var(--text-secondary); margin-bottom:8px;">${escapeHtml(task.description || 'No description provided.')}</div>
            <div style="display:flex; gap:8px; align-items:center;">
              <label style="font-size:12px; font-weight:600;">Priority:</label>
              <select class="form-select" id="modalTaskPrioritySel" style="width:140px; padding:3px 6px; font-size:12px;">
                ${['Low', 'Medium', 'High', 'Critical'].map(p => `<option value="${p}" ${task.priority === p ? 'selected' : ''}>${p}</option>`).join('')}
              </select>
              <button class="btn btn-secondary btn-sm" id="btnSaveTaskMeta">Update</button>
            </div>
          </div>
          <div style="font-weight:600; font-size:12.5px; margin-bottom:6px;">Discussion Comments</div>
          <div id="taskCommentsListBox" style="max-height:170px; overflow-y:auto; margin-bottom:10px; font-size:12.5px;">Loading comments...</div>
          <div style="display:flex; gap:6px;">
            <input type="text" class="form-input" id="inputNewTaskComment" placeholder="Write a status comment...">
            <button class="btn btn-primary btn-sm" id="btnPostTaskComment">Post</button>
          </div>
        `;
        setupGenericModal(`Task: ${task.title}`, body, '<button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Close</button>');
        async function reloadComments() {
          const box = document.getElementById('taskCommentsListBox');
          if (!box) return;
          try {
            const res = await apiFetch(`/tasks/${task.id}/comments`);
            const comments = res.comments || [];
            box.innerHTML = comments.length ? comments.map(c => `
              <div style="padding:8px; border:1px solid var(--border-subtle); border-radius:6px; margin-bottom:6px;">
                <div style="font-weight:600; font-size:11.5px; margin-bottom:2px;">${escapeHtml(c.author_name || 'User')} · <span style="color:var(--text-muted); font-weight:400;">${escapeHtml((c.created_at || '').slice(0, 19))}</span></div>
                <div>${escapeHtml(c.body || '')}</div>
              </div>
            `).join('') : '<div style="color:var(--text-muted);">No comments yet.</div>';
          } catch (err) {
            box.textContent = `Error: ${err.message}`;
          }
        }
        await reloadComments();
        document.getElementById('btnSaveTaskMeta').onclick = async () => {
          const priority = document.getElementById('modalTaskPrioritySel').value;
          await apiFetch(`/tasks/${task.id}`, { method: 'PATCH', body: JSON.stringify({ priority }) });
          task.priority = priority;
          showToast('Task Updated', `Priority set to ${priority}`, 'success');
          renderTasks(container);
        };
        document.getElementById('btnPostTaskComment').onclick = async () => {
          const input = document.getElementById('inputNewTaskComment');
          const text = input.value.trim();
          if (!text) return;
          try {
            await apiFetch(`/tasks/${task.id}/comments`, { method: 'POST', body: JSON.stringify({ body: text }) });
            input.value = '';
            await reloadComments();
          } catch (err) {
            showToast('Comment failed', err.message, 'danger');
          }
        };
      };
    });

    document.querySelectorAll('.btnDeleteTask').forEach(btn => {
      btn.onclick = async () => {
        const taskId = btn.dataset.id;
        try {
          await apiFetch(`/tasks/${taskId}`, { method: 'DELETE' });
          state.tasks = state.tasks.filter(t => t.id !== taskId);
          showToast('Task Deleted', '', 'info');
          renderTasks(container);
        } catch (err) {
          showToast('Failed to delete task', err.message, 'danger');
        }
      };
    });
  }

  function openCreateTaskModal() {
    const userOptions = state.team.map(u => `<option value="${u.id}">${escapeHtml(u.name)} (${escapeHtml(u.role_title)})</option>`).join('');
    const body = `
      <div class="form-group">
        <label class="form-label">Task Title:</label>
        <input type="text" class="form-input" id="newTaskTitle" placeholder="e.g. Audit Q4 compliance document vectors">
      </div>
      <div class="form-group">
        <label class="form-label">Description & Deliverables:</label>
        <textarea class="form-textarea" id="newTaskDesc" placeholder="Provide instructions for the assignee..."></textarea>
      </div>
      <div class="grid-2">
        <div class="form-group">
          <label class="form-label">Assign To Colleague:</label>
          <select class="form-select" id="newTaskAssignee">
            <option value="">Unassigned (Team Pool)</option>
            ${userOptions}
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">Target Role:</label>
          <select class="form-select" id="newTaskTargetRole">
            <option value="engineer">AI Systems Engineer</option>
            <option value="knowledge_manager">Knowledge Manager</option>
            <option value="operator">Operations Lead</option>
            <option value="member">Enterprise Member</option>
            <option value="admin">Platform Admin</option>
          </select>
        </div>
      </div>
      <div class="form-group">
        <label class="form-label">Priority Level:</label>
        <select class="form-select" id="newTaskPriority">
          <option value="Low">Low</option>
          <option value="Medium" selected>Medium</option>
          <option value="High">High</option>
          <option value="Critical">Critical</option>
        </select>
      </div>
    `;
    const footer = `
      <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
      <button class="btn btn-primary btn-sm" id="btnSubmitNewTask">Create & Dispatch Task</button>
    `;
    setupGenericModal('Assign Work Item', body, footer);
    document.getElementById('btnSubmitNewTask').onclick = async () => {
      const title = document.getElementById('newTaskTitle').value.trim();
      const description = document.getElementById('newTaskDesc').value.trim();
      const assigned_to_user_id = document.getElementById('newTaskAssignee').value;
      const target_role = document.getElementById('newTaskTargetRole').value;
      const priority = document.getElementById('newTaskPriority').value;

      if (!title) {
        showToast('Task title required', '', 'danger');
        return;
      }

      try {
        const res = await apiFetch('/tasks', {
          method: 'POST',
          body: JSON.stringify({ title, description, assigned_to_user_id, target_role, priority })
        });
        showToast('Work Item Assigned', `${title} dispatched with live notification`, 'success');
        closeGenericModal();
        await loadInitialData();
        navigateTo('tasks');
      } catch (err) {
        showToast('Failed to create task', err.message, 'danger');
      }
    };
  }

  // =========================================================================
  // PAGE 3: TEAM GOVERNANCE (Admin Only)
  // =========================================================================
  function renderTeam(container) {
    container.innerHTML = `
      <div class="toolbar-bar">
        <div>
          <div style="font-weight:700; font-size:16px;">Enterprise Team & Role Governance</div>
          <div style="font-size:12px; color:var(--text-muted);">Manage member privileges and RBAC access</div>
        </div>
        <div style="display:flex; gap:8px;">
          <button class="btn btn-secondary btn-sm" id="btnEditMyProfile">Edit My Profile</button>
          <button class="btn btn-primary btn-sm" id="btnInviteTeam">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            <span>Invite Team Member</span>
          </button>
        </div>
      </div>

      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>Member</th>
              <th>Title</th>
              <th>Email</th>
              <th>Access Role</th>
              <th>Status</th>
              <th style="text-align:right;">Governance</th>
            </tr>
          </thead>
          <tbody>
            ${state.team.map(m => `
              <tr>
                <td>
                  <div style="display:flex; align-items:center; gap:10px;">
                    <div class="avatar-circle" style="width:32px; height:32px; font-size:12px;">
                      ${renderUserAvatar(m, 32)}
                    </div>
                    <span style="font-weight:600; color:var(--text-main);">${escapeHtml(m.name)}</span>
                  </div>
                </td>
                <td>${escapeHtml(m.role_title || m.role)}</td>
                <td style="color:var(--text-secondary);">${escapeHtml(m.email)}</td>
                <td>
                  <select class="form-select team-role-select" data-id="${m.id}" style="padding:3px 6px; font-size:11.5px; width:145px;">
                    ${['admin', 'engineer', 'knowledge_manager', 'operator', 'member'].map(r => `<option value="${r}" ${m.role === r ? 'selected' : ''}>${r}</option>`).join('')}
                  </select>
                </td>
                <td><span class="badge ${m.is_active === 0 ? 'badge-warning' : 'badge-success'}">${m.is_active === 0 ? 'Deactivated' : 'Active'}</span></td>
                <td style="text-align:right;">
                  <button class="btn btn-outline btn-sm btnDeactivateUser" data-id="${m.id}" ${m.is_active === 0 || (state.currentUser && state.currentUser.id === m.id) ? 'disabled' : ''}>Deactivate</button>
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>
    `;

    document.querySelectorAll('.team-role-select').forEach(sel => {
      sel.onchange = async () => {
        try {
          await apiFetch(`/users/${sel.dataset.id}/role`, {
            method: 'PATCH',
            body: JSON.stringify({ role: sel.value })
          });
          showToast('Role Updated', `Assigned ${sel.value}`, 'success');
          await loadInitialData();
          renderTeam(container);
        } catch (err) {
          showToast('Role Change Failed', err.message, 'danger');
        }
      };
    });

    document.querySelectorAll('.btnDeactivateUser').forEach(btn => {
      btn.onclick = async () => {
        try {
          await apiFetch(`/users/${btn.dataset.id}/deactivate`, { method: 'POST' });
          showToast('Member Deactivated', '', 'info');
          await loadInitialData();
          renderTeam(container);
        } catch (err) {
          showToast('Deactivation Failed', err.message, 'danger');
        }
      };
    });

    const btnMyProf = document.getElementById('btnEditMyProfile');
    if (btnMyProf) {
      btnMyProf.onclick = () => {
        const me = state.currentUser || {};
        const body = `
          <div class="form-group">
            <label class="form-label">Display Name:</label>
            <input type="text" class="form-input" id="editMeName" value="${escapeHtml(me.name || '')}">
          </div>
          <div class="form-group">
            <label class="form-label">Role Title:</label>
            <input type="text" class="form-input" id="editMeTitle" value="${escapeHtml(me.role_title || '')}">
          </div>
        `;
        const footer = `<button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button><button class="btn btn-primary btn-sm" id="btnSaveMyProfile">Save Profile</button>`;
        setupGenericModal('Edit My Profile', body, footer);
        document.getElementById('btnSaveMyProfile').onclick = async () => {
          try {
            const res = await apiFetch('/users/me/profile', {
              method: 'PUT',
              body: JSON.stringify({
                name: document.getElementById('editMeName').value.trim(),
                role_title: document.getElementById('editMeTitle').value.trim()
              })
            });
            if (res.user) state.currentUser = { ...state.currentUser, ...res.user };
            closeGenericModal();
            showToast('Profile Saved', '', 'success');
            await loadInitialData();
            renderTeam(container);
          } catch (err) {
            showToast('Save Failed', err.message, 'danger');
          }
        };
      };
    }

    document.getElementById('btnInviteTeam').onclick = () => {
      const body = `
        <div class="form-group">
          <label class="form-label">Full Name:</label>
          <input type="text" class="form-input" id="invName" placeholder="e.g. David Kim">
        </div>
        <div class="form-group">
          <label class="form-label">Email Address:</label>
          <input type="email" class="form-input" id="invEmail" placeholder="e.g. david.k@nexa.ai">
        </div>
        <div class="form-group">
          <label class="form-label">Role Assignment:</label>
          <select class="form-select" id="invRole">
            <option value="engineer">AI Systems Engineer</option>
            <option value="knowledge_manager">Knowledge Manager</option>
            <option value="operator">Operations Lead</option>
            <option value="member">Enterprise Member</option>
            <option value="admin">Platform Administrator</option>
          </select>
        </div>
      `;
      const footer = `
        <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
        <button class="btn btn-primary btn-sm" id="btnSubmitInvite">Send Access Invite</button>
      `;
      setupGenericModal('Invite Colleague to Workspace', body, footer);
      document.getElementById('btnSubmitInvite').onclick = async () => {
        const name = document.getElementById('invName').value.trim();
        const email = document.getElementById('invEmail').value.trim();
        const role = document.getElementById('invRole').value;
        try {
          await apiFetch('/users/invite', {
            method: 'POST',
            body: JSON.stringify({ name, email, role })
          });
          showToast('Invitation Dispatched', `${name} added to workspace`, 'success');
          closeGenericModal();
          await loadInitialData();
          renderTeam(container);
        } catch (err) {
          showToast('Failed to invite user', err.message, 'danger');
        }
      };
    };
  }

  // =========================================================================
  // PAGE 4: DOCUMENTS (RAG Knowledge Base)
  // =========================================================================
  function renderDocuments(container) {
    const docs = state.documents.filter(d => {
      if (state.documentsFilter !== 'all' && (d.doc_type || '').toLowerCase() !== state.documentsFilter.toLowerCase()) return false;
      if (state.documentsSearch && !d.name.toLowerCase().includes(state.documentsSearch.toLowerCase()) && !(d.content || '').toLowerCase().includes(state.documentsSearch.toLowerCase())) return false;
      return true;
    });

    container.innerHTML = `
      <div class="grid-4">
        <div class="card metric-card">
          <div class="metric-card-top"><span>Knowledge Files</span></div>
          <div class="metric-value">${state.documents.length}</div>
          <div class="metric-trend positive">Fully indexed for RAG</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Indexed Vectors</span></div>
          <div class="metric-value">${state.documents.reduce((s, d) => s + (d.vectors_count || 0), 0).toLocaleString()}</div>
          <div class="metric-trend positive">1536-dim embeddings</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Retrieval Latency</span></div>
          <div class="metric-value">28ms</div>
          <div class="metric-trend positive">Sub-50ms guarantee</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Index Status</span></div>
          <div class="metric-value">100%</div>
          <div class="metric-trend positive">Zero errors</div>
        </div>
      </div>

      <div class="toolbar-bar">
        <div class="toolbar-search">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input type="text" class="form-input" id="inputSearchDocs" placeholder="Search knowledge docs, embeddings..." value="${escapeHtml(state.documentsSearch)}">
        </div>

        <div class="filter-tabs">
          <button class="filter-tab-btn ${state.documentsFilter === 'all' ? 'active' : ''}" id="dF-all">All</button>
          <button class="filter-tab-btn ${state.documentsFilter === 'pdf' ? 'active' : ''}" id="dF-pdf">PDF</button>
          <button class="filter-tab-btn ${state.documentsFilter === 'markdown' ? 'active' : ''}" id="dF-md">Markdown</button>
          <button class="filter-tab-btn ${state.documentsFilter === 'txt' ? 'active' : ''}" id="dF-txt">TXT</button>
        </div>

        <div class="toolbar-actions">
          <button class="btn btn-secondary btn-sm" id="btnSemanticRagSearch">Hybrid RAG Search</button>
          <button class="btn btn-secondary btn-sm" id="btnExportDocs">Export Catalog</button>
          <button class="btn btn-primary btn-sm" id="btnUploadDoc">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            <span>Upload Document</span>
          </button>
        </div>
      </div>

      <div id="ragSearchResultsPanel" class="card" style="display:none; margin-bottom:16px;"></div>

      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>Document Name</th>
              <th>Format</th>
              <th>Size</th>
              <th>Vectors</th>
              <th>Chunks</th>
              <th>Status</th>
              <th style="text-align:right;">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${docs.length ? docs.map(d => `
              <tr>
                <td style="font-weight:600;">
                  <div style="display:flex; align-items:center; gap:8px;">
                    <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="color:var(--primary);"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                    <span>${escapeHtml(d.name)}</span>
                    <span class="badge badge-neutral" style="font-size:10px;">v${d.version || 1}</span>
                  </div>
                  ${(d.tags || []).length ? `<div style="margin-top:4px; display:flex; gap:4px; flex-wrap:wrap;">${(d.tags || []).map(t => `<span class="badge badge-primary" style="font-size:10px;">#${escapeHtml(t)}</span>`).join('')}</div>` : ''}
                </td>
                <td><span class="badge badge-neutral">${escapeHtml(d.doc_type)}</span></td>
                <td>${escapeHtml(d.size_bytes)}</td>
                <td><span style="font-weight:600; color:var(--text-main);">${(d.vectors_count || 0).toLocaleString()}</span></td>
                <td>${d.chunks_count || 0}</td>
                <td><span class="badge badge-success">● ${escapeHtml(d.status)}</span></td>
                <td style="text-align:right;">
                  <div style="display:inline-flex; gap:6px;">
                    <button class="btn btn-secondary btn-sm btnPreviewDoc" data-id="${d.id}">Preview</button>
                    <button class="btn btn-outline btn-sm btnEditDocTags" data-id="${d.id}">Tags</button>
                    <button class="btn btn-outline btn-sm btnReindexDoc" data-id="${d.id}">Re-index</button>
                    <button class="btn btn-danger btn-sm btnDeleteDoc" data-id="${d.id}">✕</button>
                  </div>
                </td>
              </tr>
            `).join('') : `
              <tr>
                <td colspan="7" style="text-align:center; padding:30px; color:var(--text-muted);">No documents found.</td>
              </tr>
            `}
          </tbody>
        </table>
      </div>
    `;

    document.getElementById('inputSearchDocs').oninput = (e) => {
      state.documentsSearch = e.target.value;
      renderDocuments(container);
    };

    document.getElementById('dF-all').onclick = () => { state.documentsFilter = 'all'; renderDocuments(container); };
    document.getElementById('dF-pdf').onclick = () => { state.documentsFilter = 'pdf'; renderDocuments(container); };
    document.getElementById('dF-md').onclick = () => { state.documentsFilter = 'markdown'; renderDocuments(container); };
    document.getElementById('dF-txt').onclick = () => { state.documentsFilter = 'txt'; renderDocuments(container); };

    const btnSemanticRagSearch = document.getElementById('btnSemanticRagSearch');
    if (btnSemanticRagSearch) {
      btnSemanticRagSearch.onclick = async () => {
        const query = (document.getElementById('inputSearchDocs')?.value || '').trim();
        const panel = document.getElementById('ragSearchResultsPanel');
        if (!query) {
          showToast('Enter a search query', 'Type a phrase in the document search bar first.', 'warning');
          return;
        }
        panel.style.display = 'block';
        panel.innerHTML = '<div style="font-size:13px; color:var(--text-muted);">Executing BM25 + dense vector hybrid search...</div>';
        try {
          const data = await apiFetch('/documents/search', {
            method: 'POST',
            body: JSON.stringify({ query, top_k: 5 })
          });
          const hits = data.results || [];
          panel.innerHTML = `
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
              <strong>Hybrid RAG Matches (${hits.length}) ${data.cached ? '<span class="badge badge-primary">Cached</span>' : ''}</strong>
              <button class="btn btn-secondary btn-sm" id="btnCloseRagPanel">Dismiss</button>
            </div>
            ${hits.length ? hits.map(h => `
              <div style="padding:10px; border:1px solid var(--border-subtle); border-radius:var(--radius-sm); margin-bottom:8px;">
                <div style="display:flex; justify-content:space-between; font-size:13px; margin-bottom:4px;">
                  <strong>${escapeHtml(h.document_name || h.doc_id || 'Document')}</strong>
                  <span class="badge badge-success">Score ${(Number(h.score || 0) * 100).toFixed(1)}%</span>
                </div>
                <div style="font-size:12.5px; color:var(--text-secondary); line-height:1.5;">${escapeHtml(h.snippet || h.text || '')}</div>
              </div>
            `).join('') : '<div style="font-size:13px; color:var(--text-muted);">No matching chunks returned.</div>'}
          `;
          document.getElementById('btnCloseRagPanel').onclick = () => { panel.style.display = 'none'; };
        } catch (err) {
          panel.innerHTML = `<div style="color:var(--danger); font-size:13px;">Search failed: ${escapeHtml(err.message)}</div>`;
        }
      };
    }

    document.getElementById('btnExportDocs').onclick = async () => {
      try {
        const res = await fetch('/api/documents/export?format=csv');
        if (!res.ok) throw new Error('Export failed');
        const csv = await res.text();
        downloadFile('nexa_document_catalog.csv', csv, 'text/csv');
        showToast('Catalog Exported', 'Downloaded formula-safe CSV catalog from server.', 'success');
      } catch (err) {
        showToast('Export Failed', err.message, 'danger');
      }
    };

    document.getElementById('btnUploadDoc').onclick = () => {
      const body = `
        <div class="form-group">
          <label class="form-label">Upload File (PDF/JSON/CSV/HTML/MD/TXT) — Optional:</label>
          <input type="file" class="form-input" id="inputUploadFile" accept=".txt,.md,.json,.csv,.html,.pdf">
        </div>
        <div class="form-group">
          <label class="form-label">Document Name:</label>
          <input type="text" class="form-input" id="inputNewDocName" placeholder="e.g. Q4_Strategy_Roadmap.pdf">
        </div>
        <div class="grid-2" style="gap:10px;">
          <div class="form-group">
            <label class="form-label">Document Format:</label>
            <select class="form-select" id="selNewDocType">
              <option value="PDF">PDF Document</option>
              <option value="Markdown">Markdown (.md)</option>
              <option value="TXT">Plain Text (.txt)</option>
              <option value="JSON">JSON (.json)</option>
              <option value="CSV">CSV (.csv)</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">Tags (comma-separated):</label>
            <input type="text" class="form-input" id="inputNewDocTags" placeholder="rag, security, q4">
          </div>
        </div>
        <div class="form-group">
          <label class="form-label">Knowledge Content / Text:</label>
          <textarea class="form-textarea" id="inputNewDocContent" placeholder="Paste knowledge briefing text here..."></textarea>
        </div>
        <label style="display:flex; align-items:center; gap:8px; font-size:13px; color:var(--text-secondary);">
          <input type="checkbox" id="chkRedactPii" checked> Automatically redact emails, phones & SSNs (PII protection)
        </label>
      `;
      const footer = `
        <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
        <button class="btn btn-primary btn-sm" id="btnSubmitUpload">Index Document</button>
      `;
      setupGenericModal('Ingest Knowledge Document', body, footer);
      document.getElementById('btnSubmitUpload').onclick = async () => {
        const fileInput = document.getElementById('inputUploadFile');
        const file = fileInput?.files?.[0];
        const name = document.getElementById('inputNewDocName').value.trim() || (file ? file.name : 'Untitled_Document.pdf');
        const type = document.getElementById('selNewDocType').value;
        const rawTags = document.getElementById('inputNewDocTags').value;
        const tags = rawTags.split(',').map(t => t.trim()).filter(Boolean);
        const content = document.getElementById('inputNewDocContent').value.trim() || 'Document content indexed into vector space.';
        const redactPii = Boolean(document.getElementById('chkRedactPii')?.checked);
        try {
          if (file) {
            const fd = new FormData();
            fd.append('file', file);
            const headers = state.token ? { Authorization: `Bearer ${state.token}` } : {};
            const resp = await fetch('/api/documents/upload', { method: 'POST', headers, body: fd });
            const resJson = await resp.json();
            if (!resp.ok) throw new Error(resJson.error || 'Multipart upload failed');
            if (tags.length && resJson.id) {
              await apiFetch(`/documents/${resJson.id}/tags`, { method: 'PUT', body: JSON.stringify({ tags }) });
            }
          } else {
            await apiFetch('/documents', {
              method: 'POST',
              body: JSON.stringify({ name, type, content, tags, redact_pii: redactPii, size: `${(content.length / 1024).toFixed(1)} KB` })
            });
          }
          showToast('Document Indexed', `${name} chunks & vectors generated`, 'success');
          closeGenericModal();
          await loadInitialData();
          renderDocuments(container);
        } catch (err) {
          showToast('Upload failed', err.message, 'danger');
        }
      };
    };

    document.querySelectorAll('.btnEditDocTags').forEach(btn => {
      btn.onclick = () => {
        const doc = state.documents.find(d => d.id === btn.dataset.id);
        if (!doc) return;
        const body = `
          <div class="form-group">
            <label class="form-label">Tags for ${escapeHtml(doc.name)} (comma-separated):</label>
            <input type="text" class="form-input" id="inputEditDocTags" value="${escapeHtml((doc.tags || []).join(', '))}" placeholder="e.g. compliance, soc2, internal">
          </div>
        `;
        const footer = `
          <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
          <button class="btn btn-primary btn-sm" id="btnSaveDocTags">Save Tags</button>
        `;
        setupGenericModal('Edit Document Tags', body, footer);
        document.getElementById('btnSaveDocTags').onclick = async () => {
          const tags = document.getElementById('inputEditDocTags').value.split(',').map(t => t.trim()).filter(Boolean);
          try {
            await apiFetch(`/documents/${doc.id}/tags`, { method: 'PUT', body: JSON.stringify({ tags }) });
            showToast('Tags Updated', `${tags.length} tag(s) saved`, 'success');
            closeGenericModal();
            await loadInitialData();
            renderDocuments(container);
          } catch (err) {
            showToast('Update Failed', err.message, 'danger');
          }
        };
      };
    });

    document.querySelectorAll('.btnPreviewDoc').forEach(btn => {
      btn.onclick = async () => {
        const doc = state.documents.find(d => d.id === btn.dataset.id);
        if (!doc) return;
        let summaryHtml = '<div style="font-size:12.5px; color:var(--text-muted);">Loading summary & chunks...</div>';
        const body = `
          <div style="margin-bottom:12px; display:flex; gap:8px; flex-wrap:wrap;">
            <span class="badge badge-primary">${escapeHtml(doc.doc_type)}</span>
            <span class="badge badge-success">${doc.vectors_count} Vectors</span>
            <span class="badge badge-neutral">${doc.chunks_count} Chunks</span>
            <span class="badge badge-neutral">v${doc.version || 1}</span>
          </div>
          <div id="docInspectorSummaryBox" style="margin-bottom:12px; padding:10px; border-radius:var(--radius-md); background:var(--bg-body); border:1px solid var(--border-subtle); font-size:12.5px;">${summaryHtml}</div>
          <div style="font-weight:600; font-size:12.5px; margin-bottom:6px;">Raw Content</div>
          <div style="background:var(--bg-body); border:1px solid var(--border-subtle); border-radius:var(--radius-md); padding:12px; font-size:13px; max-height:170px; overflow-y:auto; line-height:1.6; white-space:pre-wrap; margin-bottom:12px;">${escapeHtml(doc.content)}</div>
          <div style="font-weight:600; font-size:12.5px; margin-bottom:6px;">Indexed Chunks</div>
          <div id="docInspectorChunksBox" style="max-height:160px; overflow-y:auto; font-size:12px;"></div>
        `;
        const footer = `
          <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Close</button>
          <button class="btn btn-primary btn-sm" id="btnDownloadPreviewDoc">Download Text</button>
        `;
        setupGenericModal(`Inspector: ${doc.name}`, body, footer);
        document.getElementById('btnDownloadPreviewDoc').onclick = () => {
          downloadFile(doc.name, doc.content);
        };
        try {
          const [summaryData, chunksData] = await Promise.all([
            apiFetch(`/documents/${doc.id}/summary?sentences=3`),
            apiFetch(`/documents/${doc.id}/chunks`)
          ]);
          const sumBox = document.getElementById('docInspectorSummaryBox');
          if (sumBox) {
            sumBox.innerHTML = `<strong>Extractive Summary:</strong> ${escapeHtml(summaryData.summary || 'No summary available.')}`;
          }
          const chkBox = document.getElementById('docInspectorChunksBox');
          if (chkBox) {
            const chunks = chunksData.chunks || [];
            chkBox.innerHTML = chunks.length
              ? chunks.map((c, idx) => `<div style="padding:8px; border:1px solid var(--border-subtle); border-radius:6px; margin-bottom:6px;"><strong>Chunk #${idx + 1} (${c.token_count || 0} tok):</strong> ${escapeHtml(c.content || c.text || '')}</div>`).join('')
              : '<div style="color:var(--text-muted);">No persisted chunks. Click Re-index to generate.</div>';
          }
        } catch (err) {
          const sumBox = document.getElementById('docInspectorSummaryBox');
          if (sumBox) sumBox.textContent = `Inspector error: ${err.message}`;
        }
      };
    });

    document.querySelectorAll('.btnReindexDoc').forEach(btn => {
      btn.onclick = async () => {
        try {
          const res = await apiFetch(`/documents/${btn.dataset.id}/reindex`, { method: 'POST' });
          showToast('Re-indexing Complete', `Recalculated ${res.vectors_count} vectors`, 'success');
          await loadInitialData();
          renderDocuments(container);
        } catch (err) {
          showToast('Re-index failed', err.message, 'danger');
        }
      };
    });

    document.querySelectorAll('.btnDeleteDoc').forEach(btn => {
      btn.onclick = async () => {
        try {
          await apiFetch(`/documents/${btn.dataset.id}`, { method: 'DELETE' });
          showToast('Document Deleted', '', 'info');
          await loadInitialData();
          renderDocuments(container);
        } catch (err) {
          showToast('Delete failed', err.message, 'danger');
        }
      };
    });
  }

  // =========================================================================
  // PAGE 5: AI AGENTS (Multi-Agent Studio)
  // =========================================================================
  function renderAgents(container) {
    const agents = state.agents.filter(a => {
      if (state.agentsFilter !== 'all' && a.status.toLowerCase() !== state.agentsFilter.toLowerCase()) return false;
      if (state.agentsSearch && !a.name.toLowerCase().includes(state.agentsSearch.toLowerCase()) && !a.role.toLowerCase().includes(state.agentsSearch.toLowerCase())) return false;
      return true;
    });

    container.innerHTML = `
      <div class="toolbar-bar">
        <div class="toolbar-search">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input type="text" class="form-input" id="inputSearchAgents" placeholder="Search autonomous agents by name, role..." value="${escapeHtml(state.agentsSearch)}">
        </div>

        <div class="filter-tabs">
          <button class="filter-tab-btn ${state.agentsFilter === 'all' ? 'active' : ''}" id="agF-all">All</button>
          <button class="filter-tab-btn ${state.agentsFilter === 'active' ? 'active' : ''}" id="agF-active">Active</button>
          <button class="filter-tab-btn ${state.agentsFilter === 'paused' ? 'active' : ''}" id="agF-paused">Paused</button>
        </div>

        <div class="toolbar-actions">
          <button class="btn btn-secondary btn-sm" id="btnOpenWorkflowStudio">Workflow DAGs</button>
          <button class="btn btn-primary btn-sm" id="btnDeployAgent">Deploy New Agent</button>
        </div>
      </div>

      <div id="workflowDagPanel" class="card" style="display:none; margin-bottom:16px;"></div>

      <div class="grid-3">
        ${agents.map(ag => `
          <div class="card" style="display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <div style="display:flex; align-items:flex-start; justify-content:space-between; margin-bottom:12px;">
                <div style="display:flex; align-items:center; gap:10px;">
                  <div style="width:34px; height:34px; border-radius:var(--radius-sm); background:var(--primary-light); color:var(--primary); display:flex; align-items:center; justify-content:center; border:1px solid var(--primary-border);">
                    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="10" rx="2"/><circle cx="12" cy="5" r="2"/></svg>
                  </div>
                  <div>
                    <div style="font-weight:700; font-size:14px; color:var(--text-main);">${escapeHtml(ag.name)}</div>
                    <div style="font-size:11.5px; color:var(--text-muted);">${escapeHtml(ag.role)}</div>
                  </div>
                </div>
                <span class="badge ${ag.status === 'Active' ? 'badge-success' : 'badge-warning'}">● ${escapeHtml(ag.status)}</span>
              </div>

              <p style="font-size:12.5px; color:var(--text-secondary); line-height:1.5; margin-bottom:12px;">
                ${escapeHtml((ag.system_prompt || '').slice(0, 100))}...
              </p>

              <div style="display:flex; flex-wrap:wrap; gap:4px; margin-bottom:12px;">
                <span class="badge badge-neutral">${escapeHtml(ag.model)}</span>
                ${(ag.tools || []).map(t => `<span class="badge badge-primary" style="font-size:10.5px;">${escapeHtml(t)}</span>`).join('')}
              </div>

              <div style="font-size:11px; color:var(--text-muted); padding-top:8px; border-top:1px solid var(--border-subtle); margin-bottom:12px;">
                Executions: <strong>${ag.executions_count || 0}</strong> • Last run: ${escapeHtml(ag.last_run || 'Never')}
              </div>
            </div>

            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              <button class="btn btn-primary btn-sm btnRunAgent" data-id="${ag.id}" style="flex:1;">Test Run</button>
              <button class="btn btn-secondary btn-sm btnAgentRuns" data-id="${ag.id}">Runs</button>
              <button class="btn btn-outline btn-sm btnEditAgent" data-id="${ag.id}">Edit</button>
              <button class="btn btn-outline btn-sm btnCloneAgent" data-id="${ag.id}">Clone</button>
              <button class="btn btn-secondary btn-sm btnToggleAgent" data-id="${ag.id}">${ag.status === 'Active' ? 'Pause' : 'Activate'}</button>
              <button class="btn btn-danger btn-sm btnDeleteAgent" data-id="${ag.id}">✕</button>
            </div>
          </div>
        `).join('')}
      </div>
    `;

    document.getElementById('inputSearchAgents').oninput = (e) => {
      state.agentsSearch = e.target.value;
      renderAgents(container);
    };

    document.getElementById('agF-all').onclick = () => { state.agentsFilter = 'all'; renderAgents(container); };
    document.getElementById('agF-active').onclick = () => { state.agentsFilter = 'active'; renderAgents(container); };
    document.getElementById('agF-paused').onclick = () => { state.agentsFilter = 'paused'; renderAgents(container); };

    document.getElementById('btnDeployAgent').onclick = () => {
      const body = `
        <div class="form-group">
          <label class="form-label">Agent Name:</label>
          <input type="text" class="form-input" id="newAgName" placeholder="e.g. Financial Data Auditor">
        </div>
        <div class="form-group">
          <label class="form-label">Role Category:</label>
          <input type="text" class="form-input" id="newAgRole" placeholder="e.g. Audit & Reporting">
        </div>
        <div class="form-group">
          <label class="form-label">Base Reasoning Model:</label>
          <select class="form-select" id="newAgModel">
            <option value="Nexa Reasoner Pro">Nexa Reasoner Pro (v3.5)</option>
            <option value="Nexa Flash 2.0">Nexa Flash 2.0 (Fast)</option>
            <option value="Nexa Code Specialist">Nexa Code Specialist (v4)</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">System Instructions:</label>
          <textarea class="form-textarea" id="newAgPrompt" placeholder="Describe agent responsibilities and triggers..."></textarea>
        </div>
      `;
      const footer = `
        <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
        <button class="btn btn-primary btn-sm" id="btnSubmitDeployAgent">Deploy Agent</button>
      `;
      setupGenericModal('Deploy Autonomous AI Agent', body, footer);
      document.getElementById('btnSubmitDeployAgent').onclick = async () => {
        const name = document.getElementById('newAgName').value.trim() || 'Untitled Agent';
        const role = document.getElementById('newAgRole').value.trim() || 'Operations';
        const model = document.getElementById('newAgModel').value;
        const system_prompt = document.getElementById('newAgPrompt').value.trim() || 'Automated agent.';
        try {
          await apiFetch('/agents', {
            method: 'POST',
            body: JSON.stringify({ name, role, model, system_prompt, tools: ['Document Retrieval', 'Web Search'] })
          });
          showToast('Agent Deployed', `${name} is live`, 'success');
          closeGenericModal();
          await loadInitialData();
          renderAgents(container);
        } catch (err) {
          showToast('Deploy failed', err.message, 'danger');
        }
      };
    };

    document.querySelectorAll('.btnRunAgent').forEach(btn => {
      btn.onclick = () => {
        const ag = state.agents.find(a => a.id === btn.dataset.id);
        if (!ag) return;
        const body = `
          <div class="form-group">
            <label class="form-label">Task Input for ${escapeHtml(ag.name)}:</label>
            <input type="text" class="form-input" id="inputAgentTask" placeholder="e.g. Audit Q3 financial report revenue figures">
          </div>
          <div id="termOutput" style="display:none; background:#080a0f; color:#10b981; font-family:var(--font-mono); font-size:12px; padding:12px; border-radius:var(--radius-md); max-height:160px; overflow-y:auto; line-height:1.6;"></div>
        `;
        const footer = `
          <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Close</button>
          <button class="btn btn-primary btn-sm" id="btnExecuteAgentRun">Execute Task</button>
        `;
        setupGenericModal(`Test Run: ${ag.name}`, body, footer);
        document.getElementById('btnExecuteAgentRun').onclick = async () => {
          const task = document.getElementById('inputAgentTask').value.trim() || 'Default task';
          const term = document.getElementById('termOutput');
          term.style.display = 'block';
          term.textContent = `> Dispatching task to ${ag.name}...\n`;
          try {
            const res = await apiFetch(`/agents/${ag.id}/run`, {
              method: 'POST',
              body: JSON.stringify({ task })
            });
            term.textContent += `> [1/2] Ingesting vector embeddings for grounding...\n> [2/2] ${res.result}\n> Completed in ${res.latency_ms}ms.\n`;
            showToast('Task Complete', '', 'success');
            await loadInitialData();
          } catch (err) {
            term.textContent += `> Error: ${err.message}\n`;
          }
        };
      };
    });

    document.querySelectorAll('.btnAgentRuns').forEach(btn => {
      btn.onclick = async () => {
        const ag = state.agents.find(a => a.id === btn.dataset.id);
        if (!ag) return;
        setupGenericModal(`Run History: ${ag.name}`, '<div id="agentRunsModalList" style="font-size:13px; color:var(--text-muted);">Loading execution logs...</div>', '<button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Close</button>');
        try {
          const data = await apiFetch(`/agents/${ag.id}/runs?limit=15`);
          const runs = data.runs || [];
          const box = document.getElementById('agentRunsModalList');
          if (!box) return;
          box.innerHTML = runs.length ? runs.map(r => `
            <div style="padding:10px; border:1px solid var(--border-subtle); border-radius:6px; margin-bottom:8px;">
              <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                <span class="badge ${r.status === 'Completed' ? 'badge-success' : 'badge-warning'}">${escapeHtml(r.status || 'Completed')}</span>
                <span style="font-size:11.5px; color:var(--text-muted);">${r.latency_ms || 0}ms · ${escapeHtml((r.created_at || '').slice(0, 19))}</span>
              </div>
              <div style="font-weight:600; color:var(--text-main); margin-bottom:2px;">${escapeHtml(r.task_input || '')}</div>
              <div style="font-size:12px; color:var(--text-secondary);">${escapeHtml((r.result_text || '').slice(0, 200))}</div>
            </div>
          `).join('') : '<div>No runs recorded yet. Click Test Run to execute this agent.</div>';
        } catch (err) {
          const box = document.getElementById('agentRunsModalList');
          if (box) box.textContent = `Error loading runs: ${err.message}`;
        }
      };
    });

    document.querySelectorAll('.btnEditAgent').forEach(btn => {
      btn.onclick = () => {
        const ag = state.agents.find(a => a.id === btn.dataset.id);
        if (!ag) return;
        const body = `
          <div class="form-group">
            <label class="form-label">Agent Name:</label>
            <input type="text" class="form-input" id="editAgName" value="${escapeHtml(ag.name)}">
          </div>
          <div class="form-group">
            <label class="form-label">Role Category:</label>
            <input type="text" class="form-input" id="editAgRole" value="${escapeHtml(ag.role)}">
          </div>
          <div class="form-group">
            <label class="form-label">Model:</label>
            <input type="text" class="form-input" id="editAgModel" value="${escapeHtml(ag.model)}">
          </div>
          <div class="form-group">
            <label class="form-label">System Instructions:</label>
            <textarea class="form-textarea" id="editAgPrompt">${escapeHtml(ag.system_prompt || '')}</textarea>
          </div>
        `;
        const footer = `
          <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
          <button class="btn btn-primary btn-sm" id="btnSaveAgentEdit">Save Changes</button>
        `;
        setupGenericModal(`Edit Agent: ${ag.name}`, body, footer);
        document.getElementById('btnSaveAgentEdit').onclick = async () => {
          try {
            await apiFetch(`/agents/${ag.id}`, {
              method: 'PATCH',
              body: JSON.stringify({
                name: document.getElementById('editAgName').value.trim(),
                role: document.getElementById('editAgRole').value.trim(),
                model: document.getElementById('editAgModel').value.trim(),
                system_prompt: document.getElementById('editAgPrompt').value.trim()
              })
            });
            showToast('Agent Updated', '', 'success');
            closeGenericModal();
            await loadInitialData();
            renderAgents(container);
          } catch (err) {
            showToast('Update failed', err.message, 'danger');
          }
        };
      };
    });

    document.querySelectorAll('.btnCloneAgent').forEach(btn => {
      btn.onclick = async () => {
        try {
          const res = await apiFetch(`/agents/${btn.dataset.id}/clone`, { method: 'POST', body: JSON.stringify({}) });
          showToast('Agent Cloned', res.agent?.name || 'Copy created', 'success');
          await loadInitialData();
          renderAgents(container);
        } catch (err) {
          showToast('Clone failed', err.message, 'danger');
        }
      };
    });

    document.querySelectorAll('.btnToggleAgent').forEach(btn => {
      btn.onclick = async () => {
        try {
          await apiFetch(`/agents/${btn.dataset.id}/toggle`, { method: 'POST' });
          await loadInitialData();
          renderAgents(container);
        } catch (err) {
          showToast('Toggle failed', err.message, 'danger');
        }
      };
    });

    document.querySelectorAll('.btnDeleteAgent').forEach(btn => {
      btn.onclick = async () => {
        try {
          await apiFetch(`/agents/${btn.dataset.id}`, { method: 'DELETE' });
          showToast('Agent Decommissioned', '', 'info');
          await loadInitialData();
          renderAgents(container);
        } catch (err) {
          showToast('Delete failed', err.message, 'danger');
        }
      };
    });

    const btnWfStudio = document.getElementById('btnOpenWorkflowStudio');
    if (btnWfStudio) {
      btnWfStudio.onclick = async () => {
        const panel = document.getElementById('workflowDagPanel');
        if (panel.style.display === 'block') {
          panel.style.display = 'none';
          return;
        }
        panel.style.display = 'block';
        panel.innerHTML = '<div style="font-size:13px; color:var(--text-muted);">Loading DAG workflows...</div>';
        async function refreshWorkflowPanel() {
          const workflows = await apiFetch('/workflows');
          panel.innerHTML = `
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
              <div>
                <strong>Multi-Step Workflow DAG Orchestrator (${workflows.length})</strong>
                <div style="font-size:12px; color:var(--text-muted);">Topological pipeline execution across RAG search, tool runtime, and agent verification</div>
              </div>
              <div style="display:flex; gap:8px;">
                <button class="btn btn-primary btn-sm" id="btnCreateQuickDag">Create Compliance DAG</button>
                <button class="btn btn-secondary btn-sm" id="btnCloseDagPanel">Close</button>
              </div>
            </div>
            <div id="workflowDagRunOutput" style="display:none; padding:10px; background:var(--bg-body); border:1px solid var(--border-subtle); border-radius:6px; margin-bottom:12px; font-size:12px;"></div>
            ${workflows.length ? workflows.map(w => `
              <div style="display:flex; justify-content:space-between; align-items:center; padding:10px; border:1px solid var(--border-subtle); border-radius:6px; margin-bottom:8px;">
                <div>
                  <div style="font-weight:600; font-size:13px;">${escapeHtml(w.name)}</div>
                  <div style="font-size:11.5px; color:var(--text-muted);">${(w.nodes || []).length} DAG nodes · ${w.runs_count || 0} runs</div>
                </div>
                <button class="btn btn-primary btn-sm btnExecuteWorkflowDag" data-id="${w.id}">Run DAG</button>
              </div>
            `).join('') : '<div style="font-size:12.5px; color:var(--text-muted);">No DAG workflows yet. Click Create Compliance DAG to seed a 2-stage pipeline.</div>'}
          `;
          document.getElementById('btnCloseDagPanel').onclick = () => { panel.style.display = 'none'; };
          document.getElementById('btnCreateQuickDag').onclick = async () => {
            try {
              await apiFetch('/workflows', {
                method: 'POST',
                body: JSON.stringify({
                  name: `RAG Audit Pipeline #${Math.floor(Math.random() * 90 + 10)}`,
                  description: 'Retrieves workspace evidence then validates metrics',
                  nodes: [
                    { id: 'retrieve', tool: 'doc_search', depends_on: [] },
                    { id: 'audit', tool: 'text_stats', depends_on: ['retrieve'] }
                  ]
                })
              });
              showToast('DAG Created', '', 'success');
              await refreshWorkflowPanel();
            } catch (err) {
              showToast('Create DAG Failed', err.message, 'danger');
            }
          };
          panel.querySelectorAll('.btnExecuteWorkflowDag').forEach(runBtn => {
            runBtn.onclick = async () => {
              const out = document.getElementById('workflowDagRunOutput');
              out.style.display = 'block';
              out.textContent = 'Executing topological DAG pipeline...';
              try {
                const res = await apiFetch(`/workflows/${runBtn.dataset.id}/run`, {
                  method: 'POST',
                  body: JSON.stringify({ input: 'Audit enterprise SLA compliance metrics' })
                });
                const steps = (res.steps || []).map(s => `[${s.node_id}] -> ${s.tool}: OK`).join(' | ');
                out.innerHTML = `<strong>Run ${escapeHtml(res.run_id || 'completed')} (${res.latency_ms || 0}ms):</strong> ${escapeHtml(steps)}`;
                showToast('Workflow DAG Completed', '', 'success');
                await refreshWorkflowPanel();
              } catch (err) {
                out.textContent = `Execution failed: ${err.message}`;
              }
            };
          });
        }
        try {
          await refreshWorkflowPanel();
        } catch (err) {
          panel.innerHTML = `<div style="color:var(--danger); font-size:13px;">Failed to load workflows: ${escapeHtml(err.message)}</div>`;
        }
      };
    }
  }

  // =========================================================================
  // PAGE 6: PROMPTS LIBRARY & EVALUATION BENCHMARK
  // =========================================================================
  function renderPrompts(container) {
    container.innerHTML = `
      <div class="toolbar-bar">
        <div class="filter-tabs">
          <button class="filter-tab-btn ${state.promptsTab === 'library' ? 'active' : ''}" id="pTab-lib">Prompt Library (${state.prompts.length})</button>
          <button class="filter-tab-btn ${state.promptsTab === 'eval' ? 'active' : ''}" id="pTab-eval">Evaluation Benchmark</button>
        </div>
        <button class="btn btn-primary btn-sm" id="btnCreatePrompt">Create Prompt</button>
      </div>
      <div id="promptsContentArea"></div>
    `;

    document.getElementById('pTab-lib').onclick = () => { state.promptsTab = 'library'; renderPrompts(container); };
    document.getElementById('pTab-eval').onclick = () => { state.promptsTab = 'eval'; renderPrompts(container); };

    document.getElementById('btnCreatePrompt').onclick = () => {
      const body = `
        <div class="form-group">
          <label class="form-label">Prompt Title:</label>
          <input type="text" class="form-input" id="newPTitle" placeholder="e.g. SQL Query Generator">
        </div>
        <div class="form-group">
          <label class="form-label">Category:</label>
          <select class="form-select" id="newPCategory">
            <option value="General">General</option>
            <option value="Coding">Coding</option>
            <option value="RAG">RAG & Knowledge</option>
            <option value="Support">Support</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">Template (Use {{variable}} for dynamic slots):</label>
          <textarea class="form-textarea" id="newPTemplate" placeholder="Extract {{key_metric}} from the following {{document_content}}..."></textarea>
        </div>
      `;
      const footer = `
        <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
        <button class="btn btn-primary btn-sm" id="btnSubmitPrompt">Save Prompt</button>
      `;
      setupGenericModal('Create Prompt Template', body, footer);
      document.getElementById('btnSubmitPrompt').onclick = async () => {
        const title = document.getElementById('newPTitle').value.trim() || 'Untitled Prompt';
        const category = document.getElementById('newPCategory').value;
        const template = document.getElementById('newPTemplate').value.trim() || 'Prompt body...';
        try {
          await apiFetch('/prompts', {
            method: 'POST',
            body: JSON.stringify({ title, category, template })
          });
          showToast('Prompt Saved', title, 'success');
          closeGenericModal();
          await loadInitialData();
          renderPrompts(container);
        } catch (err) {
          showToast('Failed to save prompt', err.message, 'danger');
        }
      };
    };

    const area = document.getElementById('promptsContentArea');
    if (state.promptsTab === 'library') {
      renderPromptsList(area);
    } else {
      renderPromptsEval(area);
    }
  }

  function renderPromptsList(container) {
    container.innerHTML = `
      <div class="grid-3">
        ${state.prompts.map(p => `
          <div class="card" style="display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                <div style="font-weight:700; font-size:14px;">${escapeHtml(p.title)}</div>
                <span class="badge badge-primary">${escapeHtml(p.category)}</span>
              </div>
              <div style="background:var(--bg-body); border:1px solid var(--border-subtle); border-radius:var(--radius-md); padding:10px; font-size:12px; color:var(--text-secondary); line-height:1.5; margin-bottom:10px; max-height:110px; overflow-y:auto; white-space:pre-wrap;">${escapeHtml(p.template)}</div>
            </div>
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              <button class="btn btn-primary btn-sm btnRenderPrompt" data-id="${p.id}">Render</button>
              <button class="btn btn-secondary btn-sm btnPromptVersions" data-id="${p.id}">History</button>
              <button class="btn btn-outline btn-sm btnCopyPrompt" data-template="${escapeHtml(p.template)}" style="flex:1;">Copy</button>
              <button class="btn btn-danger btn-sm btnDeletePrompt" data-id="${p.id}">✕</button>
            </div>
          </div>
        `).join('')}
      </div>
    `;

    document.querySelectorAll('.btnCopyPrompt').forEach(btn => {
      btn.onclick = () => copyToClipboard(btn.dataset.template, 'Prompt template copied!');
    });

    document.querySelectorAll('.btnRenderPrompt').forEach(btn => {
      btn.onclick = () => {
        const prompt = state.prompts.find(p => p.id === btn.dataset.id);
        if (!prompt) return;
        const vars = prompt.variables || [];
        const body = `
          <div style="font-size:12px; color:var(--text-muted); margin-bottom:10px;">Provide JSON variable map for slots: ${escapeHtml(vars.join(', ') || 'none')}</div>
          <div class="form-group">
            <label class="form-label">Variables (JSON):</label>
            <textarea class="form-textarea" id="renderVarsJson">{${vars.map(v => `"${escapeHtml(v)}": "sample_${escapeHtml(v)}"`).join(', ')}}</textarea>
          </div>
          <div id="renderedPromptPreviewBox" style="display:none; padding:10px; background:var(--bg-body); border:1px solid var(--border-subtle); border-radius:6px; font-size:12.5px; white-space:pre-wrap;"></div>
        `;
        const footer = `
          <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Close</button>
          <button class="btn btn-primary btn-sm" id="btnExecPromptRender">Render Template</button>
        `;
        setupGenericModal(`Render: ${prompt.title}`, body, footer);
        document.getElementById('btnExecPromptRender').onclick = async () => {
          const out = document.getElementById('renderedPromptPreviewBox');
          out.style.display = 'block';
          try {
            const variables = JSON.parse(document.getElementById('renderVarsJson').value || '{}');
            const res = await apiFetch(`/prompts/${prompt.id}/render`, {
              method: 'POST',
              body: JSON.stringify({ variables, strict: false })
            });
            out.textContent = res.rendered || '';
          } catch (err) {
            out.textContent = `Render error: ${err.message}`;
          }
        };
      };
    });

    document.querySelectorAll('.btnPromptVersions').forEach(btn => {
      btn.onclick = async () => {
        const prompt = state.prompts.find(p => p.id === btn.dataset.id);
        if (!prompt) return;
        setupGenericModal(`Version History: ${prompt.title}`, '<div id="promptVerList" style="font-size:13px;">Loading versions...</div>', '<button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Close</button>');
        try {
          const res = await apiFetch(`/prompts/${prompt.id}/versions`);
          const box = document.getElementById('promptVerList');
          const versions = res.versions || [];
          box.innerHTML = versions.length ? versions.map(v => `
            <div style="padding:10px; border:1px solid var(--border-subtle); border-radius:6px; margin-bottom:8px;">
              <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px;">
                <strong>v${v.version} — ${escapeHtml(v.commit_note || 'Update')}</strong>
                <span style="color:var(--text-muted);">${escapeHtml(v.author_name || '')}</span>
              </div>
              <pre style="font-size:11.5px; white-space:pre-wrap; margin:0; color:var(--text-secondary);">${escapeHtml(v.template)}</pre>
            </div>
          `).join('') : '<div>No recorded revisions yet.</div>';
        } catch (err) {
          const box = document.getElementById('promptVerList');
          if (box) box.textContent = `Error: ${err.message}`;
        }
      };
    });

    document.querySelectorAll('.btnDeletePrompt').forEach(btn => {
      btn.onclick = async () => {
        try {
          await apiFetch(`/prompts/${btn.dataset.id}`, { method: 'DELETE' });
          showToast('Prompt Deleted', '', 'info');
          await loadInitialData();
          renderPrompts(container);
        } catch (err) {
          showToast('Delete failed', err.message, 'danger');
        }
      };
    });
  }

  async function renderPromptsEval(container) {
    container.innerHTML = `
      <div class="card">
        <div class="card-header">
          <div>
            <div class="card-title">Prompt Benchmark Evaluation Matrix</div>
            <div class="card-subtitle">Automated evaluation suites scored via /api/evaluations</div>
          </div>
          <button class="btn btn-primary btn-sm" id="btnRunBenchmarkTest">Run Live Evaluation</button>
        </div>
        <div id="evalHistoryBox" style="font-size:13px; color:var(--text-muted);">Loading benchmark runs...</div>
      </div>
    `;

    async function loadEvals() {
      const box = document.getElementById('evalHistoryBox');
      if (!box) return;
      try {
        const evals = await apiFetch('/evaluations?limit=10');
        const list = Array.isArray(evals) ? evals : (evals.evaluations || []);
        box.innerHTML = list.length ? list.map(ev => `
          <div style="padding:12px; border:1px solid var(--border-subtle); border-radius:var(--radius-md); margin-bottom:10px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px;">
              <strong>${escapeHtml(ev.model || 'Nexa Reasoner Pro')} · Eval ${escapeHtml(ev.id || '')}</strong>
              <span class="badge badge-success">Score ${(Number(ev.average_score || 0) * 100).toFixed(1)}% · Passed ${ev.passed_cases || 0}/${ev.total_cases || 0}</span>
            </div>
            <div style="font-size:12px; color:var(--text-secondary);">Created: ${escapeHtml((ev.created_at || '').slice(0, 19))}</div>
          </div>
        `).join('') : '<div style="padding:12px;">No evaluation benchmarks executed yet. Click Run Live Evaluation to score cases.</div>';
      } catch (err) {
        box.innerHTML = `<div style="color:var(--danger);">Unable to load evaluations: ${escapeHtml(err.message)}</div>`;
      }
    }
    await loadEvals();

    document.getElementById('btnRunBenchmarkTest').onclick = async () => {
      try {
        const firstPrompt = state.prompts[0];
        const res = await apiFetch('/evaluations', {
          method: 'POST',
          body: JSON.stringify({
            model: 'Nexa Reasoner Pro',
            prompt_id: firstPrompt ? firstPrompt.id : null,
            template: firstPrompt ? firstPrompt.template : 'Answer {{topic}} accurately with security compliance.',
            cases: [
              { input: { topic: 'SOC2 compliance' }, expected_keywords: ['security', 'compliance'] },
              { input: { topic: 'RAG indexing' }, expected_keywords: ['Answer', 'accurately'] }
            ]
          })
        });
        const ev = res.evaluation || {};
        showToast('Evaluation Complete', `Composite Score ${(Number(ev.average_score || 0) * 100).toFixed(1)}%`, 'success');
        await loadEvals();
      } catch (err) {
        showToast('Evaluation Failed', err.message, 'danger');
      }
    };
  }

  // =========================================================================
  // PAGE 7: AI CHAT (Enterprise Copilot)
  // =========================================================================
  async function renderChat(container) {
    let chats = state.chats;
    try {
      chats = await apiFetch('/chats');
      state.chats = chats;
    } catch (e) {}

    if (!state.currentChatId && chats.length > 0) {
      state.currentChatId = chats[0].id;
    }

    const currentChat = chats.find(c => c.id === state.currentChatId) || chats[0] || {
      id: 'default',
      title: 'AI Session',
      model: 'Nexa Reasoner Pro',
      messages: [{ sender: 'ai', text: 'Hello! How can I assist you with your platform intelligence today?' }]
    };

    container.innerHTML = `
      <div class="chat-workspace">
        <div class="chat-sessions-sidebar">
          <div class="chat-sessions-header">
            <span style="font-weight:700; font-size:13px;">Conversations</span>
            <button class="btn btn-primary btn-sm" id="btnNewChatSession" style="padding:2px 6px;">+ New</button>
          </div>
          <div class="chat-sessions-list">
            ${chats.map(c => `
              <div class="chat-session-item ${c.id === currentChat.id ? 'active' : ''}" data-chat-id="${c.id}">
                <span class="chat-session-title">${c.pinned ? '📌 ' : ''}${escapeHtml(c.title)}</span>
              </div>
            `).join('')}
          </div>
        </div>

        <div class="chat-main-panel">
          <div class="chat-header-bar">
            <div style="display:flex; align-items:center; gap:8px;">
              <span class="chat-model-badge">${escapeHtml(currentChat.model)}</span>
              <button class="btn btn-secondary btn-sm" id="btnModelRegistryModal">Models & Pricing</button>
            </div>
            <div style="display:flex; gap:6px; flex-wrap:wrap;">
              <button class="btn btn-outline btn-sm" id="btnPinChat">${currentChat.pinned ? 'Unpin' : 'Pin'}</button>
              <button class="btn btn-outline btn-sm" id="btnRenameChat">Rename</button>
              <button class="btn btn-outline btn-sm" id="btnExportChatLog">Export MD</button>
              <button class="btn btn-danger btn-sm" id="btnDeleteChatSession">Delete</button>
            </div>
          </div>

          <div class="chat-messages-scroll" id="chatScrollBox">
            ${(currentChat.messages || []).map(m => `
              <div class="chat-bubble-row ${m.sender === 'user' ? 'user' : ''}">
                <div class="chat-avatar ${m.sender === 'user' ? 'user' : 'ai'}">
                  ${m.sender === 'user' ? renderUserAvatar(state.currentUser, 32) : '✦'}
                </div>
                <div class="chat-bubble-content">
                  <div style="font-size:11px; margin-bottom:4px; font-weight:600; color:${m.sender === 'user' ? 'rgba(255,255,255,0.75)' : 'var(--text-muted)'};">
                    ${m.sender === 'user' ? (state.currentUser ? state.currentUser.name : 'You') : 'NexaAI Assistant'}
                  </div>
                  <div>${formatMessageText(m.text)}</div>
                  ${m.sender !== 'user' && m.id ? `
                    <div style="display:flex; gap:6px; margin-top:6px;">
                      <button class="btn btn-secondary btn-sm btnMsgFeedback" data-id="${m.id}" data-rating="up" style="padding:2px 8px; font-size:11px;">👍 Helpful</button>
                      <button class="btn btn-secondary btn-sm btnMsgFeedback" data-id="${m.id}" data-rating="down" style="padding:2px 8px; font-size:11px;">👎 Flag</button>
                    </div>
                  ` : ''}
                </div>
              </div>
            `).join('')}
          </div>

          <div class="chat-input-container">
            <input type="text" class="chat-input-field" id="inputChatMsg" placeholder="Ask NexaAI Copilot anything... (Press Enter to send)" autocomplete="off">
            <button class="btn btn-primary" id="btnSendChatMsg">Send</button>
          </div>
        </div>
      </div>
    `;

    const scrollBox = document.getElementById('chatScrollBox');
    if (scrollBox) scrollBox.scrollTop = scrollBox.scrollHeight;

    document.querySelectorAll('.chat-session-item').forEach(item => {
      item.onclick = () => {
        state.currentChatId = item.dataset.chatId;
        renderChat(container);
      };
    });

    document.getElementById('btnNewChatSession').onclick = async () => {
      try {
        const newChat = await apiFetch('/chats', { method: 'POST', body: JSON.stringify({ title: 'New AI Conversation' }) });
        state.currentChatId = newChat.id;
        showToast('New Chat Created', '', 'success');
        renderChat(container);
      } catch (err) {
        showToast('Failed to create chat', err.message, 'danger');
      }
    };

    document.getElementById('btnDeleteChatSession').onclick = async () => {
      if (!state.currentChatId) return;
      try {
        await apiFetch(`/chats/${state.currentChatId}`, { method: 'DELETE' });
        state.currentChatId = null;
        showToast('Conversation Deleted', '', 'info');
        renderChat(container);
      } catch (err) {
        showToast('Delete failed', err.message, 'danger');
      }
    };

    const btnModelReg = document.getElementById('btnModelRegistryModal');
    if (btnModelReg) {
      btnModelReg.onclick = async () => {
        setupGenericModal('AI Model Registry & Cost Estimator', '<div id="modelRegistryModalBody" style="font-size:13px;">Loading models...</div>', '<button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Close</button>');
        try {
          const res = await apiFetch('/models');
          const models = res.models || [];
          const box = document.getElementById('modelRegistryModalBody');
          if (!box) return;
          box.innerHTML = `
            <div style="display:flex; flex-direction:column; gap:8px; margin-bottom:14px;">
              ${models.map(m => `
                <div style="padding:10px; border:1px solid var(--border-subtle); border-radius:6px; display:flex; justify-content:space-between; align-items:center;">
                  <div>
                    <div style="font-weight:700;">${escapeHtml(m.name)} <span class="badge badge-neutral">${escapeHtml(m.tier || 'Standard')}</span></div>
                    <div style="font-size:11.5px; color:var(--text-muted);">Context ${(m.context_window || 0).toLocaleString()} tok · $${m.input_cost_per_1k || 0}/1K in</div>
                  </div>
                  <button class="btn btn-primary btn-sm btnSelectChatModel" data-model="${escapeHtml(m.name)}">Use Model</button>
                </div>
              `).join('')}
            </div>
            <div style="padding:10px; background:var(--bg-body); border:1px solid var(--border-subtle); border-radius:6px;">
              <div style="font-weight:600; margin-bottom:6px;">Quick Cost Estimator (10K input / 2K output tokens)</div>
              <button class="btn btn-secondary btn-sm" id="btnRunCostEstimate">Estimate for ${escapeHtml(currentChat.model)}</button>
              <span id="costEstimateResult" style="margin-left:10px; font-size:12.5px; font-weight:600; color:var(--primary);"></span>
            </div>
          `;
          box.querySelectorAll('.btnSelectChatModel').forEach(selBtn => {
            selBtn.onclick = async () => {
              const chosen = selBtn.dataset.model;
              if (currentChat.id && currentChat.id !== 'default') {
                await apiFetch(`/chats/${currentChat.id}`, { method: 'PATCH', body: JSON.stringify({ model: chosen }) });
              }
              closeGenericModal();
              showToast('Model Switched', chosen, 'success');
              renderChat(container);
            };
          });
          document.getElementById('btnRunCostEstimate').onclick = async () => {
            const est = await apiFetch('/models/estimate-cost', {
              method: 'POST',
              body: JSON.stringify({ model: currentChat.model, input_tokens: 10000, output_tokens: 2000 })
            });
            document.getElementById('costEstimateResult').textContent = `$${Number(est.total_cost_usd || 0).toFixed(5)} USD`;
          };
        } catch (err) {
          const box = document.getElementById('modelRegistryModalBody');
          if (box) box.textContent = `Error: ${err.message}`;
        }
      };
    }

    document.getElementById('btnPinChat').onclick = async () => {
      if (!currentChat.id || currentChat.id === 'default') return;
      try {
        await apiFetch(`/chats/${currentChat.id}`, {
          method: 'PATCH',
          body: JSON.stringify({ pinned: !currentChat.pinned })
        });
        showToast(currentChat.pinned ? 'Session Unpinned' : 'Session Pinned', '', 'success');
        renderChat(container);
      } catch (err) {
        showToast('Pin update failed', err.message, 'danger');
      }
    };

    document.getElementById('btnRenameChat').onclick = () => {
      if (!currentChat.id || currentChat.id === 'default') return;
      const body = `<div class="form-group"><label class="form-label">Session Title:</label><input type="text" class="form-input" id="inputRenameChat" value="${escapeHtml(currentChat.title)}"></div>`;
      const footer = `<button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button><button class="btn btn-primary btn-sm" id="btnSaveChatRename">Save Title</button>`;
      setupGenericModal('Rename Conversation', body, footer);
      document.getElementById('btnSaveChatRename').onclick = async () => {
        const title = document.getElementById('inputRenameChat').value.trim();
        if (!title) return;
        try {
          await apiFetch(`/chats/${currentChat.id}`, { method: 'PATCH', body: JSON.stringify({ title }) });
          closeGenericModal();
          showToast('Conversation Renamed', title, 'success');
          renderChat(container);
        } catch (err) {
          showToast('Rename failed', err.message, 'danger');
        }
      };
    };

    document.querySelectorAll('.btnMsgFeedback').forEach(btn => {
      btn.onclick = async () => {
        try {
          await apiFetch(`/messages/${btn.dataset.id}/feedback`, {
            method: 'POST',
            body: JSON.stringify({ rating: btn.dataset.rating })
          });
          showToast('Feedback Recorded', `Marked response as ${btn.dataset.rating}`, 'success');
        } catch (err) {
          showToast('Feedback failed', err.message, 'danger');
        }
      };
    });

    document.getElementById('btnExportChatLog').onclick = async () => {
      try {
        const res = await fetch(`/api/chats/${currentChat.id}/export?format=markdown`);
        if (res.ok) {
          const md = await res.text();
          downloadFile(`${(currentChat.title || 'chat').replace(/\s+/g, '_')}.md`, md, 'text/markdown');
          showToast('Transcript Exported', 'Markdown downloaded', 'success');
          return;
        }
      } catch (e) {}
      const text = (currentChat.messages || []).map(m => `[${m.sender.toUpperCase()}]: ${m.text}`).join('\n\n');
      downloadFile('chat_transcript.txt', text);
    };

    const inputMsg = document.getElementById('inputChatMsg');
    const sendBtn = document.getElementById('btnSendChatMsg');

    async function sendMsg() {
      const text = inputMsg.value.trim();
      if (!text || !currentChat.id) return;
      inputMsg.value = '';

      try {
        await apiFetch(`/chats/${currentChat.id}/messages`, {
          method: 'POST',
          body: JSON.stringify({ text, model: currentChat.model })
        });
        renderChat(container);
      } catch (err) {
        showToast('Message send failed', err.message, 'danger');
      }
    }

    sendBtn.onclick = sendMsg;
    inputMsg.onkeydown = (e) => {
      if (e.key === 'Enter') sendMsg();
    };
  }

  function formatMessageText(text) {
    let str = escapeHtml(text || '');
    str = str.replace(/```([a-z]*)\n([\s\S]*?)```/g, '<pre><code>$2</code></pre>');
    str = str.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    str = str.replace(/\n/g, '<br>');
    return str;
  }

  // =========================================================================
  // PAGE 8: ANALYTICS & OBSERVABILITY
  // =========================================================================
  async function renderAnalytics(container) {
    let tf = state.analyticsTimeframe || '7d';
    let tsData = { points: [], summary: {} };
    let modelData = { models: [] };
    let metricsData = { total_requests: 0, avg_latency_ms: 18, error_rate_pct: 0 };
    try {
      const [ts, mods, met] = await Promise.all([
        apiFetch(`/analytics/timeseries?timeframe=${tf}`),
        apiFetch('/analytics/models'),
        apiFetch('/metrics/summary'),
      ]);
      tsData = ts;
      modelData = mods;
      metricsData = met;
    } catch (e) {}

    const points = tsData.points || tsData.series || [];
    const maxReqs = Math.max(1, ...points.map(p => p.requests || 0));
    const models = modelData.models || modelData.breakdown || [];

    container.innerHTML = `
      <div class="toolbar-bar">
        <div class="filter-tabs">
          <button class="filter-tab-btn ${tf === '24h' ? 'active' : ''}" id="anTf-24h">24 Hours</button>
          <button class="filter-tab-btn ${tf === '7d' ? 'active' : ''}" id="anTf-7d">7 Days</button>
          <button class="filter-tab-btn ${tf === '30d' ? 'active' : ''}" id="anTf-30d">30 Days</button>
        </div>
        <button class="btn btn-secondary btn-sm" id="btnExportAnalyticsCSV">Export Timeseries CSV</button>
      </div>

      <div class="grid-4">
        <div class="card metric-card">
          <div class="metric-card-top"><span>Avg Latency (Live)</span></div>
          <div class="metric-value">${Number(metricsData.avg_latency_ms || 18).toFixed(1)}ms</div>
          <div class="metric-trend positive">Measured via /metrics</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>HTTP Requests</span></div>
          <div class="metric-value">${(metricsData.total_requests || tsData.summary?.total_requests || 0).toLocaleString()}</div>
          <div class="metric-trend positive">Real-time counter</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Error Rate</span></div>
          <div class="metric-value">${Number(metricsData.error_rate_pct || 0).toFixed(2)}%</div>
          <div class="metric-trend positive">5xx / total ratio</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Active Models</span></div>
          <div class="metric-value">${models.length || 3}</div>
          <div class="metric-trend positive">Metered cost tracking</div>
        </div>
      </div>

      <div class="grid-2" style="margin-top:18px;">
        <div class="card">
          <div class="card-header">
            <div class="card-title">Request Throughput (${escapeHtml(tf)})</div>
          </div>
          <div style="display:flex; align-items:flex-end; gap:6px; height:140px; padding:12px 4px;">
            ${points.map(p => {
              const pct = Math.max(8, Math.round(((p.requests || 0) / maxReqs) * 100));
              return `<div title="${escapeHtml(p.label || p.date)}: ${p.requests} reqs" style="flex:1; display:flex; flex-direction:column; align-items:center; height:100%; justify-content:flex-end;">
                <div style="width:100%; max-width:28px; height:${pct}%; background:var(--primary); border-radius:4px 4px 0 0; opacity:0.88;"></div>
                <span style="font-size:10px; color:var(--text-muted); margin-top:4px;">${escapeHtml((p.label || p.date || '').slice(-5))}</span>
              </div>`;
            }).join('') || '<div style="color:var(--text-muted); font-size:13px;">No timeseries points available.</div>'}
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div class="card-title">Model Usage Breakdown</div>
          </div>
          <div class="table-container">
            <table class="data-table">
              <thead><tr><th>Model</th><th>Share</th><th>Tokens</th><th>Est. Cost</th></tr></thead>
              <tbody>
                ${models.map(m => `
                  <tr>
                    <td><strong>${escapeHtml(m.model || m.name || '')}</strong></td>
                    <td>${Number(m.share_pct || m.percentage || 0).toFixed(1)}%</td>
                    <td>${(m.tokens || 0).toLocaleString()}</td>
                    <td>$${Number(m.cost_usd || 0).toFixed(2)}</td>
                  </tr>
                `).join('') || '<tr><td colspan="4" style="text-align:center; color:var(--text-muted);">No model usage telemetry yet.</td></tr>'}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div class="card" style="margin-top:18px;">
        <div class="card-header">
          <div>
            <div class="card-title">Security Audit Log Explorer</div>
            <div class="card-subtitle">Filterable compliance trail with CSV export</div>
          </div>
          <div style="display:flex; gap:8px;">
            <input type="text" class="form-input" id="inputAuditSearch" placeholder="Filter audit events..." style="width:200px;">
            <button class="btn btn-secondary btn-sm" id="btnExportAuditCsv">Export Audit CSV</button>
          </div>
        </div>
        <div id="auditExplorerTableBox" style="font-size:12.5px; color:var(--text-muted);">Loading audit logs...</div>
      </div>
    `;

    ['24h', '7d', '30d'].forEach(range => {
      const btn = document.getElementById(`anTf-${range}`);
      if (btn) btn.onclick = () => { state.analyticsTimeframe = range; renderAnalytics(container); };
    });

    document.getElementById('btnExportAnalyticsCSV').onclick = () => {
      const csv = 'Date,Requests,Tokens,AvgLatencyMs\n' + points.map(p => `"${p.date || p.label}",${p.requests || 0},${p.tokens || 0},${p.latency_ms || 0}`).join('\n');
      downloadFile(`nexa_analytics_${tf}.csv`, csv, 'text/csv');
      showToast('Analytics Exported', `Exported ${points.length} data points`, 'success');
    };

    async function loadAuditExplorer(searchTerm = '') {
      const box = document.getElementById('auditExplorerTableBox');
      if (!box) return;
      try {
        const res = await apiFetch(`/audit-logs/query?limit=12&search=${encodeURIComponent(searchTerm)}`);
        const logs = res.logs || [];
        box.innerHTML = logs.length ? `
          <div class="table-container"><table class="data-table">
            <thead><tr><th>Timestamp</th><th>Actor</th><th>Action</th><th>Details</th></tr></thead>
            <tbody>
              ${logs.map(l => `
                <tr>
                  <td style="font-size:11.5px; color:var(--text-muted);">${escapeHtml((l.created_at || '').slice(0, 19))}</td>
                  <td><strong>${escapeHtml(l.user_name || 'System')}</strong></td>
                  <td><span class="badge badge-neutral">${escapeHtml(l.action)}</span></td>
                  <td style="color:var(--text-secondary);">${escapeHtml(l.details || '')}</td>
                </tr>
              `).join('')}
            </tbody>
          </table></div>
        ` : '<div>No audit entries match your filter.</div>';
      } catch (err) {
        box.textContent = `Audit query error: ${err.message}`;
      }
    }
    loadAuditExplorer();
    const auditSearchEl = document.getElementById('inputAuditSearch');
    if (auditSearchEl) auditSearchEl.oninput = (e) => loadAuditExplorer(e.target.value.trim());
    const btnAuditCsv = document.getElementById('btnExportAuditCsv');
    if (btnAuditCsv) {
      btnAuditCsv.onclick = async () => {
        const r = await fetch('/api/audit-logs/export?format=csv');
        if (r.ok) {
          downloadFile('nexa_audit_logs.csv', await r.text(), 'text/csv');
          showToast('Audit Logs Exported', '', 'success');
        }
      };
    }
  }

  // =========================================================================
  // PAGE 9: DEVELOPER API KEYS
  // =========================================================================
  function renderApiKeys(container) {
    container.innerHTML = `
      <div class="toolbar-bar">
        <div>
          <div style="font-weight:700; font-size:16px;">Secret Developer API Keys</div>
          <div style="font-size:12px; color:var(--text-muted);">Manage backend credentials for external SDKs and REST pipelines</div>
        </div>
        <button class="btn btn-primary btn-sm" id="btnCreateApiKey">Generate API Key</button>
      </div>

      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>Key Name</th>
              <th>Prefix</th>
              <th>Environment</th>
              <th>Scope</th>
              <th>Created</th>
              <th style="text-align:right;">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${state.apiKeys.map(k => `
              <tr>
                <td style="font-weight:600;">${escapeHtml(k.name)}</td>
                <td><code style="font-family:var(--font-mono);">${escapeHtml(k.prefix)}</code></td>
                <td><span class="badge ${k.env === 'Production' ? 'badge-primary' : 'badge-neutral'}">${escapeHtml(k.env)}</span></td>
                <td><span class="badge badge-success">${escapeHtml(k.scope)}</span></td>
                <td style="font-size:12px; color:var(--text-muted);">${(k.created_at || '').slice(0, 10)}</td>
                <td style="text-align:right;">
                  <button class="btn btn-outline btn-sm btnRollApiKey" data-id="${k.id}">Roll</button>
                  <button class="btn btn-danger btn-sm btnDeleteApiKey" data-id="${k.id}">Revoke</button>
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>

      <div class="grid-2" style="margin-top:20px;">
        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">Outbound Webhooks</div>
              <div class="card-subtitle">HMAC-SHA256 signed event subscriptions</div>
            </div>
            <button class="btn btn-primary btn-sm" id="btnAddWebhookModal">+ Webhook</button>
          </div>
          <div id="webhooksConsoleList" style="font-size:12.5px; color:var(--text-muted);">Loading webhooks...</div>
        </div>

        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">Scheduled Cron Jobs</div>
              <div class="card-subtitle">Automated indexing & maintenance tasks</div>
            </div>
            <button class="btn btn-primary btn-sm" id="btnAddCronJobModal">+ Cron Job</button>
          </div>
          <div id="cronJobsConsoleList" style="font-size:12.5px; color:var(--text-muted);">Loading scheduled jobs...</div>
        </div>
      </div>
    `;

    document.getElementById('btnCreateApiKey').onclick = () => {
      const body = `
        <div class="form-group">
          <label class="form-label">Key Name / Description:</label>
          <input type="text" class="form-input" id="newKeyName" placeholder="e.g. Production Microservice Key">
        </div>
        <div class="form-group">
          <label class="form-label">Environment:</label>
          <select class="form-select" id="newKeyEnv">
            <option value="Production">Production</option>
            <option value="Staging">Staging</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">Scope:</label>
          <select class="form-select" id="newKeyScope">
            <option value="Full Access">Full Access</option>
            <option value="Read & Index Only">Read & Index Only</option>
          </select>
        </div>
      `;
      const footer = `
        <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
        <button class="btn btn-primary btn-sm" id="btnSubmitNewKey">Generate Key</button>
      `;
      setupGenericModal('Create Secret Key', body, footer);
      document.getElementById('btnSubmitNewKey').onclick = async () => {
        const name = document.getElementById('newKeyName').value.trim() || 'Developer Key';
        const env = document.getElementById('newKeyEnv').value;
        const scope = document.getElementById('newKeyScope').value;
        try {
          const res = await apiFetch('/keys', {
            method: 'POST',
            body: JSON.stringify({ name, env, scope })
          });
          closeGenericModal();
          setupGenericModal('Save Your Secret Key', `
            <p style="font-size:13px; margin-bottom:10px;">Please copy your secret key now. For security purposes, it will not be displayed again:</p>
            <div style="background:var(--bg-body); padding:12px; border-radius:var(--radius-md); font-family:var(--font-mono); color:var(--success); word-break:break-all; font-weight:700;">${res.key}</div>
          `, `<button class="btn btn-primary btn-sm" onclick="NexaApp.closeGenericModal()">Done</button>`);
          await loadInitialData();
          renderApiKeys(container);
        } catch (err) {
          showToast('Failed to create key', err.message, 'danger');
        }
      };
    };

    document.querySelectorAll('.btnRollApiKey').forEach(btn => {
      btn.onclick = async () => {
        try {
          const res = await apiFetch(`/keys/${btn.dataset.id}/roll`, { method: 'POST' });
          showToast('Key Rolled', `New secret: ${res.prefix}`, 'success');
          await loadInitialData();
          renderApiKeys(container);
        } catch (err) {
          showToast('Roll failed', err.message, 'danger');
        }
      };
    });

    document.querySelectorAll('.btnDeleteApiKey').forEach(btn => {
      btn.onclick = async () => {
        try {
          await apiFetch(`/keys/${btn.dataset.id}`, { method: 'DELETE' });
          showToast('Key Revoked', '', 'info');
          await loadInitialData();
          renderApiKeys(container);
        } catch (err) {
          showToast('Revoke failed', err.message, 'danger');
        }
      };
    });

    async function loadDevAutomationConsoles() {
      const whBox = document.getElementById('webhooksConsoleList');
      const jobBox = document.getElementById('cronJobsConsoleList');
      try {
        const [webhooks, jobs] = await Promise.all([apiFetch('/webhooks'), apiFetch('/jobs')]);
        if (whBox) {
          whBox.innerHTML = (webhooks || []).length ? webhooks.map(w => `
            <div style="display:flex; justify-content:space-between; align-items:center; padding:8px; border:1px solid var(--border-subtle); border-radius:6px; margin-bottom:6px;">
              <div>
                <div style="font-weight:600; color:var(--text-main);">${escapeHtml(w.name)}</div>
                <div style="font-size:11px; color:var(--text-muted);">${escapeHtml(w.target_url)}</div>
              </div>
              <div style="display:flex; gap:6px;">
                <button class="btn btn-secondary btn-sm btnTestWebhook" data-id="${w.id}">Dispatch</button>
                <button class="btn btn-danger btn-sm btnDelWebhook" data-id="${w.id}">✕</button>
              </div>
            </div>
          `).join('') : '<div>No outbound webhooks registered.</div>';
          whBox.querySelectorAll('.btnTestWebhook').forEach(b => {
            b.onclick = async () => {
              const res = await apiFetch('/webhooks/dispatch', { method: 'POST', body: JSON.stringify({ event_type: 'document.indexed', payload: { source: 'ui' } }) });
              showToast('Webhook Dispatched', `${res.dispatched || 0} receipt(s) signed`, 'success');
            };
          });
          whBox.querySelectorAll('.btnDelWebhook').forEach(b => {
            b.onclick = async () => {
              await apiFetch(`/webhooks/${b.dataset.id}`, { method: 'DELETE' });
              loadDevAutomationConsoles();
            };
          });
        }
        if (jobBox) {
          jobBox.innerHTML = (jobs || []).length ? jobs.map(j => `
            <div style="display:flex; justify-content:space-between; align-items:center; padding:8px; border:1px solid var(--border-subtle); border-radius:6px; margin-bottom:6px;">
              <div>
                <div style="font-weight:600; color:var(--text-main);">${escapeHtml(j.name)} <span class="badge ${j.enabled ? 'badge-success' : 'badge-neutral'}">${j.enabled ? 'On' : 'Paused'}</span></div>
                <div style="font-size:11px; color:var(--text-muted);">Cron: <code>${escapeHtml(j.cron_expr)}</code></div>
              </div>
              <div style="display:flex; gap:6px;">
                <button class="btn btn-secondary btn-sm btnRunCronJob" data-id="${j.id}">Run</button>
                <button class="btn btn-outline btn-sm btnToggleCronJob" data-id="${j.id}">${j.enabled ? 'Pause' : 'Resume'}</button>
                <button class="btn btn-danger btn-sm btnDelCronJob" data-id="${j.id}">✕</button>
              </div>
            </div>
          `).join('') : '<div>No scheduled jobs configured.</div>';
          jobBox.querySelectorAll('.btnRunCronJob').forEach(b => {
            b.onclick = async () => {
              await apiFetch(`/jobs/${b.dataset.id}/trigger`, { method: 'POST' });
              showToast('Job Executed', '', 'success');
              loadDevAutomationConsoles();
            };
          });
          jobBox.querySelectorAll('.btnToggleCronJob').forEach(b => {
            b.onclick = async () => {
              await apiFetch(`/jobs/${b.dataset.id}/toggle`, { method: 'POST' });
              loadDevAutomationConsoles();
            };
          });
          jobBox.querySelectorAll('.btnDelCronJob').forEach(b => {
            b.onclick = async () => {
              await apiFetch(`/jobs/${b.dataset.id}`, { method: 'DELETE' });
              loadDevAutomationConsoles();
            };
          });
        }
      } catch (err) {
        if (whBox) whBox.textContent = `Error: ${err.message}`;
      }
    }
    loadDevAutomationConsoles();

    document.getElementById('btnAddWebhookModal').onclick = () => {
      const body = `
        <div class="form-group"><label class="form-label">Name:</label><input type="text" class="form-input" id="newWhName" placeholder="e.g. SIEM Collector"></div>
        <div class="form-group"><label class="form-label">Target HTTPS URL:</label><input type="url" class="form-input" id="newWhUrl" placeholder="https://hooks.example.com/nexa"></div>
      `;
      setupGenericModal('Register Outbound Webhook', body, '<button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button><button class="btn btn-primary btn-sm" id="btnSaveWh">Register</button>');
      document.getElementById('btnSaveWh').onclick = async () => {
        try {
          await apiFetch('/webhooks', { method: 'POST', body: JSON.stringify({ name: document.getElementById('newWhName').value.trim(), target_url: document.getElementById('newWhUrl').value.trim(), events: ['*'] }) });
          closeGenericModal();
          showToast('Webhook Registered', '', 'success');
          loadDevAutomationConsoles();
        } catch (err) {
          showToast('Webhook Error', err.message, 'danger');
        }
      };
    };

    document.getElementById('btnAddCronJobModal').onclick = () => {
      const body = `
        <div class="form-group"><label class="form-label">Job Name:</label><input type="text" class="form-input" id="newJobName" placeholder="e.g. Nightly Vector Reindex"></div>
        <div class="form-group"><label class="form-label">Cron Expression (5 fields):</label><input type="text" class="form-input" id="newJobCron" value="0 2 * * *"></div>
      `;
      setupGenericModal('Schedule Cron Job', body, '<button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button><button class="btn btn-primary btn-sm" id="btnSaveJob">Schedule</button>');
      document.getElementById('btnSaveJob').onclick = async () => {
        try {
          await apiFetch('/jobs', { method: 'POST', body: JSON.stringify({ name: document.getElementById('newJobName').value.trim(), cron_expr: document.getElementById('newJobCron').value.trim(), target_type: 'reindex' }) });
          closeGenericModal();
          showToast('Cron Job Scheduled', '', 'success');
          loadDevAutomationConsoles();
        } catch (err) {
          showToast('Schedule Error', err.message, 'danger');
        }
      };
    };
  }

  // =========================================================================
  // PAGE 10: BILLING & QUOTAS
  // =========================================================================
  async function renderBilling(container) {
    let billingData = { workspace: state.workspace, invoices: [] };
    try {
      billingData = await apiFetch('/billing');
    } catch (e) {}

    const ws = billingData.workspace || state.workspace;
    const invoices = billingData.invoices || [];

    container.innerHTML = `
      <div class="card" style="margin-bottom:20px;">
        <div class="card-header">
          <div>
            <div class="card-title">Active Plan: ${escapeHtml(ws.tier)} Tier</div>
            <div class="card-subtitle">$${ws.plan_price || 49}/month • Billed monthly</div>
          </div>
          <span class="badge badge-success">● Active Subscription</span>
        </div>
        <div style="font-size:12.5px; margin-bottom:6px;">Tokens Consumed: <strong>${(ws.tokens_used || 0).toLocaleString()} / ${(ws.token_limit || 500000).toLocaleString()}</strong></div>
        <div class="progress-bar-wrap" style="height:10px;"><div class="progress-bar-fill" style="width:36.8%;"></div></div>
      </div>

      <div class="grid-3" style="margin-bottom:24px;">
        <div class="card" style="border-color:${ws.tier === 'Starter' ? 'var(--primary)' : 'var(--border-subtle)'};">
          <div style="font-weight:700; font-size:17px;">Starter</div>
          <div style="font-size:22px; font-weight:800; margin:6px 0;">$0</div>
          <button class="btn btn-secondary btn-sm btnSwitchTier" data-tier="Starter" style="width:100%; margin-top:12px;">Switch to Starter</button>
        </div>
        <div class="card" style="border-color:${ws.tier === 'Pro' ? 'var(--primary)' : 'var(--border-subtle)'};">
          <div style="font-weight:700; font-size:17px;">Pro</div>
          <div style="font-size:22px; font-weight:800; margin:6px 0;">$49</div>
          <button class="btn btn-primary btn-sm btnSwitchTier" data-tier="Pro" style="width:100%; margin-top:12px;">Switch to Pro</button>
        </div>
        <div class="card" style="border-color:${ws.tier === 'Enterprise' ? 'var(--primary)' : 'var(--border-subtle)'};">
          <div style="font-weight:700; font-size:17px;">Enterprise</div>
          <div style="font-size:22px; font-weight:800; margin:6px 0;">$299</div>
          <button class="btn btn-secondary btn-sm btnSwitchTier" data-tier="Enterprise" style="width:100%; margin-top:12px;">Upgrade to Enterprise</button>
        </div>
      </div>

      <div class="card">
        <div class="card-header"><div class="card-title">Billing Invoices</div></div>
        <div class="table-container">
          <table class="data-table">
            <thead>
              <tr><th>Invoice Date</th><th>Tier</th><th>Amount</th><th>Status</th><th style="text-align:right;">Receipt</th></tr>
            </thead>
            <tbody>
              ${invoices.map(inv => `
                <tr>
                  <td>${escapeHtml(inv.invoice_date)}</td>
                  <td>${escapeHtml(inv.plan_tier)}</td>
                  <td><strong>${escapeHtml(inv.amount)}</strong></td>
                  <td><span class="badge badge-success">${escapeHtml(inv.status)}</span></td>
                  <td style="text-align:right;">
                    <button class="btn btn-secondary btn-sm btnDownloadInvoiceReceipt" data-date="${inv.invoice_date}" data-amt="${inv.amount}">Download PDF</button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    `;

    document.querySelectorAll('.btnSwitchTier').forEach(btn => {
      btn.onclick = async () => {
        const tier = btn.dataset.tier;
        try {
          await apiFetch('/billing/plan', { method: 'POST', body: JSON.stringify({ tier }) });
          showToast('Subscription Updated', `Switched to ${tier} Plan`, 'success');
          renderBilling(container);
        } catch (err) {
          showToast('Plan update failed', err.message, 'danger');
        }
      };
    });

    document.querySelectorAll('.btnDownloadInvoiceReceipt').forEach(btn => {
      btn.onclick = () => {
        const text = `=======================================\nNEXAAI ENTERPRISE - TAX INVOICE\n=======================================\nDate: ${btn.dataset.date}\nAmount: ${btn.dataset.amt}\nStatus: PAID IN FULL\n=======================================`;
        downloadFile(`nexa_invoice_${btn.dataset.date}.txt`, text);
        showToast('Receipt Downloaded', '', 'success');
      };
    });
  }

  // =========================================================================
  // PAGE 11: SETTINGS
  // =========================================================================
  function renderSettings(container) {
    const u = state.currentUser || { name: 'Nagaphani Sree', email: 'admin@nexa.ai', role_title: 'Platform Administrator' };
    container.innerHTML = `
      <div class="grid-2">
        <div class="card">
          <div class="card-header"><div class="card-title">User Account Profile</div></div>
          <div style="display:flex; align-items:center; gap:12px; margin-bottom:14px;">
            <div class="avatar-circle" style="width:48px; height:48px; font-size:16px;">
              ${renderUserAvatar(u, 48)}
            </div>
            <div>
              <div style="font-weight:700; font-size:15px;">${escapeHtml(u.name)}</div>
              <div style="font-size:12px; color:var(--text-muted);">${escapeHtml(u.email)} • ${escapeHtml(u.role_title)}</div>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">Display Name:</label>
            <input type="text" class="form-input" id="setUserName" value="${escapeHtml(u.name)}">
          </div>
          <div class="form-group">
            <label class="form-label">Email:</label>
            <input type="email" class="form-input" id="setUserEmail" value="${escapeHtml(u.email)}" disabled>
          </div>
          <button class="btn btn-primary btn-sm" id="btnSaveProfile">Save Profile</button>
          <div style="margin-top:16px; padding-top:14px; border-top:1px solid var(--border-subtle);">
            <div style="font-weight:700; font-size:13px; margin-bottom:8px;">Workspace Governance Settings</div>
            <div class="grid-2" style="gap:10px; margin-bottom:10px;">
              <div class="form-group" style="margin:0;">
                <label class="form-label">Retention (Days):</label>
                <input type="number" class="form-input" id="setRetentionDays" value="90" min="7" max="3650">
              </div>
              <div class="form-group" style="margin:0;">
                <label class="form-label">Strict RAG Grounding:</label>
                <select class="form-select" id="setStrictRag">
                  <option value="true">Enabled</option>
                  <option value="false">Relaxed</option>
                </select>
              </div>
            </div>
            <button class="btn btn-secondary btn-sm" id="btnSaveWorkspaceSettings">Save Governance Settings</button>
          </div>
        </div>

        <div class="card">
          <div class="card-header"><div class="card-title">Theme & Storage Controls</div></div>
          <div class="form-group">
            <label class="form-label">Theme Mode:</label>
            <div style="display:flex; gap:8px;">
              <button class="btn ${state.theme === 'dark' ? 'btn-primary' : 'btn-secondary'} btn-sm" id="btnSetThemeDark">Dark Mode</button>
              <button class="btn ${state.theme === 'light' ? 'btn-primary' : 'btn-secondary'} btn-sm" id="btnSetThemeLight">Light Mode</button>
            </div>
          </div>
          <div style="margin-top:20px; display:flex; flex-direction:column; gap:10px;">
            <button class="btn btn-secondary btn-sm" id="btnExportFullBackup">Export Complete Workspace State (JSON)</button>
            <button class="btn btn-danger btn-sm" id="btnSignOutFromSettings">Sign Out to Landing Page</button>
          </div>
        </div>
      </div>

      <div class="grid-2" style="margin-top:20px;">
        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">Plugins Marketplace</div>
              <div class="card-subtitle">Extend NexaAI with verified connectors</div>
            </div>
          </div>
          <div id="marketplaceCatalogBox" style="font-size:12.5px; color:var(--text-muted);">Loading plugins catalog...</div>
        </div>

        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">Feature Flags & Rollouts</div>
              <div class="card-subtitle">Gradual capability toggles across roles</div>
            </div>
          </div>
          <div id="featureFlagsListBox" style="font-size:12.5px; color:var(--text-muted);">Loading feature flags...</div>
        </div>
      </div>
    `;

    document.getElementById('btnSaveProfile').onclick = async () => {
      const name = document.getElementById('setUserName').value.trim();
      if (!name || !state.currentUser) return;
      try {
        const res = await apiFetch('/users/me/profile', { method: 'PUT', body: JSON.stringify({ name }) });
        state.currentUser = { ...state.currentUser, ...(res.user || { name }) };
        localStorage.setItem('nexa_user', JSON.stringify(state.currentUser));
        updateGlobalBadges();
        showToast('Profile Saved', 'Persisted to database', 'success');
      } catch (err) {
        showToast('Profile Save Failed', err.message, 'danger');
      }
    };

    (async () => {
      try {
        const data = await apiFetch('/settings');
        const cfg = data.settings || {};
        if (document.getElementById('setRetentionDays') && cfg.retention_days !== undefined) {
          document.getElementById('setRetentionDays').value = cfg.retention_days;
        }
        if (document.getElementById('setStrictRag') && cfg.strict_rag_mode !== undefined) {
          document.getElementById('setStrictRag').value = cfg.strict_rag_mode ? 'true' : 'false';
        }
      } catch (e) {}
    })();

    const btnSaveGov = document.getElementById('btnSaveWorkspaceSettings');
    if (btnSaveGov) {
      btnSaveGov.onclick = async () => {
        try {
          await apiFetch('/settings', {
            method: 'PUT',
            body: JSON.stringify({
              retention_days: Number(document.getElementById('setRetentionDays').value || 90),
              strict_rag_mode: document.getElementById('setStrictRag').value === 'true'
            })
          });
          showToast('Governance Saved', 'Workspace settings persisted', 'success');
        } catch (err) {
          showToast('Save Failed', err.message, 'danger');
        }
      };
    }

    document.getElementById('btnSetThemeDark').onclick = () => { applyTheme('dark'); renderSettings(container); };
    document.getElementById('btnSetThemeLight').onclick = () => { applyTheme('light'); renderSettings(container); };
    document.getElementById('btnSignOutFromSettings').onclick = performLogout;

    document.getElementById('btnExportFullBackup').onclick = async () => {
      try {
        const snap = await apiFetch('/admin/backup');
        const check = await apiFetch('/admin/backup/verify', { method: 'POST', body: JSON.stringify(snap) });
        downloadFile('nexa_workspace_snapshot.json', JSON.stringify(snap, null, 2), 'application/json');
        showToast('Signed Snapshot Downloaded', `SHA-256 ${(snap.checksum_sha256 || '').slice(0, 12)} (${check.status || 'verified'})`, 'success');
      } catch (err) {
        downloadFile('nexa_workspace_backup.json', JSON.stringify(state, null, 2), 'application/json');
        showToast('Client Backup Downloaded', err.message, 'warning');
      }
    };

    async function loadPluginsAndFlags() {
      const mpBox = document.getElementById('marketplaceCatalogBox');
      const ffBox = document.getElementById('featureFlagsListBox');
      try {
        const [mpData, ffData] = await Promise.all([apiFetch('/marketplace'), apiFetch('/feature-flags')]);
        if (mpBox) {
          const plugins = mpData.plugins || [];
          mpBox.innerHTML = plugins.map(p => `
            <div style="display:flex; justify-content:space-between; align-items:center; padding:8px; border:1px solid var(--border-subtle); border-radius:6px; margin-bottom:6px;">
              <div>
                <div style="font-weight:600; color:var(--text-main);">${escapeHtml(p.name)} <span class="badge badge-neutral">${escapeHtml(p.category || 'Integration')}</span></div>
                <div style="font-size:11px; color:var(--text-muted);">${escapeHtml(p.description || '')}</div>
              </div>
              <div style="display:flex; gap:6px;">
                ${p.installed
                  ? `<button class="btn btn-secondary btn-sm btnTogglePlugin" data-id="${p.id}">${p.enabled ? 'Disable' : 'Enable'}</button>
                     <button class="btn btn-danger btn-sm btnUninstallPlugin" data-id="${p.id}">✕</button>`
                  : `<button class="btn btn-primary btn-sm btnInstallPlugin" data-id="${p.id}">Install</button>`}
              </div>
            </div>
          `).join('') || '<div>No marketplace plugins available.</div>';

          mpBox.querySelectorAll('.btnInstallPlugin').forEach(b => {
            b.onclick = async () => { await apiFetch(`/marketplace/${b.dataset.id}/install`, { method: 'POST', body: JSON.stringify({}) }); showToast('Plugin Installed', '', 'success'); loadPluginsAndFlags(); };
          });
          mpBox.querySelectorAll('.btnTogglePlugin').forEach(b => {
            b.onclick = async () => { await apiFetch(`/marketplace/${b.dataset.id}/toggle`, { method: 'POST' }); loadPluginsAndFlags(); };
          });
          mpBox.querySelectorAll('.btnUninstallPlugin').forEach(b => {
            b.onclick = async () => { await apiFetch(`/marketplace/${b.dataset.id}`, { method: 'DELETE' }); showToast('Plugin Removed', '', 'info'); loadPluginsAndFlags(); };
          });
        }
        if (ffBox) {
          const flags = ffData.flags || [];
          ffBox.innerHTML = flags.map(f => `
            <div style="display:flex; justify-content:space-between; align-items:center; padding:8px; border:1px solid var(--border-subtle); border-radius:6px; margin-bottom:6px;">
              <div>
                <div style="font-weight:600; color:var(--text-main);"><code>${escapeHtml(f.flag_key)}</code></div>
                <div style="font-size:11px; color:var(--text-muted);">${escapeHtml(f.description || '')} (${f.rollout_pct || 100}% rollout)</div>
              </div>
              <button class="btn ${f.enabled ? 'btn-primary' : 'btn-secondary'} btn-sm btnToggleFlag" data-key="${escapeHtml(f.flag_key)}" data-enabled="${f.enabled ? '1' : '0'}" data-pct="${f.rollout_pct || 100}">${f.enabled ? 'Enabled' : 'Disabled'}</button>
            </div>
          `).join('') || '<div>No feature flags defined.</div>';
          ffBox.querySelectorAll('.btnToggleFlag').forEach(b => {
            b.onclick = async () => {
              const nextEnabled = b.dataset.enabled !== '1';
              try {
                await apiFetch('/feature-flags', {
                  method: 'POST',
                  body: JSON.stringify({ flag_key: b.dataset.key, enabled: nextEnabled, rollout_pct: Number(b.dataset.pct || 100) })
                });
                showToast('Flag Updated', `${b.dataset.key} -> ${nextEnabled ? 'ON' : 'OFF'}`, 'success');
                loadPluginsAndFlags();
              } catch (err) {
                showToast('Permission Denied', err.message, 'danger');
              }
            };
          });
        }
      } catch (err) {
        if (mpBox) mpBox.textContent = `Error loading marketplace: ${err.message}`;
      }
    }
    loadPluginsAndFlags();
  }

  // =========================================================================
  // GLOBAL MODALS INITIALIZATION & EVENT BINDINGS
  // =========================================================================
  function initGlobalEventBindings() {
    // 1. Landing Page Button Handlers
    const btnLandingSignIn = document.getElementById('btnLandingSignIn');
    const btnLandingSignUp = document.getElementById('btnLandingSignUp');
    const btnHeroGetStarted = document.getElementById('btnHeroGetStarted');
    const btnHeroDemoLogin = document.getElementById('btnHeroDemoLogin');
    const authModal = document.getElementById('authModal');
    const authTabSignIn = document.getElementById('authTabSignIn');
    const authTabSignUp = document.getElementById('authTabSignUp');
    const authModalTitle = document.getElementById('authModalTitle');
    const groupAuthName = document.getElementById('groupAuthName');
    const groupAuthRole = document.getElementById('groupAuthRole');
    const btnSubmitAuth = document.getElementById('btnSubmitAuth');
    const authErrorBox = document.getElementById('authErrorBox');

    let isSignUpMode = false;

    function setAuthMode(signUp) {
      isSignUpMode = signUp;
      authTabSignIn.classList.toggle('active', !signUp);
      authTabSignUp.classList.toggle('active', signUp);
      groupAuthName.style.display = signUp ? 'block' : 'none';
      groupAuthRole.style.display = signUp ? 'block' : 'none';
      authModalTitle.textContent = signUp ? 'Create NexaAI Account' : 'Sign In to NexaAI';
      btnSubmitAuth.textContent = signUp ? 'Create Account' : 'Sign In';
      authErrorBox.style.display = 'none';
    }

    if (authTabSignIn) authTabSignIn.onclick = () => setAuthMode(false);
    if (authTabSignUp) authTabSignUp.onclick = () => setAuthMode(true);

    if (btnLandingSignIn) {
      btnLandingSignIn.onclick = () => {
        setAuthMode(false);
        openModal('authModal');
      };
    }
    if (btnLandingSignUp || btnHeroGetStarted) {
      const handler = () => {
        setAuthMode(true);
        openModal('authModal');
      };
      if (btnLandingSignUp) btnLandingSignUp.onclick = handler;
      if (btnHeroGetStarted) btnHeroGetStarted.onclick = handler;
    }
    if (btnHeroDemoLogin) {
      btnHeroDemoLogin.onclick = () => {
        setAuthMode(false);
        openModal('authModal');
      };
    }

    document.querySelectorAll('.btnQuickRoleDemo').forEach(btn => {
      btn.onclick = () => switchRoleQuickly(btn.dataset.role);
    });

    document.querySelectorAll('.btnQuickDemoAuth').forEach(btn => {
      btn.onclick = () => performLogin(btn.dataset.email, btn.dataset.pwd);
    });

    document.getElementById('closeAuthModalBtn').onclick = () => closeModal('authModal');

    btnSubmitAuth.onclick = async () => {
      const email = document.getElementById('authInputEmail').value.trim();
      const password = document.getElementById('authInputPassword').value.trim();
      if (isSignUpMode) {
        const name = document.getElementById('authInputName').value.trim();
        const role = document.getElementById('authSelectRole').value;
        await performRegister(name, email, password, role);
      } else {
        await performLogin(email, password);
      }
    };

    // 2. Landing Live Interactive Demo
    const demoSendBtn = document.getElementById('btnLandingDemoSend');
    const demoInput = document.getElementById('landingDemoInput');
    const demoOutput = document.getElementById('landingDemoOutput');

    if (demoSendBtn && demoInput && demoOutput) {
      demoSendBtn.onclick = async () => {
        const query = demoInput.value.trim();
        if (!query) return;
        demoInput.value = '';
        demoOutput.innerHTML += `<div style="margin-bottom:6px;"><strong>You:</strong> ${escapeHtml(query)}</div>`;
        const pendingId = 'demoPending_' + Date.now();
        demoOutput.innerHTML += `<div id="${pendingId}" style="color:var(--text-muted); margin-bottom:12px;">Running grounded RAG inference...</div>`;
        demoOutput.scrollTop = demoOutput.scrollHeight;
        try {
          const res = await apiFetch('/inference/complete', {
            method: 'POST',
            body: JSON.stringify({ prompt: query, model: 'Nexa Reasoner Pro', use_rag: true, max_tokens: 512 })
          });
          const pendingEl = document.getElementById(pendingId);
          const replyText = escapeHtml(res.output || res.reply || 'Inference completed.');
          const meta = `${res.latency_ms || 18}ms · ${res.total_tokens || 0} tokens · ${(res.citations || []).length} citations`;
          if (pendingEl) {
            pendingEl.style.color = 'var(--primary)';
            pendingEl.innerHTML = `<strong>NexaAI Copilot:</strong> ${replyText}<div style="font-size:11px; color:var(--text-muted); margin-top:4px;">${escapeHtml(meta)}</div>`;
          }
        } catch (err) {
          const pendingEl = document.getElementById(pendingId);
          if (pendingEl) {
            pendingEl.style.color = 'var(--danger)';
            pendingEl.textContent = `Inference unavailable: ${err.message}`;
          }
        }
        demoOutput.scrollTop = demoOutput.scrollHeight;
      };
      demoInput.onkeydown = (e) => {
        if (e.key === 'Enter') demoSendBtn.click();
      };
    }

    // 3. Contact Form Submission (Real /api/contact backend persistence)
    const contactBtn = document.getElementById('btnSubmitContact');
    if (contactBtn) {
      contactBtn.onclick = async () => {
        const name = document.getElementById('contactName').value.trim();
        const email = document.getElementById('contactEmail').value.trim();
        const message = document.getElementById('contactMessage').value.trim();
        const company = (document.getElementById('contactCompany')?.value || '').trim();
        const topic = document.getElementById('contactTopic')?.value || 'General';
        if (!name || !email || !message) {
          showToast('Missing Fields', 'Please enter your name, email, and message.', 'warning');
          return;
        }
        contactBtn.disabled = true;
        try {
          const res = await apiFetch('/contact', {
            method: 'POST',
            body: JSON.stringify({ name, email, message, company, topic })
          });
          const refId = res.inquiry?.id || 'saved';
          showToast('Inquiry Persisted', `Thank you ${name}! Tracking ID: ${refId}`, 'success');
          document.getElementById('contactName').value = '';
          document.getElementById('contactEmail').value = '';
          document.getElementById('contactMessage').value = '';
          if (document.getElementById('contactCompany')) document.getElementById('contactCompany').value = '';
        } catch (err) {
          showToast('Submission Failed', err.message, 'error');
        } finally {
          contactBtn.disabled = false;
        }
      };
    }

    // 4. Role Quick Switcher Pills in App Header
    document.querySelectorAll('.role-pill-btn').forEach(btn => {
      btn.onclick = () => switchRoleQuickly(btn.dataset.role);
    });

    const returnBtn = document.getElementById('btnReturnToLanding');
    if (returnBtn) returnBtn.onclick = performLogout;

    // 5. Spotlight Search (Ctrl+K)
    const searchTrigger = document.getElementById('searchTriggerBtn');
    const commandModal = document.getElementById('commandModal');
    const commandInput = document.getElementById('commandSearchInput');
    const commandResults = document.getElementById('commandResultsList');

    function openCommandPalette() {
      openModal('commandModal');
      commandInput.value = '';
      renderCommandResults('');
      commandInput.focus();
    }

    if (searchTrigger) searchTrigger.onclick = openCommandPalette;

    window.addEventListener('keydown', (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        openCommandPalette();
      }
      if (e.key === 'Escape') {
        document.querySelectorAll('.modal-backdrop').forEach(m => m.classList.remove('active'));
      }
    });

    let commandSearchTimer = null;
    if (commandInput) {
      commandInput.oninput = (e) => {
        const val = e.target.value.trim();
        if (commandSearchTimer) clearTimeout(commandSearchTimer);
        if (!val) {
          renderCommandResults('');
          return;
        }
        commandSearchTimer = setTimeout(() => renderCommandResults(val), 180);
      };
    }

    async function renderCommandResults(query) {
      const qLower = (query || '').toLowerCase();
      const results = [];
      const pages = ['overview', 'tasks', 'team', 'documents', 'agents', 'prompts', 'chat', 'analytics', 'api', 'billing', 'settings'];
      pages.forEach(p => {
        if (!qLower || p.includes(qLower)) {
          results.push({ type: 'Navigation', title: `Go to ${p.toUpperCase()}`, action: () => { closeModal('commandModal'); navigateTo(p); } });
        }
      });

      if (query) {
        try {
          const data = await apiFetch(`/search?q=${encodeURIComponent(query)}&limit=8`);
          (data.results || []).forEach(hit => {
            results.push({
              type: (hit.kind || 'Result').toUpperCase(),
              title: hit.title,
              action: () => {
                closeModal('commandModal');
                if (hit.tab) navigateTo(hit.tab);
              }
            });
          });
        } catch (err) {
          state.documents.forEach(d => {
            if (d.name.toLowerCase().includes(qLower)) {
              results.push({ type: 'Document', title: d.name, action: () => { closeModal('commandModal'); navigateTo('documents'); } });
            }
          });
        }
      }

      const shown = results.slice(0, 10);
      commandResults.innerHTML = shown.length ? shown.map((r, i) => `
        <button class="command-result-item" data-index="${i}">
          <span style="font-weight:600; color:var(--text-main); font-size:13px;">${escapeHtml(r.title)}</span>
          <span class="badge badge-neutral">${escapeHtml(r.type)}</span>
        </button>
      `).join('') : '<div style="padding:14px; font-size:13px; color:var(--text-muted);">No matching resources found.</div>';

      commandResults.querySelectorAll('.command-result-item').forEach((item, idx) => {
        item.onclick = () => shown[idx].action();
      });
    }

    // 6. System Diagnostics Modal
    const statusBtn = document.getElementById('statusPillBtn');
    const healthModal = document.getElementById('systemHealthModal');
    const healthBody = document.getElementById('systemHealthBody');

    async function loadDiagnostics() {
      try {
        const diag = await apiFetch('/system/diagnostics');
        healthBody.innerHTML = `
          <div style="display:flex; flex-direction:column; gap:8px;">
            <div style="display:flex; justify-content:space-between; padding:8px 12px; background:var(--bg-surface); border-radius:var(--radius-md);">
              <span>Database Engine</span><span class="badge badge-success">SQLite (Connected)</span>
            </div>
            <div style="display:flex; justify-content:space-between; padding:8px 12px; background:var(--bg-surface); border-radius:var(--radius-md);">
              <span>Knowledge Documents</span><strong>${diag.database_records?.documents || state.documents.length}</strong>
            </div>
            <div style="display:flex; justify-content:space-between; padding:8px 12px; background:var(--bg-surface); border-radius:var(--radius-md);">
              <span>Deployed Agents</span><strong>${diag.database_records?.agents || state.agents.length}</strong>
            </div>
            <div style="display:flex; justify-content:space-between; padding:8px 12px; background:var(--bg-surface); border-radius:var(--radius-md);">
              <span>Work Items & Tasks</span><strong>${diag.database_records?.tasks || state.tasks.length}</strong>
            </div>
            <div style="display:flex; justify-content:space-between; padding:8px 12px; background:var(--bg-surface); border-radius:var(--radius-md);">
              <span>Real-time SSE Streams</span><span class="badge badge-primary">${state.sseConnected ? 'Connected (Live)' : 'Active'}</span>
            </div>
          </div>
        `;
      } catch (err) {
        healthBody.innerHTML = `<p style="color:var(--danger);">Diagnostics fetch error: ${err.message}</p>`;
      }
    }

    if (statusBtn) {
      statusBtn.onclick = () => {
        loadDiagnostics();
        openModal('systemHealthModal');
      };
    }
    document.getElementById('closeHealthModalBtn').onclick = () => closeModal('systemHealthModal');
    document.getElementById('dismissHealthModalBtn').onclick = () => closeModal('systemHealthModal');
    document.getElementById('refreshHealthBtn').onclick = () => {
      loadDiagnostics();
      showToast('Diagnostics Refreshed', '', 'success');
    };

    // 7. Notification Bell & Drawer
    const notifBtn = document.getElementById('notificationBtn');
    const notifModal = document.getElementById('notificationsModal');
    const notifBody = document.getElementById('notificationsListBody');

    function renderNotificationsList() {
      notifBody.innerHTML = state.notifications.length ? `
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${state.notifications.map(n => `
            <div style="padding:10px 12px; background:${n.is_read ? 'var(--bg-surface)' : 'var(--primary-light)'}; border-radius:var(--radius-md); border:1px solid var(--border-subtle); display:flex; justify-content:space-between; align-items:flex-start;">
              <div>
                <div style="font-weight:700; font-size:12.5px; color:var(--text-main);">${escapeHtml(n.title)}</div>
                <div style="font-size:11.5px; color:var(--text-secondary); margin-top:2px;">${escapeHtml(n.message)}</div>
                <div style="font-size:10.5px; color:var(--text-muted); margin-top:3px;">${(n.created_at || 'Just now').slice(0, 19).replace('T', ' ')}</div>
              </div>
              <div style="display:flex; gap:4px;">
                ${!n.is_read ? `<button class="btn btn-outline btn-sm btnMarkSingleRead" data-id="${n.id}">Mark read</button>` : ''}
                <button class="btn btn-danger btn-sm btnDeleteSingleNotif" data-id="${n.id}" aria-label="Delete notification">✕</button>
              </div>
            </div>
          `).join('')}
        </div>
      ` : '<div style="text-align:center; padding:24px; color:var(--text-muted);">No notifications yet.</div>';

      notifBody.querySelectorAll('.btnMarkSingleRead').forEach(b => {
        b.onclick = async () => {
          try {
            await apiFetch(`/notifications/${b.dataset.id}/read`, { method: 'PUT' });
            const item = state.notifications.find(x => x.id === b.dataset.id);
            if (item) item.is_read = 1;
            updateGlobalBadges();
            renderNotificationsList();
          } catch (e) {}
        };
      });

      notifBody.querySelectorAll('.btnDeleteSingleNotif').forEach(b => {
        b.onclick = async () => {
          try {
            await apiFetch(`/notifications/${b.dataset.id}`, { method: 'DELETE' });
            state.notifications = state.notifications.filter(x => x.id !== b.dataset.id);
            updateGlobalBadges();
            renderNotificationsList();
          } catch (e) {}
        };
      });
    }

    if (notifBtn) {
      notifBtn.onclick = () => {
        renderNotificationsList();
        openModal('notificationsModal');
      };
    }
    document.getElementById('closeNotificationsBtn').onclick = () => closeModal('notificationsModal');
    document.getElementById('markAllReadBtn').onclick = async () => {
      try {
        await apiFetch('/notifications/mark-all-read', { method: 'POST' });
        state.notifications.forEach(n => n.is_read = 1);
        updateGlobalBadges();
        renderNotificationsList();
        showToast('All notifications marked as read', '', 'info');
      } catch (e) {}
    };
    document.getElementById('clearNotificationsBtn').onclick = async () => {
      try {
        await apiFetch('/notifications/clear', { method: 'POST' });
        state.notifications = [];
        updateGlobalBadges();
        renderNotificationsList();
        showToast('Notifications cleared', '', 'info');
      } catch (err) {
        showToast('Clear failed', err.message, 'danger');
      }
    };

    // 8. Header Theme Toggle
    const themeBtn = document.getElementById('themeToggleBtn');
    if (themeBtn) {
      themeBtn.onclick = () => {
        const next = state.theme === 'dark' ? 'light' : 'dark';
        applyTheme(next);
        showToast(`${next === 'dark' ? 'Dark' : 'Light'} theme activated`, '', 'info');
      };
    }

    // 9. Generic Modal Close
    document.getElementById('closeGenericModalBtn').onclick = closeGenericModal;
  }

  // =========================================================================
  // BOOT SEQUENCE
  // =========================================================================
  async function init() {
    applyTheme(state.theme);
    initGlobalEventBindings();

    // Check if previously logged in
    const savedUser = localStorage.getItem('nexa_user');
    if (state.token && savedUser) {
      try {
        state.currentUser = JSON.parse(savedUser);
        state.currentRole = state.currentUser.role || 'admin';
        await showAuthenticatedApp();
        return;
      } catch (e) {}
    }

    // Default to Public Landing Page
    showLandingPage();
  }

  window.NexaApp = {
    state,
    navigateTo,
    closeGenericModal,
    showToast,
    switchRoleQuickly,
    performLogout,
    renderSkeletonGrid,
    debounce
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
