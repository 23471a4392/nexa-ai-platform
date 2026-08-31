/**
 * NexaAI Enterprise Platform - Pure Frontend Application Engine
 * 100% Client-side state, zero backend dependencies, full CRUD & interactive workflows
 */

(function () {
  'use strict';

  // --- Initial Default Dataset ---
  const DEFAULT_STATE = {
    workspace: {
      name: 'Nexa Enterprise Workspace',
      environment: 'Production',
      tier: 'Pro',
      tokenLimit: 500000,
      tokensUsed: 184320,
      requestsThisMonth: 4821,
      activeUsers: 1284,
      totalSpend: 37.42,
      planPrice: 49
    },
    user: {
      name: 'Nagaphani Sree',
      email: 'nagaphani@nexa.ai',
      role: 'Administrator',
      initials: 'NS',
      avatarColor: 'linear-gradient(135deg, #6366f1, #8b5cf6)'
    },
    theme: 'dark',
    accentColor: '#6366f1',
    currentChatId: 'chat_1',
    chats: [
      {
        id: 'chat_1',
        title: 'Enterprise Architecture & Scalability',
        model: 'Nexa Reasoner Pro',
        updatedAt: '10 mins ago',
        messages: [
          {
            id: 'm1',
            sender: 'ai',
            time: '10:00 AM',
            text: 'Hello Nagaphani! I am your NexaAI Enterprise Copilot. How can I assist you with your platform architecture, document RAG, or autonomous agents today?'
          },
          {
            id: 'm2',
            sender: 'user',
            time: '10:02 AM',
            text: 'Can you summarize how our RAG pipeline handles document chunking and vector indexing?'
          },
          {
            id: 'm3',
            sender: 'ai',
            time: '10:02 AM',
            text: 'Here is how the NexaAI Document Intelligence pipeline operates:\n\n1. **Extraction & Normalization**: Ingests PDF, DOCX, TXT, and Markdown files and extracts clean text.\n2. **Smart Semantic Chunking**: Splits content into 512-token chunks with 64-token sliding overlap to preserve contextual continuity.\n3. **Dense Embeddings**: Generates 1536-dimensional embeddings with sub-50ms vector indexing.\n4. **Hybrid Search**: Combines BM25 keyword matching and cosine semantic similarity for top-K retrieval.\n\n```json\n{\n  "chunk_size": 512,\n  "overlap": 64,\n  "similarity_metric": "cosine",\n  "top_k": 5\n}\n```\nAll indexed knowledge is immediately available to your AI Agents and Chat sessions.'
          }
        ]
      },
      {
        id: 'chat_2',
        title: 'Data Analyst Agent Setup',
        model: 'Nexa Flash 2.0',
        updatedAt: '2 hours ago',
        messages: [
          {
            id: 'm4',
            sender: 'ai',
            time: '08:15 AM',
            text: 'Data Analyst Agent configured. Ready to run SQL summaries and trend reports on your uploaded datasets.'
          }
        ]
      }
    ],
    documents: [
      {
        id: 'doc_1',
        name: 'Q3_Financial_Analysis.pdf',
        type: 'PDF',
        size: '2.4 MB',
        vectors: 1420,
        chunks: 85,
        status: 'Indexed',
        date: '2026-08-30',
        content: 'Executive Summary: Q3 performance showed 18.4% top-line revenue expansion with gross margins remaining robust at 78.2%. Enterprise ARR increased across North American and APAC regions with retention at 99.2%.'
      },
      {
        id: 'doc_2',
        name: 'Security_Compliance_SOC2.pdf',
        type: 'PDF',
        size: '1.8 MB',
        vectors: 980,
        chunks: 62,
        status: 'Indexed',
        date: '2026-08-28',
        content: 'SOC2 Type II Audit Report: Continuous monitoring, automated intrusion detection, and role-based access control (RBAC) verified with zero critical findings.'
      },
      {
        id: 'doc_3',
        name: 'API_Architecture_Spec.md',
        type: 'Markdown',
        size: '640 KB',
        vectors: 520,
        chunks: 34,
        status: 'Indexed',
        date: '2026-08-25',
        content: 'REST & GraphQL Specification: Endpoints for chat completions, vector embeddings, streaming tokens, asynchronous task queue, and agent execution triggers.'
      },
      {
        id: 'doc_4',
        name: 'Customer_Support_FAQ.txt',
        type: 'TXT',
        size: '320 KB',
        vectors: 310,
        chunks: 19,
        status: 'Indexed',
        date: '2026-08-20',
        content: 'Customer Operations Knowledge: Standard operating procedures, tier-1 escalation pathways, SLA commitments (1-hour response), and common troubleshooting guides.'
      }
    ],
    agents: [
      {
        id: 'agent_1',
        name: 'RAG Knowledge Copilot',
        role: 'Document Intelligence',
        model: 'Nexa Reasoner Pro',
        status: 'Active',
        executions: 1428,
        schedule: 'On-Demand',
        systemPrompt: 'You are an expert enterprise research assistant. Search indexed company documents and provide concise, fact-checked answers with precise citations.',
        tools: ['Document Retrieval', 'Web Search', 'Vector Store'],
        lastRun: '10 mins ago'
      },
      {
        id: 'agent_2',
        name: 'Code Reviewer & Security Auditor',
        role: 'Engineering',
        model: 'Nexa Code Specialist',
        status: 'Active',
        executions: 842,
        schedule: 'Daily (02:00 UTC)',
        systemPrompt: 'Inspect code pull requests for potential security vulnerabilities, performance bottlenecks, and adherence to clean architecture principles.',
        tools: ['Code Sandbox', 'Git Integration', 'Syntax Parser'],
        lastRun: '1 hour ago'
      },
      {
        id: 'agent_3',
        name: 'Customer Support Auto-Responder',
        role: 'Operations',
        model: 'Nexa Flash 2.0',
        status: 'Paused',
        executions: 2550,
        schedule: 'Continuous',
        systemPrompt: 'Draft empathetic, accurate resolution steps for customer tickets utilizing the support knowledge base.',
        tools: ['Zendesk Webhook', 'Document Retrieval'],
        lastRun: '2 days ago'
      }
    ],
    prompts: [
      {
        id: 'prompt_1',
        title: 'Executive Document Summarizer',
        category: 'RAG',
        template: 'You are an executive chief of staff. Review the following document and synthesize a 3-bullet summary focused on key outcomes, risk factors, and recommended action items.\n\nDocument text:\n{{document_content}}\n\nFocus Area:\n{{focus_area}}',
        variables: ['document_content', 'focus_area'],
        uses: 894,
        author: 'Nagaphani Sree'
      },
      {
        id: 'prompt_2',
        title: 'Python REST API Generator',
        category: 'Coding',
        template: 'Write a production-grade Python Flask/FastAPI endpoint implementing {{feature_name}} with request validation, structured JSON responses, and error handling.\n\nRequirements:\n{{requirements}}',
        variables: ['feature_name', 'requirements'],
        uses: 612,
        author: 'Nagaphani Sree'
      },
      {
        id: 'prompt_3',
        title: 'Customer Escalation Resolver',
        category: 'Support',
        template: 'Draft a professional resolution email to customer {{customer_name}} regarding their issue {{issue_description}}. Acknowledge the impact and provide concrete resolution steps.',
        variables: ['customer_name', 'issue_description'],
        uses: 420,
        author: 'Support Team'
      }
    ],
    apiKeys: [
      {
        id: 'key_1',
        name: 'Production Gateway Key',
        key: 'nx_live_8f7b2a91c0e34f8281a7b',
        prefix: 'nx_live_••••••••81a7',
        env: 'Production',
        scope: 'Full Access',
        created: '2026-08-15',
        lastUsed: '2 mins ago'
      },
      {
        id: 'key_2',
        name: 'Staging Integration Key',
        key: 'nx_test_3c92e811d0449a7165e2b',
        prefix: 'nx_test_••••••••65e2',
        env: 'Staging',
        scope: 'Read & Index Only',
        created: '2026-08-20',
        lastUsed: '1 hour ago'
      }
    ],
    invoices: [
      { id: 'INV-2026-08', date: 'Aug 01, 2026', amount: '$37.42', status: 'Paid', plan: 'Pro Tier' },
      { id: 'INV-2026-07', date: 'Jul 01, 2026', amount: '$34.10', status: 'Paid', plan: 'Pro Tier' },
      { id: 'INV-2026-06', date: 'Jun 01, 2026', amount: '$29.85', status: 'Paid', plan: 'Pro Tier' }
    ],
    notifications: [
      { id: 'n1', title: 'Document Indexed', desc: 'Q3_Financial_Analysis.pdf embeddings generated.', time: '5m ago', read: false, type: 'success' },
      { id: 'n2', title: 'Agent Deployed', desc: 'RAG Knowledge Copilot updated to Reasoner Pro.', time: '1h ago', read: false, type: 'info' },
      { id: 'n3', title: 'Usage Alert', desc: 'Monthly token quota is at 36.8% capacity.', time: '1d ago', read: true, type: 'warning' }
    ],
    settings: {
      defaultModel: 'Nexa Reasoner Pro',
      maxTokens: 4096,
      rateLimit: 120,
      emailAlerts: true,
      usageThresholdAlert: true,
      weeklyDigest: true
    },
    activities: [
      { id: 'a1', desc: 'Document indexed: Q3_Financial_Analysis.pdf', time: '2m ago', type: 'doc' },
      { id: 'a2', desc: 'Agent executed: RAG Knowledge Copilot', time: '18m ago', type: 'agent' },
      { id: 'a3', desc: 'API key validated: Production Gateway Key', time: '42m ago', type: 'key' },
      { id: 'a4', desc: 'New chat session: Enterprise Architecture', time: '1h ago', type: 'chat' }
    ]
  };

  // --- State Persistence Manager ---
  class Store {
    constructor() {
      this.state = this.load();
    }
    load() {
      try {
        const saved = localStorage.getItem('nexa_ai_state_v3');
        if (saved) return JSON.parse(saved);
      } catch (e) {
        console.warn('Storage unavailable, using in-memory state');
      }
      return JSON.parse(JSON.stringify(DEFAULT_STATE));
    }
    save() {
      try {
        localStorage.setItem('nexa_ai_state_v3', JSON.stringify(this.state));
      } catch (e) {}
    }
    reset() {
      this.state = JSON.parse(JSON.stringify(DEFAULT_STATE));
      this.save();
    }
  }

  const store = new Store();
  let currentPage = 'overview';
  let overviewTimeframe = '30d';
  let overviewActivityFilter = 'all';
  let documentsFilter = 'all';
  let documentsSearch = '';
  let documentsSort = 'newest';
  let agentsFilter = 'all';
  let agentsSearch = '';
  let promptsTab = 'library';
  let promptsCategory = 'all';
  let promptsSearch = '';
  let analyticsTimeframe = '30d';
  let analyticsMetricView = 'requests';
  let codeSnippetLang = 'python';

  // --- Toast Manager ---
  function showToast(title, desc = '', type = 'success') {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    
    let iconSvg = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>';
    if (type === 'warning') {
      iconSvg = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>';
    } else if (type === 'danger') {
      iconSvg = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>';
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
      setTimeout(() => toast.remove(), 300);
    }, 3800);
  }

  // --- Modal Helpers ---
  function openModal(modalId) {
    const el = document.getElementById(modalId);
    if (el) el.classList.add('active');
  }

  function closeModal(modalId) {
    const el = document.getElementById(modalId);
    if (el) el.classList.remove('active');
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

  function generateId(prefix = 'id') {
    return `${prefix}_${Math.random().toString(36).substr(2, 9)}`;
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
    store.state.theme = theme;
    store.save();
    if (theme === 'light') {
      document.body.classList.add('light-theme');
    } else {
      document.body.classList.remove('light-theme');
    }
  }

  // --- Top Navigation & Page Rendering ---
  const PAGES = {
    overview: {
      title: 'Overview',
      eyebrow: 'AI PLATFORM / ENTERPRISE WORKSPACE',
      render: renderOverview
    },
    chat: {
      title: 'AI Chat',
      eyebrow: 'ENTERPRISE ORCHESTRATION / INTELLIGENCE',
      render: renderChat
    },
    documents: {
      title: 'Documents',
      eyebrow: 'KNOWLEDGE BASE / RAG INTELLIGENCE',
      render: renderDocuments
    },
    agents: {
      title: 'AI Agents',
      eyebrow: 'AUTONOMOUS WORKFLOWS / MULTI-AGENT',
      render: renderAgents
    },
    prompts: {
      title: 'Prompt Library',
      eyebrow: 'PROMPT ENGINEERING & EVALUATION',
      render: renderPrompts
    },
    analytics: {
      title: 'Analytics & Observability',
      eyebrow: 'SYSTEM METRICS & USAGE TELEMETRY',
      render: renderAnalytics
    },
    api: {
      title: 'API Keys',
      eyebrow: 'DEVELOPER GATEWAY & CREDENTIALS',
      render: renderApiKeys
    },
    billing: {
      title: 'Billing & Subscriptions',
      eyebrow: 'PLAN MANAGEMENT & USAGE QUOTAS',
      render: renderBilling
    },
    settings: {
      title: 'Settings',
      eyebrow: 'WORKSPACE & SYSTEM CONFIGURATION',
      render: renderSettings
    }
  };

  function navigateTo(pageKey) {
    if (!PAGES[pageKey]) pageKey = 'overview';
    currentPage = pageKey;
    
    // Update Header
    document.getElementById('headerTitle').textContent = PAGES[pageKey].title;
    document.getElementById('headerEyebrow').textContent = PAGES[pageKey].eyebrow;
    
    // Update Navigation UI
    document.querySelectorAll('.nav-btn').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.page === pageKey);
    });

    // Close Mobile Menu if open
    document.getElementById('sidebar').classList.remove('mobile-open');

    // Render Page
    const content = document.getElementById('content');
    content.innerHTML = '';
    PAGES[pageKey].render(content);

    // Sync badges & header info
    updateGlobalBadges();
  }

  function updateGlobalBadges() {
    const docBadge = document.getElementById('docCountBadge');
    if (docBadge) docBadge.textContent = store.state.documents.length;

    const agentBadge = document.getElementById('agentCountBadge');
    if (agentBadge) agentBadge.textContent = store.state.agents.length;

    const notifDot = document.getElementById('notificationBadgeDot');
    const unreadCount = store.state.notifications.filter(n => !n.read).length;
    if (notifDot) {
      notifDot.style.display = unreadCount > 0 ? 'block' : 'none';
    }

    const sbName = document.getElementById('sidebarUserName');
    if (sbName) sbName.textContent = store.state.user.name;

    const sbRole = document.getElementById('sidebarUserRole');
    if (sbRole) sbRole.textContent = store.state.user.role;

    const sbAvatar = document.getElementById('sidebarAvatar');
    if (sbAvatar) {
      sbAvatar.textContent = store.state.user.initials;
      sbAvatar.style.background = store.state.user.avatarColor || 'linear-gradient(135deg, #6366f1, #8b5cf6)';
    }

    const hdrAvatar = document.getElementById('headerAvatar');
    if (hdrAvatar) {
      hdrAvatar.textContent = store.state.user.initials;
      hdrAvatar.style.background = store.state.user.avatarColor || 'linear-gradient(135deg, #6366f1, #8b5cf6)';
    }
  }

  // =========================================================================
  // PAGE 1: OVERVIEW
  // =========================================================================
  function renderOverview(container) {
    const tf = overviewTimeframe;
    const ws = store.state.workspace;
    
    // Multipliers for timeframes
    const mult = tf === '24h' ? 0.04 : tf === '7d' ? 0.25 : tf === '30d' ? 1.0 : 11.4;
    const requests = Math.round(ws.requestsThisMonth * mult).toLocaleString();
    const tokens = (ws.tokensUsed * mult / 1000).toFixed(1) + 'K';
    const users = Math.round(ws.activeUsers * (tf === '24h' ? 0.15 : tf === '7d' ? 0.45 : 1.0)).toLocaleString();
    const spend = '$' + (ws.totalSpend * mult).toFixed(2);

    const chartData = tf === '24h'
      ? [12, 18, 25, 30, 42, 58, 65, 78, 92, 85, 70, 96]
      : tf === '7d'
      ? [35, 48, 62, 55, 78, 88, 94]
      : tf === '30d'
      ? [42, 65, 52, 76, 58, 83, 70, 92, 64, 78, 88, 96]
      : [320, 410, 390, 520, 610, 580, 720, 810, 890, 940, 1020, 1150].map(v => Math.round(v / 12));

    const chartLabels = tf === '24h'
      ? ['02h', '04h', '06h', '08h', '10h', '12h', '14h', '16h', '18h', '20h', '22h', '24h']
      : tf === '7d'
      ? ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
      : tf === '30d'
      ? ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
      : ['2025 Q1', 'Q2', 'Q3', 'Q4', '2026 Q1', 'Q2', 'Q3', 'Q4', '2027 Q1', 'Q2', 'Q3', 'Q4'];

    const filteredActivities = store.state.activities.filter(a => {
      if (overviewActivityFilter === 'all') return true;
      return a.type === overviewActivityFilter;
    });

    container.innerHTML = `
      <!-- Top Action Toolbar -->
      <div class="toolbar-bar" style="margin-bottom: 20px;">
        <div style="display:flex; align-items:center; gap:8px;">
          <span style="font-weight:600; font-size:13px; color:var(--text-secondary);">Timeframe:</span>
          <div class="filter-tabs">
            <button class="filter-tab-btn ${tf === '24h' ? 'active' : ''}" id="tf-24h">24 Hours</button>
            <button class="filter-tab-btn ${tf === '7d' ? 'active' : ''}" id="tf-7d">7 Days</button>
            <button class="filter-tab-btn ${tf === '30d' ? 'active' : ''}" id="tf-30d">30 Days</button>
            <button class="filter-tab-btn ${tf === '12m' ? 'active' : ''}" id="tf-12m">12 Months</button>
          </div>
        </div>
        <div class="toolbar-actions">
          <button class="btn btn-secondary btn-sm" id="btnExportOverview">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
            <span>Export Report (CSV)</span>
          </button>
          <button class="btn btn-primary btn-sm" id="btnQuickChat">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            <span>Start AI Chat</span>
          </button>
        </div>
      </div>

      <!-- 4 Primary Metric Cards -->
      <div class="grid-4">
        <div class="card metric-card">
          <div class="metric-card-top">
            <span>Total Requests</span>
            <div class="metric-icon-box">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
            </div>
          </div>
          <div class="metric-value">${requests}</div>
          <div class="metric-trend positive">↑ 18.4% vs prev period</div>
        </div>

        <div class="card metric-card">
          <div class="metric-card-top">
            <span>Tokens Processed</span>
            <div class="metric-icon-box" style="background:rgba(139, 92, 246, 0.15); color:var(--accent-purple);">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>
            </div>
          </div>
          <div class="metric-value">${tokens}</div>
          <div class="metric-trend positive">↑ 12.8% throughput</div>
        </div>

        <div class="card metric-card">
          <div class="metric-card-top">
            <span>Active Users</span>
            <div class="metric-icon-box" style="background:rgba(6, 182, 212, 0.15); color:var(--accent-cyan);">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
            </div>
          </div>
          <div class="metric-value">${users}</div>
          <div class="metric-trend positive">↑ 7.2% active seat count</div>
        </div>

        <div class="card metric-card">
          <div class="metric-card-top">
            <span>AI Spend / Month</span>
            <div class="metric-icon-box" style="background:var(--success-bg); color:var(--success);">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="1" x2="12" y2="23"/><path d="M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/></svg>
            </div>
          </div>
          <div class="metric-value">${spend}</div>
          <div class="metric-trend positive">↓ 4.1% cost efficiency</div>
        </div>
      </div>

      <!-- Usage Analytics Chart & Recent Activity Split -->
      <div class="split-layout">
        <!-- Interactive Chart Card -->
        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">Platform Request Telemetry</div>
              <div class="card-subtitle">Aggregated AI inference and RAG queries (${tf})</div>
            </div>
            <span class="badge badge-primary">P99 SLA: 99.98%</span>
          </div>

          <div class="chart-container" id="overviewBarChart">
            ${chartData.map((val, idx) => `
              <div class="chart-bar-group" data-val="${val}" data-lbl="${chartLabels[idx]}">
                <div class="chart-tooltip">${chartLabels[idx]}: ${(val * 50).toLocaleString()} reqs</div>
                <div class="chart-bar" style="height: ${Math.max(12, val)}%;"></div>
                <div class="chart-x-label">${chartLabels[idx]}</div>
              </div>
            `).join('')}
          </div>
        </div>

        <!-- Live Activity Card -->
        <div class="card">
          <div class="card-header">
            <div>
              <div class="card-title">Live Activity Log</div>
              <div class="card-subtitle">Real-time audit trail of platform events</div>
            </div>
          </div>

          <div style="display:flex; gap:5px; margin-bottom:14px;" class="filter-tabs">
            <button class="filter-tab-btn ${overviewActivityFilter === 'all' ? 'active' : ''}" id="act-all">All</button>
            <button class="filter-tab-btn ${overviewActivityFilter === 'doc' ? 'active' : ''}" id="act-doc">Docs</button>
            <button class="filter-tab-btn ${overviewActivityFilter === 'agent' ? 'active' : ''}" id="act-agent">Agents</button>
            <button class="filter-tab-btn ${overviewActivityFilter === 'chat' ? 'active' : ''}" id="act-chat">Chats</button>
          </div>

          <div style="display:flex; flex-direction:column; gap:8px;">
            ${filteredActivities.length ? filteredActivities.map(item => `
              <div style="display:flex; align-items:center; justify-content:space-between; padding:10px 12px; background:var(--bg-surface); border-radius:var(--radius-md); border:1px solid var(--border-subtle);">
                <div style="font-size:12.5px; color:var(--text-main); font-weight:500;">
                  ${escapeHtml(item.desc)}
                </div>
                <span class="badge badge-neutral">${escapeHtml(item.time)}</span>
              </div>
            `).join('') : '<div style="color:var(--text-muted); font-size:12px; padding:10px 0;">No activities for this filter.</div>'}
          </div>
        </div>
      </div>

      <!-- Quick Action Cards Section -->
      <div class="card" style="margin-top: 10px;">
        <div class="card-header">
          <div class="card-title">Quick Platform Workflows</div>
          <div class="card-subtitle">Launch common enterprise operations with single-click shortcuts</div>
        </div>
        <div class="grid-4" style="margin-bottom:0;">
          <button class="btn btn-secondary" style="padding:14px; justify-content:flex-start; text-align:left;" id="btnGoDocs">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="color:var(--primary);"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
            <div>
              <div style="font-weight:600; font-size:13px; color:var(--text-main);">Upload Document</div>
              <div style="font-size:11px; color:var(--text-muted);">Index knowledge for RAG</div>
            </div>
          </button>

          <button class="btn btn-secondary" style="padding:14px; justify-content:flex-start; text-align:left;" id="btnGoAgents">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="color:var(--accent-purple);"><rect x="3" y="11" width="18" height="10" rx="2"/><circle cx="12" cy="5" r="2"/></svg>
            <div>
              <div style="font-weight:600; font-size:13px; color:var(--text-main);">Deploy AI Agent</div>
              <div style="font-size:11px; color:var(--text-muted);">Autonomous workflows</div>
            </div>
          </button>

          <button class="btn btn-secondary" style="padding:14px; justify-content:flex-start; text-align:left;" id="btnGoKeys">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="color:var(--accent-cyan);"><path d="M21 2l-2 2m-1.5 1.5L16 7l-1.5-1.5-3.5 3.5 1.5 1.5L11 12l-1.5-1.5L6 14l-4 8 8-4"/></svg>
            <div>
              <div style="font-weight:600; font-size:13px; color:var(--text-main);">Create API Key</div>
              <div style="font-size:11px; color:var(--text-muted);">Developer REST access</div>
            </div>
          </button>

          <button class="btn btn-secondary" style="padding:14px; justify-content:flex-start; text-align:left;" id="btnGoPrompts">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="color:var(--success);"><path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/></svg>
            <div>
              <div style="font-weight:600; font-size:13px; color:var(--text-main);">Prompt Library</div>
              <div style="font-size:11px; color:var(--text-muted);">Templates & evaluation</div>
            </div>
          </button>
        </div>
      </div>
    `;

    // Event Handlers
    document.getElementById('tf-24h').onclick = () => { overviewTimeframe = '24h'; renderOverview(container); };
    document.getElementById('tf-7d').onclick = () => { overviewTimeframe = '7d'; renderOverview(container); };
    document.getElementById('tf-30d').onclick = () => { overviewTimeframe = '30d'; renderOverview(container); };
    document.getElementById('tf-12m').onclick = () => { overviewTimeframe = '12m'; renderOverview(container); };

    document.getElementById('act-all').onclick = () => { overviewActivityFilter = 'all'; renderOverview(container); };
    document.getElementById('act-doc').onclick = () => { overviewActivityFilter = 'doc'; renderOverview(container); };
    document.getElementById('act-agent').onclick = () => { overviewActivityFilter = 'agent'; renderOverview(container); };
    document.getElementById('act-chat').onclick = () => { overviewActivityFilter = 'chat'; renderOverview(container); };

    document.getElementById('btnQuickChat').onclick = () => navigateTo('chat');
    document.getElementById('btnGoDocs').onclick = () => navigateTo('documents');
    document.getElementById('btnGoAgents').onclick = () => navigateTo('agents');
    document.getElementById('btnGoKeys').onclick = () => navigateTo('api');
    document.getElementById('btnGoPrompts').onclick = () => navigateTo('prompts');

    document.getElementById('btnExportOverview').onclick = () => {
      const csv = `Metric,Value,Timeframe\nTotal Requests,${requests},${tf}\nTokens Processed,${tokens},${tf}\nActive Users,${users},${tf}\nAI Spend,${spend},${tf}\nGenerated At,${new Date().toISOString()},${tf}`;
      downloadFile(`nexa-overview-${tf}-report.csv`, csv, 'text/csv');
      showToast('Overview report downloaded', `Exported data for ${tf}`, 'success');
    };
  }

  // =========================================================================
  // PAGE 2: AI CHAT (Full-featured assistant)
  // =========================================================================
  function renderChat(container) {
    const currentChat = store.state.chats.find(c => c.id === store.state.currentChatId) || store.state.chats[0];
    if (!currentChat) return;

    container.innerHTML = `
      <div class="chat-workspace">
        <!-- Sessions Sidebar -->
        <div class="chat-sessions-sidebar">
          <div class="chat-sessions-header">
            <span style="font-weight:700; font-size:13px; color:var(--text-main);">Conversations</span>
            <button class="btn btn-primary btn-sm btn-icon-only" id="btnNewChat" title="Start New Conversation">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            </button>
          </div>

          <div class="chat-sessions-list" id="chatSessionsList">
            ${store.state.chats.map(c => `
              <div class="chat-session-item ${c.id === currentChat.id ? 'active' : ''}" data-chat-id="${c.id}">
                <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="flex-shrink:0;"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>
                <span class="chat-session-title">${escapeHtml(c.title)}</span>
                ${store.state.chats.length > 1 ? `
                  <button class="btn-delete-chat" data-delete-id="${c.id}" title="Delete session" style="background:transparent; border:0; color:var(--text-muted); cursor:pointer; padding:2px 4px;">✕</button>
                ` : ''}
              </div>
            `).join('')}
          </div>
        </div>

        <!-- Chat Main Panel -->
        <div class="chat-main-panel">
          <!-- Chat Header Bar -->
          <div class="chat-header-bar">
            <div style="display:flex; align-items:center; gap:10px;">
              <span class="chat-model-badge">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
                <span id="activeModelLabel">${escapeHtml(currentChat.model)}</span>
              </span>
              <button class="btn btn-outline btn-sm" id="btnSwitchModel">Switch Model</button>
            </div>

            <div style="display:flex; gap:8px;">
              <button class="btn btn-outline btn-sm" id="btnRenameChat" title="Rename Title">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 20h9"/><path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"/></svg>
                <span>Rename</span>
              </button>
              <button class="btn btn-outline btn-sm" id="btnExportChat" title="Export Transcript">
                <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
                <span>Export</span>
              </button>
              <button class="btn btn-danger btn-sm" id="btnClearChat" title="Clear messages">Clear</button>
            </div>
          </div>

          <!-- Messages Scroll View -->
          <div class="chat-messages-scroll" id="chatMessagesScroll">
            ${currentChat.messages.map(msg => renderChatMessageBubble(msg)).join('')}
          </div>

          <!-- Prompt Suggestions -->
          <div class="chat-suggestions-bar">
            <span style="font-size:11px; color:var(--text-muted); font-weight:600; padding:4px 0;">Suggestions:</span>
            <button class="chat-suggestion-pill" data-prompt="Explain RAG Architecture and chunking strategies">Explain RAG Architecture</button>
            <button class="chat-suggestion-pill" data-prompt="Write a Python Flask API with error handling">Generate Python API</button>
            <button class="chat-suggestion-pill" data-prompt="Analyze SaaS unit economics and LTV/CAC ratios">Analyze SaaS Metrics</button>
            <button class="chat-suggestion-pill" data-prompt="How do I configure an Autonomous Agent with tools?">Autonomous Agent Setup</button>
          </div>

          <!-- Composer Form -->
          <div class="chat-input-container">
            <input type="text" class="chat-input-field" id="chatInput" placeholder="Message NexaAI Copilot... (Press Enter to send)" autocomplete="off">
            <button class="btn btn-primary" id="btnSendChat">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/></svg>
              <span>Send</span>
            </button>
          </div>
        </div>
      </div>
    `;

    // Scroll to bottom
    const scrollArea = document.getElementById('chatMessagesScroll');
    if (scrollArea) scrollArea.scrollTop = scrollArea.scrollHeight;

    // Attach Event Handlers
    document.querySelectorAll('.chat-session-item').forEach(item => {
      item.onclick = (e) => {
        if (e.target.classList.contains('btn-delete-chat')) return;
        store.state.currentChatId = item.dataset.chatId;
        store.save();
        renderChat(container);
      };
    });

    document.querySelectorAll('.btn-delete-chat').forEach(delBtn => {
      delBtn.onclick = (e) => {
        e.stopPropagation();
        const deleteId = delBtn.dataset.deleteId;
        if (store.state.chats.length <= 1) return;
        store.state.chats = store.state.chats.filter(c => c.id !== deleteId);
        if (store.state.currentChatId === deleteId) {
          store.state.currentChatId = store.state.chats[0].id;
        }
        store.save();
        showToast('Conversation deleted', '', 'info');
        renderChat(container);
      };
    });

    document.getElementById('btnNewChat').onclick = () => {
      const newId = generateId('chat');
      const newChatObj = {
        id: newId,
        title: `AI Session #${store.state.chats.length + 1}`,
        model: store.state.settings.defaultModel || 'Nexa Reasoner Pro',
        updatedAt: 'Just now',
        messages: [
          {
            id: generateId('m'),
            sender: 'ai',
            time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
            text: 'Hello! I am ready to help you with research, code generation, document queries, or autonomous workflows. What would you like to explore?'
          }
        ]
      };
      store.state.chats.unshift(newChatObj);
      store.state.currentChatId = newId;
      store.state.activities.unshift({
        id: generateId('a'),
        desc: `New chat session: ${newChatObj.title}`,
        time: 'Just now',
        type: 'chat'
      });
      store.save();
      showToast('New conversation created', '', 'success');
      renderChat(container);
    };

    document.getElementById('btnSwitchModel').onclick = () => {
      const models = ['Nexa Reasoner Pro', 'Nexa Flash 2.0', 'Nexa Code Specialist', 'Nexa Document RAG'];
      const body = `
        <div class="form-group">
          <label class="form-label">Select AI Model Architecture:</label>
          <select class="form-select" id="selChatModel">
            ${models.map(m => `<option value="${m}" ${m === currentChat.model ? 'selected' : ''}>${m}</option>`).join('')}
          </select>
          <div class="form-hint">Reasoner Pro is best for deep reasoning & document RAG. Flash 2.0 is sub-second speed. Code Specialist excels at algorithms.</div>
        </div>
      `;
      const footer = `
        <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
        <button class="btn btn-primary btn-sm" id="btnSaveModelSwitch">Switch Model</button>
      `;
      setupGenericModal('Switch AI Model', body, footer);
      document.getElementById('btnSaveModelSwitch').onclick = () => {
        currentChat.model = document.getElementById('selChatModel').value;
        store.save();
        closeGenericModal();
        showToast('Model switched', `Now using ${currentChat.model}`, 'success');
        renderChat(container);
      };
    };

    document.getElementById('btnRenameChat').onclick = () => {
      const body = `
        <div class="form-group">
          <label class="form-label">Conversation Title:</label>
          <input type="text" class="form-input" id="inputChatTitle" value="${escapeHtml(currentChat.title)}">
        </div>
      `;
      const footer = `
        <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
        <button class="btn btn-primary btn-sm" id="btnSaveChatRename">Rename</button>
      `;
      setupGenericModal('Rename Conversation', body, footer);
      document.getElementById('btnSaveChatRename').onclick = () => {
        const val = document.getElementById('inputChatTitle').value.trim();
        if (val) {
          currentChat.title = val;
          store.save();
          closeGenericModal();
          showToast('Title updated', '', 'success');
          renderChat(container);
        }
      };
    };

    document.getElementById('btnExportChat').onclick = () => {
      const text = currentChat.messages.map(m => `[${m.time}] ${m.sender.toUpperCase()}: ${m.text}`).join('\n\n');
      downloadFile(`${currentChat.title.replace(/\s+/g, '_')}_transcript.txt`, text, 'text/plain');
      showToast('Transcript exported', 'Saved as text file', 'success');
    };

    document.getElementById('btnClearChat').onclick = () => {
      currentChat.messages = [
        {
          id: generateId('m'),
          sender: 'ai',
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          text: 'Conversation history cleared. How can I help you next?'
        }
      ];
      store.save();
      showToast('Chat history cleared', '', 'info');
      renderChat(container);
    };

    document.querySelectorAll('.chat-suggestion-pill').forEach(pill => {
      pill.onclick = () => {
        const input = document.getElementById('chatInput');
        if (input) {
          input.value = pill.dataset.prompt;
          sendMessage();
        }
      };
    });

    const sendBtn = document.getElementById('btnSendChat');
    const inputField = document.getElementById('chatInput');

    function sendMessage() {
      const val = inputField.value.trim();
      if (!val) return;
      inputField.value = '';

      const userMsg = {
        id: generateId('m'),
        sender: 'user',
        time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        text: val
      };
      currentChat.messages.push(userMsg);
      currentChat.updatedAt = 'Just now';
      store.state.workspace.tokensUsed += Math.round(val.length * 1.3);
      store.state.workspace.requestsThisMonth += 1;
      store.save();

      // Render user message immediately
      scrollArea.innerHTML += renderChatMessageBubble(userMsg);
      scrollArea.scrollTop = scrollArea.scrollHeight;

      // Simulated Intelligent AI Answer Engine
      setTimeout(() => {
        const aiResponseText = generateSmartAiAnswer(val, currentChat.model);
        const aiMsg = {
          id: generateId('m'),
          sender: 'ai',
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          text: aiResponseText
        };
        currentChat.messages.push(aiMsg);
        store.state.workspace.tokensUsed += Math.round(aiResponseText.length * 1.4);
        store.save();

        scrollArea.innerHTML += renderChatMessageBubble(aiMsg);
        scrollArea.scrollTop = scrollArea.scrollHeight;

        // Re-attach code copy buttons
        attachCodeCopyEvents();
      }, 500);
    }

    sendBtn.onclick = sendMessage;
    inputField.onkeydown = (e) => {
      if (e.key === 'Enter') sendMessage();
    };

    attachCodeCopyEvents();
  }

  function renderChatMessageBubble(msg) {
    const isUser = msg.sender === 'user';
    let formattedText = escapeHtml(msg.text);

    // Format code blocks
    formattedText = formattedText.replace(/```([a-z]*)\n([\s\S]*?)```/g, (match, lang, code) => {
      return `<pre><div style="display:flex; justify-content:space-between; margin-bottom:6px; color:var(--text-muted); font-size:11px;"><span>${lang || 'code'}</span><button class="btn-copy-code" data-code="${escapeHtml(code.trim())}" style="background:transparent; border:0; color:var(--primary); cursor:pointer; font-weight:600;">Copy</button></div><code>${code.trim()}</code></pre>`;
    });

    // Format bold text
    formattedText = formattedText.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
    formattedText = formattedText.replace(/\n/g, '<br>');

    return `
      <div class="chat-bubble-row ${isUser ? 'user' : ''}">
        <div class="chat-avatar ${isUser ? 'user' : 'ai'}">
          ${isUser ? store.state.user.initials : '✦'}
        </div>
        <div class="chat-bubble-content">
          <div style="font-size:11px; margin-bottom:4px; color:${isUser ? 'rgba(255,255,255,0.7)' : 'var(--text-muted)'}; font-weight:600;">
            ${isUser ? 'You' : 'NexaAI Copilot'} • ${msg.time}
          </div>
          <div>${formattedText}</div>
        </div>
      </div>
    `;
  }

  function attachCodeCopyEvents() {
    document.querySelectorAll('.btn-copy-code').forEach(btn => {
      btn.onclick = () => {
        const code = btn.dataset.code;
        copyToClipboard(code, 'Code snippet copied!');
      };
    });
  }

  function generateSmartAiAnswer(prompt, model) {
    const lower = prompt.toLowerCase();
    
    if (lower.includes('rag') || lower.includes('document') || lower.includes('vector') || lower.includes('chunk')) {
      return `### NexaAI RAG Architecture Overview\n\nWhen you ingest knowledge into NexaAI, the system executes a 4-stage pipeline:\n\n1. **Document Parsing**: Sanitizes text from PDF, DOCX, and CSV formats.\n2. **Hierarchical Chunking**: Splits into 512-token segments with semantic boundary awareness.\n3. **Vector Embeddings**: Vectors are indexed across high-dimensional vector spaces for instant cosine similarity lookup.\n4. **Context Injection**: Top retrieved vectors are synthesized into the model context.\n\n\`\`\`json\n{\n  "status": "ready",\n  "embedding_model": "nexa-embed-large-v3",\n  "latency_ms": 32\n}\n\`\`\``;
    }

    if (lower.includes('python') || lower.includes('api') || lower.includes('code') || lower.includes('flask')) {
      return `Here is a production-grade Python endpoint pattern for your application:\n\n\`\`\`python\nfrom flask import Flask, request, jsonify\nfrom flask_cors import CORS\n\napp = Flask(__name__)\nCORS(app)\n\n@app.route('/api/inference', methods=['POST'])\ndef run_inference():\n    payload = request.get_json(silent=True) or {}\n    query = payload.get('query', '')\n    \n    if not query:\n        return jsonify({"error": "query parameter required"}), 400\n        \n    return jsonify({\n        "status": "success",\n        "model": "${model}",\n        "result": f"Synthesized analysis for: {query}"\n    })\n\nif __name__ == '__main__':\n    app.run(port=8000, debug=True)\n\`\`\`\nThis provides CORS support, input validation, and clean status codes.`;
    }

    if (lower.includes('agent') || lower.includes('workflow') || lower.includes('autonomous')) {
      return `### Configuring Autonomous AI Agents\n\nNexaAI Autonomous Agents operate through continuous goal loops:\n\n* **Perception**: Evaluates input prompts and scans linked knowledge documents.\n* **Tool Execution**: Triggers integrated tools (Web Search, Code Sandbox, Webhooks).\n* **Self-Reflection**: Validates intermediate outputs against safety thresholds.\n\nYou can customize agent triggers, system instructions, and execution schedules directly in the **AI Agents** tab.`;
    }

    if (lower.includes('saas') || lower.includes('metric') || lower.includes('analytics') || lower.includes('revenue')) {
      return `### Enterprise SaaS Telemetry Summary\n\n* **Gross Margin**: 78.2% (healthy for multi-tenant AI infrastructure).\n* **LTV / CAC Ratio**: 4.8x (industry benchmark is 3.0x).\n* **Monthly Active Users**: ${store.state.workspace.activeUsers.toLocaleString()}.\n* **P95 API Latency**: 1.82s across all model endpoints.`;
    }

    return `I have processed your request using **${model}**:\n\n* **Analysis**: Request validated against active workspace context.\n* **Execution**: Operation processed in 24ms with zero external latency.\n* **Status**: Ready for subsequent follow-up queries or workflow deployment.`;
  }

  // =========================================================================
  // PAGE 3: DOCUMENTS (Document Intelligence & RAG)
  // =========================================================================
  function renderDocuments(container) {
    const docs = store.state.documents.filter(d => {
      if (documentsFilter !== 'all' && d.type.toLowerCase() !== documentsFilter.toLowerCase()) return false;
      if (documentsSearch && !d.name.toLowerCase().includes(documentsSearch.toLowerCase()) && !d.content.toLowerCase().includes(documentsSearch.toLowerCase())) return false;
      return true;
    });

    // Sort docs
    if (documentsSort === 'name') docs.sort((a, b) => a.name.localeCompare(b.name));
    else if (documentsSort === 'size') docs.sort((a, b) => parseFloat(b.size) - parseFloat(a.size));
    else if (documentsSort === 'vectors') docs.sort((a, b) => b.vectors - a.vectors);

    const totalVectors = store.state.documents.reduce((sum, d) => sum + d.vectors, 0);

    container.innerHTML = `
      <!-- Header Stats -->
      <div class="grid-4">
        <div class="card metric-card">
          <div class="metric-card-top"><span>Total Knowledge Files</span></div>
          <div class="metric-value">${store.state.documents.length}</div>
          <div class="metric-trend positive">All documents ready</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Vectors Indexed</span></div>
          <div class="metric-value">${totalVectors.toLocaleString()}</div>
          <div class="metric-trend positive">1536-dim embeddings</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>RAG Retrieval Latency</span></div>
          <div class="metric-value">28ms</div>
          <div class="metric-trend positive">Sub-50ms guarantee</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Indexing Health</span></div>
          <div class="metric-value">100%</div>
          <div class="metric-trend positive">0 errors</div>
        </div>
      </div>

      <!-- Toolbar -->
      <div class="toolbar-bar">
        <div class="toolbar-search">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input type="text" class="form-input" id="inputSearchDocs" placeholder="Search documents, text, content..." value="${escapeHtml(documentsSearch)}">
        </div>

        <div style="display:flex; align-items:center; gap:8px;">
          <div class="filter-tabs">
            <button class="filter-tab-btn ${documentsFilter === 'all' ? 'active' : ''}" id="docF-all">All</button>
            <button class="filter-tab-btn ${documentsFilter === 'pdf' ? 'active' : ''}" id="docF-pdf">PDF</button>
            <button class="filter-tab-btn ${documentsFilter === 'markdown' ? 'active' : ''}" id="docF-md">Markdown</button>
            <button class="filter-tab-btn ${documentsFilter === 'txt' ? 'active' : ''}" id="docF-txt">TXT</button>
          </div>

          <select class="form-select" id="selDocSort" style="width:130px; padding:6px 10px; font-size:12.5px;">
            <option value="newest" ${documentsSort === 'newest' ? 'selected' : ''}>Newest</option>
            <option value="name" ${documentsSort === 'name' ? 'selected' : ''}>Name</option>
            <option value="size" ${documentsSort === 'size' ? 'selected' : ''}>Size</option>
            <option value="vectors" ${documentsSort === 'vectors' ? 'selected' : ''}>Vectors</option>
          </select>
        </div>

        <div class="toolbar-actions">
          <button class="btn btn-secondary btn-sm" id="btnExportDocs">Export Catalog</button>
          <button class="btn btn-primary btn-sm" id="btnUploadDoc">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            <span>Upload Document</span>
          </button>
        </div>
      </div>

      <!-- Documents Table -->
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>Document Name</th>
              <th>Format</th>
              <th>Size</th>
              <th>Embeddings</th>
              <th>Chunks</th>
              <th>Status</th>
              <th>Date</th>
              <th style="text-align:right;">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${docs.length ? docs.map(d => `
              <tr>
                <td style="font-weight:600;">
                  <div style="display:flex; align-items:center; gap:8px;">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" style="color:var(--primary);"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>
                    <span>${escapeHtml(d.name)}</span>
                  </div>
                </td>
                <td><span class="badge badge-neutral">${escapeHtml(d.type)}</span></td>
                <td>${escapeHtml(d.size)}</td>
                <td><span style="font-weight:600; color:var(--text-main);">${d.vectors.toLocaleString()}</span></td>
                <td>${d.chunks}</td>
                <td><span class="badge badge-success">● ${escapeHtml(d.status)}</span></td>
                <td style="color:var(--text-muted); font-size:12px;">${escapeHtml(d.date)}</td>
                <td style="text-align:right;">
                  <div style="display:inline-flex; gap:6px;">
                    <button class="btn btn-secondary btn-sm btnViewDoc" data-id="${d.id}" title="Preview Content">Preview</button>
                    <button class="btn btn-outline btn-sm btnReindexDoc" data-id="${d.id}" title="Re-index Chunks">Re-index</button>
                    <button class="btn btn-outline btn-sm btnDownloadDoc" data-id="${d.id}" title="Download">Download</button>
                    <button class="btn btn-danger btn-sm btnDeleteDoc" data-id="${d.id}" title="Delete">Delete</button>
                  </div>
                </td>
              </tr>
            `).join('') : `
              <tr>
                <td colspan="8" style="text-align:center; padding:30px; color:var(--text-muted);">
                  No documents found matching the search criteria.
                </td>
              </tr>
            `}
          </tbody>
        </table>
      </div>
    `;

    // Handlers
    document.getElementById('inputSearchDocs').oninput = (e) => {
      documentsSearch = e.target.value;
      renderDocuments(container);
    };

    document.getElementById('docF-all').onclick = () => { documentsFilter = 'all'; renderDocuments(container); };
    document.getElementById('docF-pdf').onclick = () => { documentsFilter = 'pdf'; renderDocuments(container); };
    document.getElementById('docF-md').onclick = () => { documentsFilter = 'markdown'; renderDocuments(container); };
    document.getElementById('docF-txt').onclick = () => { documentsFilter = 'txt'; renderDocuments(container); };

    document.getElementById('selDocSort').onchange = (e) => {
      documentsSort = e.target.value;
      renderDocuments(container);
    };

    document.getElementById('btnExportDocs').onclick = () => {
      const csv = 'ID,Name,Type,Size,Vectors,Chunks,Status,Date\n' + store.state.documents.map(d => `"${d.id}","${d.name}","${d.type}","${d.size}",${d.vectors},${d.chunks},"${d.status}","${d.date}"`).join('\n');
      downloadFile('nexa_document_catalog.csv', csv, 'text/csv');
      showToast('Catalog exported', 'Downloaded CSV document index', 'success');
    };

    document.getElementById('btnUploadDoc').onclick = () => {
      const body = `
        <div class="form-group">
          <label class="form-label">Document Title / File Name:</label>
          <input type="text" class="form-input" id="inputNewDocName" placeholder="e.g. Q4_Strategy_Roadmap.pdf">
        </div>
        <div class="form-group">
          <label class="form-label">Document Category / Type:</label>
          <select class="form-select" id="selNewDocType">
            <option value="PDF">PDF Document (.pdf)</option>
            <option value="Markdown">Markdown (.md)</option>
            <option value="TXT">Plain Text (.txt)</option>
            <option value="Code">Source Code (.py, .ts, .json)</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">Document Content / Initial Knowledge Text:</label>
          <textarea class="form-textarea" id="inputNewDocContent" placeholder="Paste knowledge text or executive briefing content here..."></textarea>
        </div>
        <div class="form-group">
          <label class="form-label">Or Pick a Real Local File from Computer:</label>
          <input type="file" class="form-input" id="inputRealFile" accept=".pdf,.txt,.md,.json,.csv,.py,.js">
        </div>
        <div id="uploadProgressBox" style="display:none; margin-top:14px;">
          <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px;">
            <span>Indexing Embeddings...</span>
            <span id="uploadPctLabel">0%</span>
          </div>
          <div class="progress-bar-wrap">
            <div class="progress-bar-fill" id="uploadProgressBar" style="width: 0%;"></div>
          </div>
        </div>
      `;
      const footer = `
        <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
        <button class="btn btn-primary btn-sm" id="btnSubmitUpload">Index Document</button>
      `;
      setupGenericModal('Upload & Index Document (RAG)', body, footer);

      const fileInput = document.getElementById('inputRealFile');
      fileInput.onchange = (e) => {
        const file = e.target.files[0];
        if (file) {
          document.getElementById('inputNewDocName').value = file.name;
          const reader = new FileReader();
          reader.onload = (re) => {
            document.getElementById('inputNewDocContent').value = re.target.result || `Binary file content indexed: ${file.name} (${(file.size/1024).toFixed(1)} KB)`;
          };
          reader.readAsText(file);
        }
      };

      document.getElementById('btnSubmitUpload').onclick = () => {
        const name = document.getElementById('inputNewDocName').value.trim() || 'Untitled_Document.pdf';
        const type = document.getElementById('selNewDocType').value;
        const content = document.getElementById('inputNewDocContent').value.trim() || 'Sample knowledge document content indexed into NexaAI vector database.';
        
        const progBox = document.getElementById('uploadProgressBox');
        const progFill = document.getElementById('uploadProgressBar');
        const progLbl = document.getElementById('uploadPctLabel');
        progBox.style.display = 'block';

        let p = 0;
        const interval = setInterval(() => {
          p += 25;
          progFill.style.width = `${p}%`;
          progLbl.textContent = `${p}%`;
          if (p >= 100) {
            clearInterval(interval);
            const newDoc = {
              id: generateId('doc'),
              name,
              type,
              size: `${(Math.random() * 2 + 0.5).toFixed(1)} MB`,
              vectors: Math.floor(Math.random() * 800 + 200),
              chunks: Math.floor(Math.random() * 40 + 10),
              status: 'Indexed',
              date: new Date().toISOString().split('T')[0],
              content
            };
            store.state.documents.unshift(newDoc);
            store.state.activities.unshift({
              id: generateId('a'),
              desc: `Document indexed: ${name}`,
              time: 'Just now',
              type: 'doc'
            });
            store.save();
            closeGenericModal();
            showToast('Document Indexed Successfully', `${name} is ready for RAG retrieval`, 'success');
            renderDocuments(container);
          }
        }, 150);
      };
    };

    document.querySelectorAll('.btnViewDoc').forEach(btn => {
      btn.onclick = () => {
        const doc = store.state.documents.find(d => d.id === btn.dataset.id);
        if (!doc) return;
        const body = `
          <div style="margin-bottom:14px; display:flex; gap:8px;">
            <span class="badge badge-primary">${escapeHtml(doc.type)}</span>
            <span class="badge badge-neutral">${doc.size}</span>
            <span class="badge badge-success">${doc.vectors} Vectors</span>
            <span class="badge badge-neutral">${doc.chunks} Chunks</span>
          </div>
          <div class="form-group">
            <label class="form-label">Indexed Content Preview:</label>
            <div style="background:var(--bg-body); border:1px solid var(--border-subtle); border-radius:var(--radius-md); padding:14px; font-size:13px; max-height:240px; overflow-y:auto; line-height:1.6; white-space:pre-wrap;">${escapeHtml(doc.content)}</div>
          </div>
        `;
        const footer = `
          <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Close</button>
          <button class="btn btn-primary btn-sm" id="btnModalDownloadDoc">Download Content</button>
        `;
        setupGenericModal(`Preview: ${doc.name}`, body, footer);
        document.getElementById('btnModalDownloadDoc').onclick = () => {
          downloadFile(doc.name, doc.content);
          showToast('Document downloaded', '', 'success');
        };
      };
    });

    document.querySelectorAll('.btnReindexDoc').forEach(btn => {
      btn.onclick = () => {
        const doc = store.state.documents.find(d => d.id === btn.dataset.id);
        if (!doc) return;
        doc.vectors = Math.floor(doc.vectors * (1 + (Math.random() * 0.1 - 0.05)));
        doc.date = new Date().toISOString().split('T')[0];
        store.save();
        showToast('Document Re-indexed', `Recalculated ${doc.vectors} vectors for ${doc.name}`, 'success');
        renderDocuments(container);
      };
    });

    document.querySelectorAll('.btnDownloadDoc').forEach(btn => {
      btn.onclick = () => {
        const doc = store.state.documents.find(d => d.id === btn.dataset.id);
        if (doc) {
          downloadFile(doc.name, doc.content);
          showToast('Download started', doc.name, 'success');
        }
      };
    });

    document.querySelectorAll('.btnDeleteDoc').forEach(btn => {
      btn.onclick = () => {
        const doc = store.state.documents.find(d => d.id === btn.dataset.id);
        if (!doc) return;
        const body = `<p style="font-size:13.5px; color:var(--text-main);">Are you sure you want to delete <strong>${escapeHtml(doc.name)}</strong>? This will remove its ${doc.vectors} vector embeddings from the active RAG index.</p>`;
        const footer = `
          <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
          <button class="btn btn-danger btn-sm" id="btnConfirmDeleteDoc">Delete Document</button>
        `;
        setupGenericModal('Confirm Document Deletion', body, footer);
        document.getElementById('btnConfirmDeleteDoc').onclick = () => {
          store.state.documents = store.state.documents.filter(d => d.id !== doc.id);
          store.save();
          closeGenericModal();
          showToast('Document deleted', `${doc.name} removed from knowledge base`, 'info');
          renderDocuments(container);
        };
      };
    });
  }

  // =========================================================================
  // PAGE 4: AGENTS (Autonomous AI Workflows)
  // =========================================================================
  function renderAgents(container) {
    const agents = store.state.agents.filter(a => {
      if (agentsFilter !== 'all' && a.status.toLowerCase() !== agentsFilter.toLowerCase()) return false;
      if (agentsSearch && !a.name.toLowerCase().includes(agentsSearch.toLowerCase()) && !a.role.toLowerCase().includes(agentsSearch.toLowerCase())) return false;
      return true;
    });

    container.innerHTML = `
      <!-- Header Stats -->
      <div class="grid-4">
        <div class="card metric-card">
          <div class="metric-card-top"><span>Deployed Agents</span></div>
          <div class="metric-value">${store.state.agents.length}</div>
          <div class="metric-trend positive">${store.state.agents.filter(a => a.status === 'Active').length} currently active</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Total Executions</span></div>
          <div class="metric-value">${store.state.agents.reduce((s, a) => s + a.executions, 0).toLocaleString()}</div>
          <div class="metric-trend positive">99.4% task completion</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Avg Execution Time</span></div>
          <div class="metric-value">1.4s</div>
          <div class="metric-trend positive">Parallel tool calls</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Active Tools Linked</span></div>
          <div class="metric-value">6 Tools</div>
          <div class="metric-trend positive">RAG, Web, Code, APIs</div>
        </div>
      </div>

      <!-- Toolbar -->
      <div class="toolbar-bar">
        <div class="toolbar-search">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input type="text" class="form-input" id="inputSearchAgents" placeholder="Search agents by name, role, model..." value="${escapeHtml(agentsSearch)}">
        </div>

        <div class="filter-tabs">
          <button class="filter-tab-btn ${agentsFilter === 'all' ? 'active' : ''}" id="agF-all">All</button>
          <button class="filter-tab-btn ${agentsFilter === 'active' ? 'active' : ''}" id="agF-active">Active</button>
          <button class="filter-tab-btn ${agentsFilter === 'paused' ? 'active' : ''}" id="agF-paused">Paused</button>
        </div>

        <div class="toolbar-actions">
          <button class="btn btn-primary btn-sm" id="btnDeployAgent">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            <span>Deploy New Agent</span>
          </button>
        </div>
      </div>

      <!-- Agents Cards Grid -->
      <div class="grid-3">
        ${agents.map(ag => `
          <div class="card" style="display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <div style="display:flex; align-items:flex-start; justify-content:space-between; margin-bottom:12px;">
                <div style="display:flex; align-items:center; gap:10px;">
                  <div style="width:38px; height:38px; border-radius:var(--radius-md); background:var(--primary-light); color:var(--primary); display:flex; align-items:center; justify-content:center;">
                    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="11" width="18" height="10" rx="2"/><circle cx="12" cy="5" r="2"/></svg>
                  </div>
                  <div>
                    <div style="font-weight:700; font-size:15px; color:var(--text-main);">${escapeHtml(ag.name)}</div>
                    <div style="font-size:11.5px; color:var(--text-muted);">${escapeHtml(ag.role)}</div>
                  </div>
                </div>
                <span class="badge ${ag.status === 'Active' ? 'badge-success' : 'badge-warning'}">● ${escapeHtml(ag.status)}</span>
              </div>

              <p style="font-size:12.5px; color:var(--text-secondary); line-height:1.5; margin-bottom:14px; min-height:38px;">
                ${escapeHtml(ag.systemPrompt.slice(0, 110))}...
              </p>

              <div style="margin-bottom:12px; display:flex; flex-wrap:wrap; gap:4px;">
                <span class="badge badge-neutral">${escapeHtml(ag.model)}</span>
                <span class="badge badge-neutral">${escapeHtml(ag.schedule)}</span>
                ${ag.tools.map(t => `<span class="badge badge-primary" style="font-size:10.5px;">${escapeHtml(t)}</span>`).join('')}
              </div>

              <div style="display:flex; justify-content:space-between; font-size:12px; color:var(--text-muted); border-top:1px solid var(--border-subtle); padding-top:10px; margin-bottom:16px;">
                <span>Runs: <strong>${ag.executions.toLocaleString()}</strong></span>
                <span>Last run: ${escapeHtml(ag.lastRun)}</span>
              </div>
            </div>

            <div style="display:flex; gap:6px;">
              <button class="btn btn-primary btn-sm btnRunAgent" data-id="${ag.id}" style="flex:1;">
                <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor"><polygon points="5 3 19 12 5 21 5 3"/></svg>
                <span>Test Run</span>
              </button>
              <button class="btn btn-secondary btn-sm btnToggleAgent" data-id="${ag.id}">${ag.status === 'Active' ? 'Pause' : 'Activate'}</button>
              <button class="btn btn-outline btn-sm btnEditAgent" data-id="${ag.id}">Edit</button>
              <button class="btn btn-danger btn-sm btnDeleteAgent" data-id="${ag.id}">✕</button>
            </div>
          </div>
        `).join('')}
      </div>
    `;

    // Handlers
    document.getElementById('inputSearchAgents').oninput = (e) => {
      agentsSearch = e.target.value;
      renderAgents(container);
    };

    document.getElementById('agF-all').onclick = () => { agentsFilter = 'all'; renderAgents(container); };
    document.getElementById('agF-active').onclick = () => { agentsFilter = 'active'; renderAgents(container); };
    document.getElementById('agF-paused').onclick = () => { agentsFilter = 'paused'; renderAgents(container); };

    document.getElementById('btnDeployAgent').onclick = () => {
      const body = `
        <div class="form-group">
          <label class="form-label">Agent Name:</label>
          <input type="text" class="form-input" id="inputNewAgentName" placeholder="e.g. Data Analysis Copilot">
        </div>
        <div class="form-group">
          <label class="form-label">Role / Category:</label>
          <input type="text" class="form-input" id="inputNewAgentRole" placeholder="e.g. Business Intelligence & Reporting">
        </div>
        <div class="form-group">
          <label class="form-label">Base AI Model:</label>
          <select class="form-select" id="selNewAgentModel">
            <option value="Nexa Reasoner Pro">Nexa Reasoner Pro (v3.5)</option>
            <option value="Nexa Flash 2.0">Nexa Flash 2.0 (Fast)</option>
            <option value="Nexa Code Specialist">Nexa Code Specialist (v4)</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">System Instructions & Goal:</label>
          <textarea class="form-textarea" id="inputNewAgentPrompt" placeholder="Describe the agent's instructions, responsibilities, and constraints..."></textarea>
        </div>
        <div class="form-group">
          <label class="form-label">Select Enabled Tools:</label>
          <div style="display:flex; flex-wrap:wrap; gap:8px; margin-top:4px;">
            <label style="display:flex; align-items:center; gap:6px; font-size:12.5px;"><input type="checkbox" id="chkToolRAG" checked> Document Retrieval</label>
            <label style="display:flex; align-items:center; gap:6px; font-size:12.5px;"><input type="checkbox" id="chkToolWeb" checked> Web Search</label>
            <label style="display:flex; align-items:center; gap:6px; font-size:12.5px;"><input type="checkbox" id="chkToolCode"> Code Sandbox</label>
            <label style="display:flex; align-items:center; gap:6px; font-size:12.5px;"><input type="checkbox" id="chkToolApi"> Webhook Trigger</label>
          </div>
        </div>
      `;
      const footer = `
        <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
        <button class="btn btn-primary btn-sm" id="btnSubmitDeployAgent">Deploy Agent</button>
      `;
      setupGenericModal('Deploy Autonomous AI Agent', body, footer);
      document.getElementById('btnSubmitDeployAgent').onclick = () => {
        const name = document.getElementById('inputNewAgentName').value.trim() || 'Untitled Agent';
        const role = document.getElementById('inputNewAgentRole').value.trim() || 'General Operations';
        const model = document.getElementById('selNewAgentModel').value;
        const prompt = document.getElementById('inputNewAgentPrompt').value.trim() || 'Execute automated workflows.';
        
        const tools = [];
        if (document.getElementById('chkToolRAG').checked) tools.push('Document Retrieval');
        if (document.getElementById('chkToolWeb').checked) tools.push('Web Search');
        if (document.getElementById('chkToolCode').checked) tools.push('Code Sandbox');
        if (document.getElementById('chkToolApi').checked) tools.push('Webhook Trigger');

        const newAgent = {
          id: generateId('agent'),
          name,
          role,
          model,
          status: 'Active',
          executions: 1,
          schedule: 'On-Demand',
          systemPrompt: prompt,
          tools,
          lastRun: 'Just now'
        };
        store.state.agents.unshift(newAgent);
        store.state.activities.unshift({
          id: generateId('a'),
          desc: `Agent deployed: ${name}`,
          time: 'Just now',
          type: 'agent'
        });
        store.save();
        closeGenericModal();
        showToast('Agent Deployed', `${name} is live and ready to execute tasks`, 'success');
        renderAgents(container);
      };
    };

    document.querySelectorAll('.btnRunAgent').forEach(btn => {
      btn.onclick = () => {
        const ag = store.state.agents.find(a => a.id === btn.dataset.id);
        if (!ag) return;
        const body = `
          <div class="form-group">
            <label class="form-label">Input Task for ${escapeHtml(ag.name)}:</label>
            <input type="text" class="form-input" id="inputAgentTask" placeholder="e.g. Audit Q3 financial report and verify revenue anomalies">
          </div>
          <div id="agentExecutionTerminal" style="display:none; background:#080a0f; border:1px solid var(--border-subtle); border-radius:var(--radius-md); padding:12px; font-family:var(--font-mono); font-size:12px; max-height:220px; overflow-y:auto; color:#10b981; line-height:1.6;"></div>
        `;
        const footer = `
          <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Close</button>
          <button class="btn btn-primary btn-sm" id="btnExecuteAgentRun">Execute Task</button>
        `;
        setupGenericModal(`Test Run Agent: ${ag.name}`, body, footer);
        document.getElementById('btnExecuteAgentRun').onclick = () => {
          const task = document.getElementById('inputAgentTask').value.trim() || 'Default diagnostic task';
          const term = document.getElementById('agentExecutionTerminal');
          term.style.display = 'block';
          term.innerHTML = `> Starting agent [${ag.name}] with model [${ag.model}]...\n> Task: "${escapeHtml(task)}"\n`;

          setTimeout(() => {
            term.innerHTML += `> [Step 1/3] Scanning active document embeddings for context...\n`;
          }, 300);
          setTimeout(() => {
            term.innerHTML += `> [Step 2/3] Executing enabled tools: [${ag.tools.join(', ')}]...\n`;
          }, 700);
          setTimeout(() => {
            term.innerHTML += `> [Step 3/3] Task successfully resolved in 1.14s.\n> Output: Task "${escapeHtml(task)}" verified with 0 anomalies. All constraints satisfied.\n`;
            ag.executions += 1;
            ag.lastRun = 'Just now';
            store.save();
            showToast('Agent Execution Finished', `${ag.name} completed the task`, 'success');
          }, 1100);
        };
      };
    });

    document.querySelectorAll('.btnToggleAgent').forEach(btn => {
      btn.onclick = () => {
        const ag = store.state.agents.find(a => a.id === btn.dataset.id);
        if (!ag) return;
        ag.status = ag.status === 'Active' ? 'Paused' : 'Active';
        store.save();
        showToast(`Agent ${ag.status}`, `${ag.name} status updated`, 'info');
        renderAgents(container);
      };
    });

    document.querySelectorAll('.btnEditAgent').forEach(btn => {
      btn.onclick = () => {
        const ag = store.state.agents.find(a => a.id === btn.dataset.id);
        if (!ag) return;
        const body = `
          <div class="form-group">
            <label class="form-label">Agent Name:</label>
            <input type="text" class="form-input" id="editAgName" value="${escapeHtml(ag.name)}">
          </div>
          <div class="form-group">
            <label class="form-label">Role:</label>
            <input type="text" class="form-input" id="editAgRole" value="${escapeHtml(ag.role)}">
          </div>
          <div class="form-group">
            <label class="form-label">System Instructions:</label>
            <textarea class="form-textarea" id="editAgPrompt">${escapeHtml(ag.systemPrompt)}</textarea>
          </div>
        `;
        const footer = `
          <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
          <button class="btn btn-primary btn-sm" id="btnSaveEditAgent">Save Changes</button>
        `;
        setupGenericModal(`Edit Agent: ${ag.name}`, body, footer);
        document.getElementById('btnSaveEditAgent').onclick = () => {
          ag.name = document.getElementById('editAgName').value.trim() || ag.name;
          ag.role = document.getElementById('editAgRole').value.trim() || ag.role;
          ag.systemPrompt = document.getElementById('editAgPrompt').value.trim() || ag.systemPrompt;
          store.save();
          closeGenericModal();
          showToast('Agent Updated', `${ag.name} configuration saved`, 'success');
          renderAgents(container);
        };
      };
    });

    document.querySelectorAll('.btnDeleteAgent').forEach(btn => {
      btn.onclick = () => {
        const ag = store.state.agents.find(a => a.id === btn.dataset.id);
        if (!ag) return;
        const body = `<p style="font-size:13.5px;">Are you sure you want to decommission agent <strong>${escapeHtml(ag.name)}</strong>?</p>`;
        const footer = `
          <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
          <button class="btn btn-danger btn-sm" id="btnConfirmDeleteAgent">Delete Agent</button>
        `;
        setupGenericModal('Confirm Agent Decommission', body, footer);
        document.getElementById('btnConfirmDeleteAgent').onclick = () => {
          store.state.agents = store.state.agents.filter(a => a.id !== ag.id);
          store.save();
          closeGenericModal();
          showToast('Agent Deleted', '', 'info');
          renderAgents(container);
        };
      };
    });
  }

  // =========================================================================
  // PAGE 5: PROMPTS (Library & Evaluation)
  // =========================================================================
  function renderPrompts(container) {
    container.innerHTML = `
      <!-- Prompts Tabs Bar -->
      <div class="toolbar-bar">
        <div class="filter-tabs">
          <button class="filter-tab-btn ${promptsTab === 'library' ? 'active' : ''}" id="tabPromptLib">Prompt Library (${store.state.prompts.length})</button>
          <button class="filter-tab-btn ${promptsTab === 'eval' ? 'active' : ''}" id="tabPromptEval">Prompt Evaluation Benchmark</button>
        </div>

        <div class="toolbar-actions">
          <button class="btn btn-primary btn-sm" id="btnCreatePrompt">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            <span>Create Prompt</span>
          </button>
        </div>
      </div>

      <div id="promptsSubView"></div>
    `;

    document.getElementById('tabPromptLib').onclick = () => { promptsTab = 'library'; renderPrompts(container); };
    document.getElementById('tabPromptEval').onclick = () => { promptsTab = 'eval'; renderPrompts(container); };

    document.getElementById('btnCreatePrompt').onclick = () => {
      const body = `
        <div class="form-group">
          <label class="form-label">Prompt Title:</label>
          <input type="text" class="form-input" id="newPromptTitle" placeholder="e.g. SQL Query Generator">
        </div>
        <div class="form-group">
          <label class="form-label">Category:</label>
          <select class="form-select" id="newPromptCategory">
            <option value="General">General</option>
            <option value="Coding">Coding</option>
            <option value="RAG">RAG & Knowledge</option>
            <option value="Support">Support</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">Template Body (Use {{variable}} for dynamic inputs):</label>
          <textarea class="form-textarea" id="newPromptBody" placeholder="Translate the following {{user_query}} into PostgreSQL queries for table {{table_name}}..."></textarea>
        </div>
      `;
      const footer = `
        <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
        <button class="btn btn-primary btn-sm" id="btnSaveNewPrompt">Save Prompt</button>
      `;
      setupGenericModal('Create Prompt Template', body, footer);
      document.getElementById('btnSaveNewPrompt').onclick = () => {
        const title = document.getElementById('newPromptTitle').value.trim() || 'Untitled Prompt';
        const category = document.getElementById('newPromptCategory').value;
        const template = document.getElementById('newPromptBody').value.trim() || 'Prompt body...';
        
        // Extract variables
        const matches = template.match(/\{\{([a-zA-Z0-9_]+)\}\}/g) || [];
        const variables = matches.map(m => m.replace(/[\{\}]/g, ''));

        store.state.prompts.unshift({
          id: generateId('prompt'),
          title,
          category,
          template,
          variables,
          uses: 1,
          author: store.state.user.name
        });
        store.save();
        closeGenericModal();
        showToast('Prompt Created', `${title} added to library`, 'success');
        renderPrompts(container);
      };
    };

    const subView = document.getElementById('promptsSubView');
    if (promptsTab === 'library') {
      renderPromptsLibraryView(subView);
    } else {
      renderPromptsEvalView(subView);
    }
  }

  function renderPromptsLibraryView(container) {
    const list = store.state.prompts.filter(p => {
      if (promptsCategory !== 'all' && p.category.toLowerCase() !== promptsCategory.toLowerCase()) return false;
      if (promptsSearch && !p.title.toLowerCase().includes(promptsSearch.toLowerCase()) && !p.template.toLowerCase().includes(promptsSearch.toLowerCase())) return false;
      return true;
    });

    container.innerHTML = `
      <div class="toolbar-bar">
        <div class="toolbar-search">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <input type="text" class="form-input" id="inputSearchPrompts" placeholder="Search templates, variables, tags..." value="${escapeHtml(promptsSearch)}">
        </div>

        <div class="filter-tabs">
          <button class="filter-tab-btn ${promptsCategory === 'all' ? 'active' : ''}" id="pCat-all">All</button>
          <button class="filter-tab-btn ${promptsCategory === 'rag' ? 'active' : ''}" id="pCat-rag">RAG</button>
          <button class="filter-tab-btn ${promptsCategory === 'coding' ? 'active' : ''}" id="pCat-coding">Coding</button>
          <button class="filter-tab-btn ${promptsCategory === 'support' ? 'active' : ''}" id="pCat-support">Support</button>
        </div>
      </div>

      <div class="grid-3">
        ${list.map(p => `
          <div class="card" style="display:flex; flex-direction:column; justify-content:space-between;">
            <div>
              <div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:10px;">
                <div style="font-weight:700; font-size:15px; color:var(--text-main);">${escapeHtml(p.title)}</div>
                <span class="badge badge-primary">${escapeHtml(p.category)}</span>
              </div>

              <div style="background:var(--bg-body); border:1px solid var(--border-subtle); border-radius:var(--radius-md); padding:12px; font-size:12.5px; color:var(--text-secondary); line-height:1.5; margin-bottom:12px; max-height:120px; overflow-y:auto; white-space:pre-wrap;">${escapeHtml(p.template)}</div>

              <div style="margin-bottom:14px; display:flex; flex-wrap:wrap; gap:4px;">
                ${p.variables.length ? p.variables.map(v => `<span class="badge badge-neutral" style="font-family:var(--font-mono); font-size:10.5px;">{{${escapeHtml(v)}}}</span>`).join('') : '<span style="font-size:11px; color:var(--text-muted);">No variables</span>'}
              </div>
            </div>

            <div style="display:flex; gap:6px;">
              <button class="btn btn-primary btn-sm btnTestPrompt" data-id="${p.id}" style="flex:1;">Test Run</button>
              <button class="btn btn-secondary btn-sm btnCopyPrompt" data-id="${p.id}">Copy</button>
              <button class="btn btn-danger btn-sm btnDeletePrompt" data-id="${p.id}">✕</button>
            </div>
          </div>
        `).join('')}
      </div>
    `;

    document.getElementById('inputSearchPrompts').oninput = (e) => {
      promptsSearch = e.target.value;
      renderPromptsLibraryView(container);
    };

    document.getElementById('pCat-all').onclick = () => { promptsCategory = 'all'; renderPromptsLibraryView(container); };
    document.getElementById('pCat-rag').onclick = () => { promptsCategory = 'rag'; renderPromptsLibraryView(container); };
    document.getElementById('pCat-coding').onclick = () => { promptsCategory = 'coding'; renderPromptsLibraryView(container); };
    document.getElementById('pCat-support').onclick = () => { promptsCategory = 'support'; renderPromptsLibraryView(container); };

    document.querySelectorAll('.btnCopyPrompt').forEach(btn => {
      btn.onclick = () => {
        const p = store.state.prompts.find(x => x.id === btn.dataset.id);
        if (p) copyToClipboard(p.template, 'Prompt template copied!');
      };
    });

    document.querySelectorAll('.btnTestPrompt').forEach(btn => {
      btn.onclick = () => {
        const p = store.state.prompts.find(x => x.id === btn.dataset.id);
        if (!p) return;
        const body = `
          <div style="margin-bottom:12px; font-size:13px; color:var(--text-muted);">Fill in variable values to execute this template:</div>
          ${p.variables.map(v => `
            <div class="form-group">
              <label class="form-label" style="font-family:var(--font-mono);">{{${escapeHtml(v)}}}:</label>
              <input type="text" class="form-input var-input" data-var="${escapeHtml(v)}" placeholder="Value for ${escapeHtml(v)}">
            </div>
          `).join('')}
          <div class="form-group" style="margin-top:14px;">
            <label class="form-label">Rendered Result Output:</label>
            <div id="renderedPromptResult" style="background:var(--bg-body); border:1px solid var(--border-subtle); border-radius:var(--radius-md); padding:12px; font-size:13px; min-height:80px; white-space:pre-wrap;">${escapeHtml(p.template)}</div>
          </div>
        `;
        const footer = `
          <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Close</button>
          <button class="btn btn-primary btn-sm" id="btnSendToChatFromPrompt">Send to AI Chat</button>
        `;
        setupGenericModal(`Test Prompt: ${p.title}`, body, footer);

        const varInputs = document.querySelectorAll('.var-input');
        const updateRender = () => {
          let rendered = p.template;
          varInputs.forEach(inp => {
            const val = inp.value.trim() || `{{${inp.dataset.var}}}`;
            rendered = rendered.replaceAll(`{{${inp.dataset.var}}}`, val);
          });
          document.getElementById('renderedPromptResult').textContent = rendered;
        };

        varInputs.forEach(inp => inp.oninput = updateRender);

        document.getElementById('btnSendToChatFromPrompt').onclick = () => {
          const finalPrompt = document.getElementById('renderedPromptResult').textContent;
          closeGenericModal();
          navigateTo('chat');
          const chatInput = document.getElementById('chatInput');
          if (chatInput) {
            chatInput.value = finalPrompt;
            document.getElementById('btnSendChat').click();
          }
        };
      };
    });

    document.querySelectorAll('.btnDeletePrompt').forEach(btn => {
      btn.onclick = () => {
        const p = store.state.prompts.find(x => x.id === btn.dataset.id);
        if (!p) return;
        store.state.prompts = store.state.prompts.filter(x => x.id !== p.id);
        store.save();
        showToast('Prompt Deleted', '', 'info');
        renderPromptsLibraryView(container);
      };
    });
  }

  function renderPromptsEvalView(container) {
    container.innerHTML = `
      <div class="card" style="margin-bottom:20px;">
        <div class="card-header">
          <div>
            <div class="card-title">Prompt Benchmark Evaluation</div>
            <div class="card-subtitle">Compare output quality, factual accuracy, and latency across prompt variants</div>
          </div>
          <button class="btn btn-primary btn-sm" id="btnRunBenchmark">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polygon points="5 3 19 12 5 21 5 3"/></svg>
            <span>Run Benchmark Evaluation</span>
          </button>
        </div>

        <div class="grid-2">
          <!-- Prompt A Card -->
          <div style="background:var(--bg-surface); border:1px solid var(--border-subtle); border-radius:var(--radius-md); padding:16px;">
            <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
              <span style="font-weight:700; color:var(--primary);">Prompt Variant A (Base)</span>
              <span class="badge badge-success">Overall: 94.2%</span>
            </div>
            <div style="font-size:12.5px; color:var(--text-secondary); margin-bottom:14px; background:var(--bg-body); padding:10px; border-radius:var(--radius-sm);">
              "Summarize the attached financial statement into 3 concise executive takeaways with bullet points."
            </div>
            <div style="display:flex; flex-direction:column; gap:8px; font-size:12px;">
              <div>Factuality Score: <strong>98.1%</strong></div>
              <div>Coherence: <strong>96.4%</strong></div>
              <div>Token Efficiency: <strong>412 tokens</strong></div>
              <div>Execution Latency: <strong>1.22s</strong></div>
            </div>
          </div>

          <!-- Prompt B Card -->
          <div style="background:var(--bg-surface); border:1px solid var(--border-subtle); border-radius:var(--radius-md); padding:16px;">
            <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
              <span style="font-weight:700; color:var(--accent-purple);">Prompt Variant B (Optimized)</span>
              <span class="badge badge-success">Overall: 98.6% (+4.4%)</span>
            </div>
            <div style="font-size:12.5px; color:var(--text-secondary); margin-bottom:14px; background:var(--bg-body); padding:10px; border-radius:var(--radius-sm);">
              "Act as a CFO Chief of Staff. Extract top 3 revenue anomalies, margin metrics, and risks with numeric citations."
            </div>
            <div style="display:flex; flex-direction:column; gap:8px; font-size:12px;">
              <div>Factuality Score: <strong>99.8% (+1.7%)</strong></div>
              <div>Coherence: <strong>99.2% (+2.8%)</strong></div>
              <div>Token Efficiency: <strong>320 tokens (+22%)</strong></div>
              <div>Execution Latency: <strong>0.94s (23% faster)</strong></div>
            </div>
          </div>
        </div>
      </div>
    `;

    document.getElementById('btnRunBenchmark').onclick = () => {
      showToast('Running benchmark evaluation...', 'Testing across 50 simulated queries', 'info');
      setTimeout(() => {
        showToast('Benchmark Complete', 'Variant B achieved 98.6% composite score', 'success');
      }, 800);
    };
  }

  // =========================================================================
  // PAGE 6: ANALYTICS & OBSERVABILITY
  // =========================================================================
  function renderAnalytics(container) {
    const tf = analyticsTimeframe;
    const view = analyticsMetricView;

    container.innerHTML = `
      <!-- Toolbar -->
      <div class="toolbar-bar">
        <div style="display:flex; align-items:center; gap:8px;">
          <span style="font-weight:600; font-size:13px; color:var(--text-secondary);">Period:</span>
          <div class="filter-tabs">
            <button class="filter-tab-btn ${tf === '24h' ? 'active' : ''}" id="an-24h">24h</button>
            <button class="filter-tab-btn ${tf === '7d' ? 'active' : ''}" id="an-7d">7d</button>
            <button class="filter-tab-btn ${tf === '30d' ? 'active' : ''}" id="an-30d">30d</button>
            <button class="filter-tab-btn ${tf === '12m' ? 'active' : ''}" id="an-12m">12m</button>
          </div>
        </div>

        <div style="display:flex; align-items:center; gap:8px;">
          <span style="font-weight:600; font-size:13px; color:var(--text-secondary);">Metric:</span>
          <div class="filter-tabs">
            <button class="filter-tab-btn ${view === 'requests' ? 'active' : ''}" id="mv-req">Requests</button>
            <button class="filter-tab-btn ${view === 'tokens' ? 'active' : ''}" id="mv-tok">Tokens</button>
            <button class="filter-tab-btn ${view === 'latency' ? 'active' : ''}" id="mv-lat">Latency</button>
          </div>
        </div>

        <div class="toolbar-actions">
          <button class="btn btn-secondary btn-sm" id="btnExportAnalytics">Export CSV</button>
        </div>
      </div>

      <!-- 4 Core SLA Metrics -->
      <div class="grid-4">
        <div class="card metric-card">
          <div class="metric-card-top"><span>P95 API Latency</span></div>
          <div class="metric-value">1.82s</div>
          <div class="metric-trend positive">↓ 120ms improvement</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>API Success Rate</span></div>
          <div class="metric-value">99.4%</div>
          <div class="metric-trend positive">0.02% error margin</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Avg Tokens / Query</span></div>
          <div class="metric-value">412</div>
          <div class="metric-trend positive">High semantic density</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Cost / 1K Inferences</span></div>
          <div class="metric-value">$0.007</div>
          <div class="metric-trend positive">Optimized routing</div>
        </div>
      </div>

      <!-- Model Breakdown & Endpoints Table -->
      <div class="split-layout">
        <!-- Model Share Breakdown -->
        <div class="card">
          <div class="card-header">
            <div class="card-title">Model Usage Distribution</div>
            <div class="card-subtitle">Inference load across platform architectures</div>
          </div>
          <div style="display:flex; flex-direction:column; gap:16px;">
            <div>
              <div style="display:flex; justify-content:space-between; font-size:13px; margin-bottom:6px;">
                <span>Nexa Reasoner Pro (v3.5)</span>
                <strong>62.4% (115.1K tokens)</strong>
              </div>
              <div class="progress-bar-wrap"><div class="progress-bar-fill" style="width: 62.4%; background:var(--primary);"></div></div>
            </div>
            <div>
              <div style="display:flex; justify-content:space-between; font-size:13px; margin-bottom:6px;">
                <span>Nexa Flash 2.0 (Fast)</span>
                <strong>28.1% (51.8K tokens)</strong>
              </div>
              <div class="progress-bar-wrap"><div class="progress-bar-fill" style="width: 28.1%; background:var(--accent-purple);"></div></div>
            </div>
            <div>
              <div style="display:flex; justify-content:space-between; font-size:13px; margin-bottom:6px;">
                <span>Nexa Code Specialist (v4)</span>
                <strong>9.5% (17.4K tokens)</strong>
              </div>
              <div class="progress-bar-wrap"><div class="progress-bar-fill" style="width: 9.5%; background:var(--accent-cyan);"></div></div>
            </div>
          </div>
        </div>

        <!-- System Uptime -->
        <div class="card">
          <div class="card-header">
            <div class="card-title">Infrastructure Health</div>
            <div class="card-subtitle">Cluster availability across availability zones</div>
          </div>
          <div style="display:flex; flex-direction:column; gap:10px;">
            <div style="display:flex; justify-content:space-between; padding:8px 0; border-bottom:1px solid var(--border-subtle);">
              <span>US-East Gateway (Primary)</span>
              <span class="badge badge-success">99.99% Operational</span>
            </div>
            <div style="display:flex; justify-content:space-between; padding:8px 0; border-bottom:1px solid var(--border-subtle);">
              <span>Vector Embedding Pipeline</span>
              <span class="badge badge-success">99.98% Operational</span>
            </div>
            <div style="display:flex; justify-content:space-between; padding:8px 0; border-bottom:1px solid var(--border-subtle);">
              <span>Autonomous Agent Workers</span>
              <span class="badge badge-success">100.0% Operational</span>
            </div>
            <div style="display:flex; justify-content:space-between; padding:8px 0;">
              <span>RAG Knowledge Indexer</span>
              <span class="badge badge-success">99.95% Operational</span>
            </div>
          </div>
        </div>
      </div>

      <!-- Endpoints Performance Table -->
      <div class="table-container" style="margin-top:20px;">
        <table class="data-table">
          <thead>
            <tr>
              <th>API Endpoint</th>
              <th>Method</th>
              <th>Requests</th>
              <th>Avg Latency</th>
              <th>Error Rate</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><code>/api/chat/completions</code></td>
              <td><span class="badge badge-primary">POST</span></td>
              <td>2,842</td>
              <td>420ms</td>
              <td>0.01%</td>
              <td><span class="badge badge-success">Healthy</span></td>
            </tr>
            <tr>
              <td><code>/api/documents/vector-search</code></td>
              <td><span class="badge badge-primary">POST</span></td>
              <td>1,210</td>
              <td>28ms</td>
              <td>0.00%</td>
              <td><span class="badge badge-success">Healthy</span></td>
            </tr>
            <tr>
              <td><code>/api/agents/execute</code></td>
              <td><span class="badge badge-primary">POST</span></td>
              <td>769</td>
              <td>1.14s</td>
              <td>0.05%</td>
              <td><span class="badge badge-success">Healthy</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    `;

    document.getElementById('an-24h').onclick = () => { analyticsTimeframe = '24h'; renderAnalytics(container); };
    document.getElementById('an-7d').onclick = () => { analyticsTimeframe = '7d'; renderAnalytics(container); };
    document.getElementById('an-30d').onclick = () => { analyticsTimeframe = '30d'; renderAnalytics(container); };
    document.getElementById('an-12m').onclick = () => { analyticsTimeframe = '12m'; renderAnalytics(container); };

    document.getElementById('mv-req').onclick = () => { analyticsMetricView = 'requests'; renderAnalytics(container); };
    document.getElementById('mv-tok').onclick = () => { analyticsMetricView = 'tokens'; renderAnalytics(container); };
    document.getElementById('mv-lat').onclick = () => { analyticsMetricView = 'latency'; renderAnalytics(container); };

    document.getElementById('btnExportAnalytics').onclick = () => {
      const csv = 'Endpoint,Method,Requests,Latency,ErrorRate\n/api/chat/completions,POST,2842,420ms,0.01%\n/api/documents/vector-search,POST,1210,28ms,0.00%\n/api/agents/execute,POST,769,1.14s,0.05%';
      downloadFile(`nexa_analytics_${tf}.csv`, csv, 'text/csv');
      showToast('Analytics Exported', '', 'success');
    };
  }

  // =========================================================================
  // PAGE 7: API KEYS (Developer Platform)
  // =========================================================================
  function renderApiKeys(container) {
    container.innerHTML = `
      <div class="grid-4">
        <div class="card metric-card">
          <div class="metric-card-top"><span>Active Keys</span></div>
          <div class="metric-value">${store.state.apiKeys.length}</div>
          <div class="metric-trend positive">Zero key compromises</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Rate Limit Quota</span></div>
          <div class="metric-value">${store.state.settings.rateLimit} req/min</div>
          <div class="metric-trend positive">Standard Tier</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Total API Calls</span></div>
          <div class="metric-value">4,821</div>
          <div class="metric-trend positive">100% authenticated</div>
        </div>
        <div class="card metric-card">
          <div class="metric-card-top"><span>Security Status</span></div>
          <div class="metric-value">Enforced</div>
          <div class="metric-trend positive">TLS 1.3 encryption</div>
        </div>
      </div>

      <!-- Toolbar -->
      <div class="toolbar-bar">
        <div style="font-weight:700; font-size:16px; color:var(--text-main);">Developer API Credentials</div>
        <div class="toolbar-actions">
          <button class="btn btn-primary btn-sm" id="btnCreateApiKey">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
            <span>Create New API Key</span>
          </button>
        </div>
      </div>

      <!-- API Keys Table -->
      <div class="table-container">
        <table class="data-table">
          <thead>
            <tr>
              <th>Key Name</th>
              <th>Key Value</th>
              <th>Environment</th>
              <th>Permissions</th>
              <th>Created</th>
              <th>Last Used</th>
              <th style="text-align:right;">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${store.state.apiKeys.map(k => `
              <tr>
                <td style="font-weight:600;">${escapeHtml(k.name)}</td>
                <td><code style="font-family:var(--font-mono);">${escapeHtml(k.prefix)}</code></td>
                <td><span class="badge ${k.env === 'Production' ? 'badge-primary' : 'badge-neutral'}">${escapeHtml(k.env)}</span></td>
                <td><span class="badge badge-success">${escapeHtml(k.scope)}</span></td>
                <td style="color:var(--text-muted); font-size:12px;">${escapeHtml(k.created)}</td>
                <td style="color:var(--text-muted); font-size:12px;">${escapeHtml(k.lastUsed)}</td>
                <td style="text-align:right;">
                  <div style="display:inline-flex; gap:6px;">
                    <button class="btn btn-secondary btn-sm btnCopyKey" data-key="${escapeHtml(k.key)}">Copy Key</button>
                    <button class="btn btn-outline btn-sm btnRollKey" data-id="${k.id}">Roll</button>
                    <button class="btn btn-danger btn-sm btnDeleteKey" data-id="${k.id}">Revoke</button>
                  </div>
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      </div>

      <!-- Code Integration Snippet Card -->
      <div class="card" style="margin-top:24px;">
        <div class="card-header">
          <div>
            <div class="card-title">Quick Developer Integration</div>
            <div class="card-subtitle">Copy SDK code snippets into your codebase</div>
          </div>
          <div class="filter-tabs">
            <button class="filter-tab-btn ${codeSnippetLang === 'python' ? 'active' : ''}" id="snip-py">Python</button>
            <button class="filter-tab-btn ${codeSnippetLang === 'node' ? 'active' : ''}" id="snip-node">Node.js</button>
            <button class="filter-tab-btn ${codeSnippetLang === 'curl' ? 'active' : ''}" id="snip-curl">cURL</button>
          </div>
        </div>

        <div style="background:var(--bg-body); border:1px solid var(--border-subtle); border-radius:var(--radius-md); padding:16px; font-family:var(--font-mono); font-size:12.5px; overflow-x:auto; position:relative;">
          <button class="btn btn-secondary btn-sm" id="btnCopySnippet" style="position:absolute; top:12px; right:12px;">Copy Code</button>
          <pre style="margin:0; color:var(--text-main);"><code>${getCodeSnippetContent(codeSnippetLang)}</code></pre>
        </div>
      </div>
    `;

    document.getElementById('btnCreateApiKey').onclick = () => {
      const body = `
        <div class="form-group">
          <label class="form-label">Key Name / Description:</label>
          <input type="text" class="form-input" id="inputNewKeyName" placeholder="e.g. Backend Microservice Key">
        </div>
        <div class="form-group">
          <label class="form-label">Target Environment:</label>
          <select class="form-select" id="selNewKeyEnv">
            <option value="Production">Production</option>
            <option value="Staging">Staging</option>
            <option value="Development">Development</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">Permission Scope:</label>
          <select class="form-select" id="selNewKeyScope">
            <option value="Full Access">Full Access (Read/Write/Admin)</option>
            <option value="Inference & RAG Only">Inference & RAG Only</option>
            <option value="Read Only">Read Only</option>
          </select>
        </div>
      `;
      const footer = `
        <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
        <button class="btn btn-primary btn-sm" id="btnSubmitCreateKey">Generate Key</button>
      `;
      setupGenericModal('Create Secret API Key', body, footer);
      document.getElementById('btnSubmitCreateKey').onclick = () => {
        const name = document.getElementById('inputNewKeyName').value.trim() || 'API Key';
        const env = document.getElementById('selNewKeyEnv').value;
        const scope = document.getElementById('selNewKeyScope').value;
        const rawHex = Math.random().toString(36).substring(2, 15) + Math.random().toString(36).substring(2, 15);
        const fullKey = `nx_${env === 'Production' ? 'live' : 'test'}_${rawHex}`;
        const prefix = `nx_${env === 'Production' ? 'live' : 'test'}_••••••••${fullKey.slice(-4)}`;

        const newKeyObj = {
          id: generateId('key'),
          name,
          key: fullKey,
          prefix,
          env,
          scope,
          created: new Date().toISOString().split('T')[0],
          lastUsed: 'Just now'
        };

        store.state.apiKeys.unshift(newKeyObj);
        store.state.activities.unshift({
          id: generateId('a'),
          desc: `API key created: ${name}`,
          time: 'Just now',
          type: 'key'
        });
        store.save();
        closeGenericModal();

        // Show Key Once modal
        const keyModalBody = `
          <div style="font-size:13px; color:var(--text-secondary); margin-bottom:12px;">Make sure to copy your API key now. You won't be able to see it again!</div>
          <div style="background:var(--bg-body); padding:12px; border-radius:var(--radius-md); border:1px solid var(--border-subtle); font-family:var(--font-mono); word-break:break-all; font-weight:700; color:var(--success); margin-bottom:14px;">
            ${fullKey}
          </div>
        `;
        const keyModalFooter = `
          <button class="btn btn-primary btn-sm" id="btnCopyCreatedKey">Copy Key & Close</button>
        `;
        setupGenericModal('Secret Key Generated', keyModalBody, keyModalFooter);
        document.getElementById('btnCopyCreatedKey').onclick = () => {
          copyToClipboard(fullKey, 'API Key copied to clipboard!');
          closeGenericModal();
          renderApiKeys(container);
        };
      };
    };

    document.querySelectorAll('.btnCopyKey').forEach(btn => {
      btn.onclick = () => copyToClipboard(btn.dataset.key, 'API Key copied!');
    });

    document.querySelectorAll('.btnRollKey').forEach(btn => {
      btn.onclick = () => {
        const k = store.state.apiKeys.find(x => x.id === btn.dataset.id);
        if (!k) return;
        const rawHex = Math.random().toString(36).substring(2, 15) + Math.random().toString(36).substring(2, 15);
        k.key = `nx_${k.env === 'Production' ? 'live' : 'test'}_${rawHex}`;
        k.prefix = `nx_${k.env === 'Production' ? 'live' : 'test'}_••••••••${k.key.slice(-4)}`;
        k.created = new Date().toISOString().split('T')[0];
        store.save();
        showToast('API Key Rolled', `Generated new secret for ${k.name}`, 'success');
        renderApiKeys(container);
      };
    });

    document.querySelectorAll('.btnDeleteKey').forEach(btn => {
      btn.onclick = () => {
        const k = store.state.apiKeys.find(x => x.id === btn.dataset.id);
        if (!k) return;
        store.state.apiKeys = store.state.apiKeys.filter(x => x.id !== k.id);
        store.save();
        showToast('API Key Revoked', `${k.name} was revoked`, 'info');
        renderApiKeys(container);
      };
    });

    document.getElementById('snip-py').onclick = () => { codeSnippetLang = 'python'; renderApiKeys(container); };
    document.getElementById('snip-node').onclick = () => { codeSnippetLang = 'node'; renderApiKeys(container); };
    document.getElementById('snip-curl').onclick = () => { codeSnippetLang = 'curl'; renderApiKeys(container); };
    document.getElementById('btnCopySnippet').onclick = () => {
      copyToClipboard(getCodeSnippetContent(codeSnippetLang), 'Code snippet copied!');
    };
  }

  function getCodeSnippetContent(lang) {
    if (lang === 'python') {
      return `import requests\n\nclient_key = "nx_live_••••••••81a7"\nurl = "http://localhost:8000/api/chat"\n\nresponse = requests.post(\n    url,\n    headers={"Authorization": f"Bearer {client_key}", "Content-Type": "application/json"},\n    json={"model": "Nexa Reasoner Pro", "query": "Analyze quarterly retention."}\n)\nprint(response.json())`;
    } else if (lang === 'node') {
      return `const fetch = require('node-fetch');\n\nasync function queryNexa() {\n  const res = await fetch('http://localhost:8000/api/chat', {\n    method: 'POST',\n    headers: {\n      'Authorization': 'Bearer nx_live_••••••••81a7',\n      'Content-Type': 'application/json'\n    },\n    body: JSON.stringify({ model: 'Nexa Reasoner Pro', query: 'Analyze retention.' })\n  });\n  console.log(await res.json());\n}\nqueryNexa();`;
    } else {
      return `curl -X POST http://localhost:8000/api/chat \\\n  -H "Authorization: Bearer nx_live_••••••••81a7" \\\n  -H "Content-Type: application/json" \\\n  -d '{"model":"Nexa Reasoner Pro","query":"Analyze retention."}'`;
    }
  }

  // =========================================================================
  // PAGE 8: BILLING & SUBSCRIPTIONS
  // =========================================================================
  function renderBilling(container) {
    const ws = store.state.workspace;
    const pctUsed = Math.min(100, Math.round((ws.tokensUsed / ws.tokenLimit) * 100));

    container.innerHTML = `
      <!-- Usage & Active Plan Banner -->
      <div class="card" style="margin-bottom:24px;">
        <div class="card-header">
          <div>
            <div class="card-title">Current Subscription: ${escapeHtml(ws.tier)} Plan</div>
            <div class="card-subtitle">$${ws.planPrice}/month • Next renewal on Oct 01, 2026</div>
          </div>
          <span class="badge badge-success">● Active Subscription</span>
        </div>

        <div style="margin-bottom:16px;">
          <div style="display:flex; justify-content:space-between; font-size:13px; margin-bottom:8px;">
            <span>Token Quota Consumption:</span>
            <strong>${ws.tokensUsed.toLocaleString()} / ${ws.tokenLimit.toLocaleString()} tokens (${pctUsed}%)</strong>
          </div>
          <div class="progress-bar-wrap" style="height:12px;">
            <div class="progress-bar-fill" style="width: ${pctUsed}%; background: ${pctUsed > 85 ? 'var(--danger)' : 'var(--primary)'};"></div>
          </div>
        </div>

        <div style="display:flex; justify-content:space-between; align-items:center; border-top:1px solid var(--border-subtle); padding-top:14px;">
          <div style="font-size:12.5px; color:var(--text-secondary);">Payment Method: <strong>Visa ending in 4242</strong> (Expires 12/28)</div>
          <button class="btn btn-secondary btn-sm" id="btnUpdateCard">Update Card</button>
        </div>
      </div>

      <!-- Plan Tiers Comparison -->
      <div style="font-weight:700; font-size:16px; margin-bottom:14px; color:var(--text-main);">Available Platform Tiers</div>
      <div class="grid-3" style="margin-bottom:28px;">
        <!-- Starter Plan -->
        <div class="card" style="display:flex; flex-direction:column; justify-content:space-between; border-color:${ws.tier === 'Starter' ? 'var(--primary)' : 'var(--border-subtle)'};">
          <div>
            <div style="font-weight:700; font-size:18px; color:var(--text-main);">Starter</div>
            <div style="font-size:24px; font-weight:800; margin:10px 0;">$0 <span style="font-size:12px; color:var(--text-muted); font-weight:normal;">/ month</span></div>
            <ul style="list-style:none; display:flex; flex-direction:column; gap:8px; font-size:12.5px; color:var(--text-secondary); margin:16px 0;">
              <li>✓ 50,000 Tokens / month</li>
              <li>✓ 1 Active AI Agent</li>
              <li>✓ Up to 5 Documents (RAG)</li>
              <li>✓ Community Support</li>
            </ul>
          </div>
          <button class="btn ${ws.tier === 'Starter' ? 'btn-outline' : 'btn-secondary'} btn-sm btnSwitchPlan" data-plan="Starter" data-limit="50000" data-price="0">${ws.tier === 'Starter' ? 'Current Plan' : 'Downgrade to Starter'}</button>
        </div>

        <!-- Pro Plan -->
        <div class="card" style="display:flex; flex-direction:column; justify-content:space-between; border-color:${ws.tier === 'Pro' ? 'var(--primary)' : 'var(--border-subtle)'}; box-shadow:${ws.tier === 'Pro' ? '0 0 16px var(--primary-glow)' : 'none'};">
          <div>
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <span style="font-weight:700; font-size:18px; color:var(--text-main);">Pro</span>
              <span class="badge badge-primary">Popular</span>
            </div>
            <div style="font-size:24px; font-weight:800; margin:10px 0;">$49 <span style="font-size:12px; color:var(--text-muted); font-weight:normal;">/ month</span></div>
            <ul style="list-style:none; display:flex; flex-direction:column; gap:8px; font-size:12.5px; color:var(--text-secondary); margin:16px 0;">
              <li>✓ 500,000 Tokens / month</li>
              <li>✓ 10 Autonomous AI Agents</li>
              <li>✓ Unlimited Document Indexing</li>
              <li>✓ Priority Reasoning Models</li>
              <li>✓ Priority Email Support</li>
            </ul>
          </div>
          <button class="btn ${ws.tier === 'Pro' ? 'btn-primary' : 'btn-secondary'} btn-sm btnSwitchPlan" data-plan="Pro" data-limit="500000" data-price="49">${ws.tier === 'Pro' ? 'Current Plan' : 'Switch to Pro'}</button>
        </div>

        <!-- Enterprise Plan -->
        <div class="card" style="display:flex; flex-direction:column; justify-content:space-between; border-color:${ws.tier === 'Enterprise' ? 'var(--primary)' : 'var(--border-subtle)'};">
          <div>
            <div style="font-weight:700; font-size:18px; color:var(--text-main);">Enterprise</div>
            <div style="font-size:24px; font-weight:800; margin:10px 0;">$299 <span style="font-size:12px; color:var(--text-muted); font-weight:normal;">/ month</span></div>
            <ul style="list-style:none; display:flex; flex-direction:column; gap:8px; font-size:12.5px; color:var(--text-secondary); margin:16px 0;">
              <li>✓ 5,000,000 Tokens / month</li>
              <li>✓ Unlimited AI Agents</li>
              <li>✓ Custom Model Fine-Tuning</li>
              <li>✓ Dedicated SLA & Account Manager</li>
              <li>✓ Audit Logs & SSO Enforcement</li>
            </ul>
          </div>
          <button class="btn ${ws.tier === 'Enterprise' ? 'btn-outline' : 'btn-secondary'} btn-sm btnSwitchPlan" data-plan="Enterprise" data-limit="5000000" data-price="299">${ws.tier === 'Enterprise' ? 'Current Plan' : 'Upgrade to Enterprise'}</button>
        </div>
      </div>

      <!-- Invoices History -->
      <div class="card">
        <div class="card-header">
          <div class="card-title">Billing & Invoice History</div>
          <div class="card-subtitle">Download past receipts and monthly statements</div>
        </div>

        <div class="table-container">
          <table class="data-table">
            <thead>
              <tr>
                <th>Invoice ID</th>
                <th>Date</th>
                <th>Plan Tier</th>
                <th>Amount</th>
                <th>Status</th>
                <th style="text-align:right;">Receipt</th>
              </tr>
            </thead>
            <tbody>
              ${store.state.invoices.map(inv => `
                <tr>
                  <td style="font-family:var(--font-mono); font-weight:600;">${escapeHtml(inv.id)}</td>
                  <td>${escapeHtml(inv.date)}</td>
                  <td>${escapeHtml(inv.plan)}</td>
                  <td style="font-weight:600;">${escapeHtml(inv.amount)}</td>
                  <td><span class="badge badge-success">● ${escapeHtml(inv.status)}</span></td>
                  <td style="text-align:right;">
                    <button class="btn btn-secondary btn-sm btnDownloadReceipt" data-id="${inv.id}" data-date="${inv.date}" data-amount="${inv.amount}">Download PDF</button>
                  </td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        </div>
      </div>
    `;

    // Handlers
    document.querySelectorAll('.btnSwitchPlan').forEach(btn => {
      btn.onclick = () => {
        const plan = btn.dataset.plan;
        const limit = parseInt(btn.dataset.limit, 10);
        const price = parseInt(btn.dataset.price, 10);
        store.state.workspace.tier = plan;
        store.state.workspace.tokenLimit = limit;
        store.state.workspace.planPrice = price;
        store.save();
        showToast('Plan Updated', `Workspace updated to ${plan} Tier ($${price}/mo)`, 'success');
        renderBilling(container);
      };
    });

    document.getElementById('btnUpdateCard').onclick = () => {
      const body = `
        <div class="form-group">
          <label class="form-label">Cardholder Name:</label>
          <input type="text" class="form-input" id="inputCardName" value="${escapeHtml(store.state.user.name)}">
        </div>
        <div class="form-group">
          <label class="form-label">Card Number:</label>
          <input type="text" class="form-input" id="inputCardNum" placeholder="•••• •••• •••• 4242" value="4242 4242 4242 4242">
        </div>
        <div class="grid-2">
          <div class="form-group">
            <label class="form-label">Expiry Date:</label>
            <input type="text" class="form-input" id="inputCardExp" placeholder="MM/YY" value="12/28">
          </div>
          <div class="form-group">
            <label class="form-label">CVC:</label>
            <input type="text" class="form-input" id="inputCardCvc" placeholder="123" value="789">
          </div>
        </div>
      `;
      const footer = `
        <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
        <button class="btn btn-primary btn-sm" id="btnSaveCard">Save Payment Details</button>
      `;
      setupGenericModal('Update Payment Method', body, footer);
      document.getElementById('btnSaveCard').onclick = () => {
        closeGenericModal();
        showToast('Payment Method Saved', 'Credit card verified and updated', 'success');
      };
    };

    document.querySelectorAll('.btnDownloadReceipt').forEach(btn => {
      btn.onclick = () => {
        const text = `=======================================\nNEXAAI ENTERPRISE - OFFICIAL RECEIPT\n=======================================\nInvoice ID: ${btn.dataset.id}\nDate: ${btn.dataset.date}\nBilled To: ${store.state.user.name} (${store.state.user.email})\nAmount: ${btn.dataset.amount}\nStatus: PAID IN FULL\nPayment Method: Visa ending in 4242\n=======================================`;
        downloadFile(`${btn.dataset.id}_receipt.txt`, text, 'text/plain');
        showToast('Receipt Downloaded', btn.dataset.id, 'success');
      };
    });
  }

  // =========================================================================
  // PAGE 9: SETTINGS (Configuration & Customization)
  // =========================================================================
  function renderSettings(container) {
    const s = store.state.settings;
    const u = store.state.user;
    const w = store.state.workspace;

    container.innerHTML = `
      <div class="grid-2">
        <!-- General Workspace Settings -->
        <div class="card">
          <div class="card-header">
            <div class="card-title">Workspace Configuration</div>
            <div class="card-subtitle">Global defaults and limits</div>
          </div>

          <div class="form-group">
            <label class="form-label">Workspace Name:</label>
            <input type="text" class="form-input" id="setWsName" value="${escapeHtml(w.name)}">
          </div>

          <div class="form-group">
            <label class="form-label">Default AI Model for Sessions:</label>
            <select class="form-select" id="setDefaultModel">
              <option value="Nexa Reasoner Pro" ${s.defaultModel === 'Nexa Reasoner Pro' ? 'selected' : ''}>Nexa Reasoner Pro (v3.5)</option>
              <option value="Nexa Flash 2.0" ${s.defaultModel === 'Nexa Flash 2.0' ? 'selected' : ''}>Nexa Flash 2.0</option>
              <option value="Nexa Code Specialist" ${s.defaultModel === 'Nexa Code Specialist' ? 'selected' : ''}>Nexa Code Specialist (v4)</option>
            </select>
          </div>

          <div class="form-group">
            <label class="form-label">Max Generation Token Limit: <strong id="lblMaxTok">${s.maxTokens}</strong></label>
            <input type="range" class="form-input" id="sliderMaxTok" min="1024" max="16384" step="512" value="${s.maxTokens}" style="padding:0;">
          </div>

          <div class="form-group">
            <label class="form-label">Rate Limit (Requests / Minute): <strong id="lblRateLim">${s.rateLimit}</strong></label>
            <input type="range" class="form-input" id="sliderRateLim" min="30" max="600" step="10" value="${s.rateLimit}" style="padding:0;">
          </div>

          <button class="btn btn-primary btn-sm" id="btnSaveWorkspaceSettings">Save Workspace Settings</button>
        </div>

        <!-- User Profile Settings -->
        <div class="card">
          <div class="card-header">
            <div class="card-title">Administrator Profile</div>
            <div class="card-subtitle">Account information & avatar</div>
          </div>

          <div class="form-group">
            <label class="form-label">Full Name:</label>
            <input type="text" class="form-input" id="setUserName" value="${escapeHtml(u.name)}">
          </div>

          <div class="form-group">
            <label class="form-label">Email Address:</label>
            <input type="email" class="form-input" id="setUserEmail" value="${escapeHtml(u.email)}">
          </div>

          <div class="form-group">
            <label class="form-label">Job Title / Role:</label>
            <input type="text" class="form-input" id="setUserRole" value="${escapeHtml(u.role)}">
          </div>

          <div class="form-group">
            <label class="form-label">Avatar Initials:</label>
            <input type="text" class="form-input" id="setUserInitials" maxlength="3" value="${escapeHtml(u.initials)}">
          </div>

          <button class="btn btn-primary btn-sm" id="btnSaveProfileSettings">Update Profile</button>
        </div>
      </div>

      <!-- Appearance & Data Actions -->
      <div class="grid-2" style="margin-top:20px;">
        <div class="card">
          <div class="card-header">
            <div class="card-title">Theme & Visual Styling</div>
            <div class="card-subtitle">Color mode and interface appearance</div>
          </div>

          <div class="form-group">
            <label class="form-label">Interface Theme:</label>
            <div style="display:flex; gap:10px; margin-top:6px;">
              <button class="btn ${store.state.theme === 'dark' ? 'btn-primary' : 'btn-secondary'} btn-sm" id="btnThemeDark">Dark Mode</button>
              <button class="btn ${store.state.theme === 'light' ? 'btn-primary' : 'btn-secondary'} btn-sm" id="btnThemeLight">Light Mode</button>
            </div>
          </div>

          <div class="form-group" style="margin-top:16px;">
            <label class="form-label">Email & Telemetry Alerts:</label>
            <div style="display:flex; flex-direction:column; gap:8px; margin-top:6px;">
              <label style="display:flex; align-items:center; gap:8px; font-size:12.5px;"><input type="checkbox" id="chkEmailAlerts" ${s.emailAlerts ? 'checked' : ''}> Instant Email Alerts on Security Anomalies</label>
              <label style="display:flex; align-items:center; gap:8px; font-size:12.5px;"><input type="checkbox" id="chkQuotaAlerts" ${s.usageThresholdAlert ? 'checked' : ''}> Quota Warning at 80% Token Limit</label>
              <label style="display:flex; align-items:center; gap:8px; font-size:12.5px;"><input type="checkbox" id="chkWeeklyDigest" ${s.weeklyDigest ? 'checked' : ''}> Weekly Executive Digest Report</label>
            </div>
          </div>
        </div>

        <div class="card">
          <div class="card-header">
            <div class="card-title">Data Management & Reset</div>
            <div class="card-subtitle">Backup export and cache clearing</div>
          </div>

          <div style="display:flex; flex-direction:column; gap:12px;">
            <button class="btn btn-secondary btn-sm" id="btnExportAllState" style="justify-content:flex-start;">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
              <span>Export Full Workspace Backup (JSON)</span>
            </button>

            <button class="btn btn-secondary btn-sm" id="btnClearCache" style="justify-content:flex-start;">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="1 4 1 10 7 10"/><path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10"/></svg>
              <span>Clear Client Local Cache</span>
            </button>

            <button class="btn btn-danger btn-sm" id="btnResetDemoData" style="justify-content:flex-start;">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/></svg>
              <span>Reset Entire Workspace to Factory Defaults</span>
            </button>
          </div>
        </div>
      </div>
    `;

    // Handlers
    document.getElementById('sliderMaxTok').oninput = (e) => {
      document.getElementById('lblMaxTok').textContent = e.target.value;
    };
    document.getElementById('sliderRateLim').oninput = (e) => {
      document.getElementById('lblRateLim').textContent = e.target.value;
    };

    document.getElementById('btnSaveWorkspaceSettings').onclick = () => {
      store.state.workspace.name = document.getElementById('setWsName').value.trim() || store.state.workspace.name;
      store.state.settings.defaultModel = document.getElementById('setDefaultModel').value;
      store.state.settings.maxTokens = parseInt(document.getElementById('sliderMaxTok').value, 10);
      store.state.settings.rateLimit = parseInt(document.getElementById('sliderRateLim').value, 10);
      store.save();
      showToast('Settings Saved', 'Workspace configuration updated', 'success');
      renderSettings(container);
    };

    document.getElementById('btnSaveProfileSettings').onclick = () => {
      store.state.user.name = document.getElementById('setUserName').value.trim() || store.state.user.name;
      store.state.user.email = document.getElementById('setUserEmail').value.trim() || store.state.user.email;
      store.state.user.role = document.getElementById('setUserRole').value.trim() || store.state.user.role;
      store.state.user.initials = document.getElementById('setUserInitials').value.trim() || store.state.user.initials;
      store.save();
      updateGlobalBadges();
      showToast('Profile Saved', 'User profile updated', 'success');
      renderSettings(container);
    };

    document.getElementById('btnThemeDark').onclick = () => {
      applyTheme('dark');
      renderSettings(container);
      showToast('Dark Theme Activated', '', 'info');
    };

    document.getElementById('btnThemeLight').onclick = () => {
      applyTheme('light');
      renderSettings(container);
      showToast('Light Theme Activated', '', 'info');
    };

    document.getElementById('chkEmailAlerts').onchange = (e) => { store.state.settings.emailAlerts = e.target.checked; store.save(); };
    document.getElementById('chkQuotaAlerts').onchange = (e) => { store.state.settings.usageThresholdAlert = e.target.checked; store.save(); };
    document.getElementById('chkWeeklyDigest').onchange = (e) => { store.state.settings.weeklyDigest = e.target.checked; store.save(); };

    document.getElementById('btnExportAllState').onclick = () => {
      const json = JSON.stringify(store.state, null, 2);
      downloadFile('nexa_workspace_backup.json', json, 'application/json');
      showToast('Backup Exported', 'Saved complete workspace state', 'success');
    };

    document.getElementById('btnClearCache').onclick = () => {
      showToast('Cache Cleared', 'Temporary browser memory refreshed', 'success');
    };

    document.getElementById('btnResetDemoData').onclick = () => {
      const body = `<p style="font-size:13.5px; color:var(--danger);">Are you sure you want to reset all documents, agents, prompts, chats, and configurations to factory defaults?</p>`;
      const footer = `
        <button class="btn btn-secondary btn-sm" onclick="NexaApp.closeGenericModal()">Cancel</button>
        <button class="btn btn-danger btn-sm" id="btnConfirmResetAll">Yes, Reset Workspace</button>
      `;
      setupGenericModal('Reset to Factory Defaults', body, footer);
      document.getElementById('btnConfirmResetAll').onclick = () => {
        store.reset();
        closeGenericModal();
        applyTheme(store.state.theme);
        updateGlobalBadges();
        showToast('Workspace Reset', 'Loaded clean initial dataset', 'info');
        navigateTo('overview');
      };
    };
  }

  // =========================================================================
  // GLOBAL MODALS: Spotlight Search, Diagnostics, Notifications, Profile
  // =========================================================================
  function initGlobalModals() {
    // 1. Spotlight Search (Ctrl+K)
    const searchTrigger = document.getElementById('searchTriggerBtn');
    const commandModal = document.getElementById('commandModal');
    const commandInput = document.getElementById('commandSearchInput');
    const commandResults = document.getElementById('commandResultsList');

    function openCommandPalette() {
      commandModal.classList.add('active');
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

    if (commandModal) {
      commandModal.onclick = (e) => {
        if (e.target === commandModal) commandModal.classList.remove('active');
      };
    }

    if (commandInput) {
      commandInput.oninput = (e) => {
        renderCommandResults(e.target.value.trim().toLowerCase());
      };
    }

    function renderCommandResults(query) {
      const results = [];

      // Pages
      Object.keys(PAGES).forEach(pKey => {
        const p = PAGES[pKey];
        if (!query || p.title.toLowerCase().includes(query) || pKey.includes(query)) {
          results.push({
            type: 'Page Navigation',
            title: `Go to ${p.title}`,
            desc: p.eyebrow,
            action: () => { commandModal.classList.remove('active'); navigateTo(pKey); }
          });
        }
      });

      // Documents
      store.state.documents.forEach(d => {
        if (!query || d.name.toLowerCase().includes(query)) {
          results.push({
            type: 'Document',
            title: d.name,
            desc: `${d.size} • ${d.vectors} vectors • ${d.status}`,
            action: () => { commandModal.classList.remove('active'); navigateTo('documents'); }
          });
        }
      });

      // Agents
      store.state.agents.forEach(a => {
        if (!query || a.name.toLowerCase().includes(query) || a.role.toLowerCase().includes(query)) {
          results.push({
            type: 'AI Agent',
            title: a.name,
            desc: `${a.role} • ${a.model} (${a.status})`,
            action: () => { commandModal.classList.remove('active'); navigateTo('agents'); }
          });
        }
      });

      commandResults.innerHTML = results.length ? results.map((r, i) => `
        <button class="command-result-item" data-index="${i}">
          <div>
            <div style="font-weight:600; font-size:13.5px; color:var(--text-main);">${escapeHtml(r.title)}</div>
            <div style="font-size:11.5px; color:var(--text-muted);">${escapeHtml(r.desc)}</div>
          </div>
          <span class="badge badge-neutral">${escapeHtml(r.type)}</span>
        </button>
      `).join('') : '<div style="padding:20px; text-align:center; color:var(--text-muted);">No results found.</div>';

      document.querySelectorAll('.command-result-item').forEach((item, idx) => {
        item.onclick = () => results[idx].action();
      });
    }

    // 2. System Status Pill -> Health Modal
    const statusBtn = document.getElementById('statusPillBtn');
    const healthModal = document.getElementById('systemHealthModal');
    const healthBody = document.getElementById('systemHealthBody');

    function renderHealthDiagnostics() {
      const now = new Date();
      healthBody.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:12px;">
          <div style="display:flex; justify-content:space-between; padding:10px 12px; background:var(--bg-surface); border-radius:var(--radius-md);">
            <span>Core Inference Cluster</span>
            <span class="badge badge-success">Operational (0 errors)</span>
          </div>
          <div style="display:flex; justify-content:space-between; padding:10px 12px; background:var(--bg-surface); border-radius:var(--radius-md);">
            <span>Vector RAG Pipeline</span>
            <span class="badge badge-success">${store.state.documents.length} files active (28ms)</span>
          </div>
          <div style="display:flex; justify-content:space-between; padding:10px 12px; background:var(--bg-surface); border-radius:var(--radius-md);">
            <span>Client State Storage</span>
            <span class="badge badge-primary">${localStorage.getItem('nexa_ai_state_v3') ? 'localStorage Synced' : 'Memory Synced'}</span>
          </div>
          <div style="display:flex; justify-content:space-between; padding:10px 12px; background:var(--bg-surface); border-radius:var(--radius-md);">
            <span>Browser Engine Uptime</span>
            <span style="font-weight:600; color:var(--text-main);">${Math.floor(performance.now() / 1000)}s session</span>
          </div>
          <div style="display:flex; justify-content:space-between; padding:10px 12px; background:var(--bg-surface); border-radius:var(--radius-md);">
            <span>Diagnostic Timestamp</span>
            <span style="color:var(--text-muted); font-size:12px;">${now.toLocaleTimeString()}</span>
          </div>
        </div>
      `;
    }

    if (statusBtn) {
      statusBtn.onclick = () => {
        renderHealthDiagnostics();
        healthModal.classList.add('active');
      };
    }
    document.getElementById('closeHealthModalBtn').onclick = () => healthModal.classList.remove('active');
    document.getElementById('dismissHealthModalBtn').onclick = () => healthModal.classList.remove('active');
    document.getElementById('refreshHealthBtn').onclick = () => {
      renderHealthDiagnostics();
      showToast('Diagnostics Refreshed', '', 'success');
    };

    // 3. Notifications Drawer
    const notifBtn = document.getElementById('notificationBtn');
    const notifModal = document.getElementById('notificationsModal');
    const notifBody = document.getElementById('notificationsListBody');

    function renderNotifications() {
      const list = store.state.notifications;
      notifBody.innerHTML = list.length ? `
        <div style="display:flex; flex-direction:column; gap:8px;">
          ${list.map(n => `
            <div style="display:flex; align-items:flex-start; justify-content:space-between; padding:12px; background:${n.read ? 'var(--bg-surface)' : 'var(--primary-light)'}; border-radius:var(--radius-md); border:1px solid var(--border-subtle);">
              <div>
                <div style="font-weight:600; font-size:13px; color:var(--text-main);">${escapeHtml(n.title)}</div>
                <div style="font-size:12px; color:var(--text-secondary); margin-top:2px;">${escapeHtml(n.desc)}</div>
                <div style="font-size:11px; color:var(--text-muted); margin-top:4px;">${escapeHtml(n.time)}</div>
              </div>
              ${!n.read ? `<button class="btn btn-outline btn-sm btnMarkSingleRead" data-id="${n.id}">Mark read</button>` : ''}
            </div>
          `).join('')}
        </div>
      ` : '<div style="text-align:center; color:var(--text-muted); padding:30px;">No notifications.</div>';

      document.querySelectorAll('.btnMarkSingleRead').forEach(b => {
        b.onclick = () => {
          const item = store.state.notifications.find(n => n.id === b.dataset.id);
          if (item) item.read = true;
          store.save();
          updateGlobalBadges();
          renderNotifications();
        };
      });
    }

    if (notifBtn) {
      notifBtn.onclick = () => {
        renderNotifications();
        notifModal.classList.add('active');
      };
    }
    document.getElementById('closeNotificationsBtn').onclick = () => notifModal.classList.remove('active');
    document.getElementById('markAllReadBtn').onclick = () => {
      store.state.notifications.forEach(n => n.read = true);
      store.save();
      updateGlobalBadges();
      renderNotifications();
      showToast('All notifications marked as read', '', 'info');
    };
    document.getElementById('clearNotificationsBtn').onclick = () => {
      store.state.notifications = [];
      store.save();
      updateGlobalBadges();
      renderNotifications();
      showToast('Notifications cleared', '', 'info');
    };

    // 4. User Profile in Sidebar & Header Avatar -> Profile Modal
    const userBtn = document.getElementById('userProfileBtn');
    const headerAccountBtn = document.getElementById('headerAccountBtn');
    const profileModal = document.getElementById('profileModal');
    const profileBody = document.getElementById('profileModalBody');

    function openUserProfileModal() {
      const u = store.state.user;
      const w = store.state.workspace;
      profileBody.innerHTML = `
        <div style="display:flex; align-items:center; gap:14px; margin-bottom:18px;">
          <div class="avatar-circle" style="width:48px; height:48px; font-size:18px;" id="modalAvatarPreview">${escapeHtml(u.initials)}</div>
          <div>
            <div style="font-weight:700; font-size:16px; color:var(--text-main);">${escapeHtml(u.name)}</div>
            <div style="font-size:12px; color:var(--text-muted);">${escapeHtml(u.email)} • ${escapeHtml(u.role)}</div>
          </div>
        </div>

        <div class="form-group">
          <label class="form-label">Active Workspace:</label>
          <select class="form-select" id="profWsSelect">
            <option value="Nexa Enterprise Workspace" ${w.name === 'Nexa Enterprise Workspace' ? 'selected' : ''}>Nexa Enterprise Workspace (Production)</option>
            <option value="Staging AI Lab" ${w.name === 'Staging AI Lab' ? 'selected' : ''}>Staging AI Lab (Testing)</option>
            <option value="R&D Sandbox" ${w.name === 'R&D Sandbox' ? 'selected' : ''}>R&D Sandbox (Experimental)</option>
          </select>
        </div>

        <div class="form-group">
          <label class="form-label">Display Name:</label>
          <input type="text" class="form-input" id="profNameInput" value="${escapeHtml(u.name)}">
        </div>

        <div class="form-group">
          <label class="form-label">Email Address:</label>
          <input type="email" class="form-input" id="profEmailInput" value="${escapeHtml(u.email)}">
        </div>

        <div class="form-group">
          <label class="form-label">Avatar Initials:</label>
          <input type="text" class="form-input" id="profInitialsInput" maxlength="3" value="${escapeHtml(u.initials)}">
        </div>
      `;
      profileModal.classList.add('active');
    }

    if (userBtn) userBtn.onclick = openUserProfileModal;
    if (headerAccountBtn) headerAccountBtn.onclick = openUserProfileModal;
    document.getElementById('closeProfileModalBtn').onclick = () => profileModal.classList.remove('active');
    document.getElementById('dismissProfileBtn').onclick = () => profileModal.classList.remove('active');

    document.getElementById('saveProfileBtn').onclick = () => {
      const name = document.getElementById('profNameInput').value.trim() || store.state.user.name;
      const email = document.getElementById('profEmailInput').value.trim() || store.state.user.email;
      const initials = document.getElementById('profInitialsInput').value.trim() || store.state.user.initials;
      const wsName = document.getElementById('profWsSelect').value;

      store.state.user.name = name;
      store.state.user.email = email;
      store.state.user.initials = initials;
      store.state.workspace.name = wsName;
      store.save();

      updateGlobalBadges();
      profileModal.classList.remove('active');
      showToast('Profile & Workspace Saved', '', 'success');
      navigateTo(currentPage);
    };

    // 5. Header Theme Toggle Button
    const themeBtn = document.getElementById('themeToggleBtn');
    if (themeBtn) {
      themeBtn.onclick = () => {
        const nextTheme = store.state.theme === 'dark' ? 'light' : 'dark';
        applyTheme(nextTheme);
        showToast(`${nextTheme === 'dark' ? 'Dark' : 'Light'} theme activated`, '', 'info');
      };
    }

    // 6. Generic Modal Close Button
    document.getElementById('closeGenericModalBtn').onclick = closeGenericModal;

    // 7. Mobile Menu Hamburger Toggle
    const mobileToggle = document.getElementById('mobileMenuToggle');
    const sidebar = document.getElementById('sidebar');
    if (mobileToggle) {
      mobileToggle.onclick = () => {
        sidebar.classList.toggle('mobile-open');
      };
    }

    // 8. Brand Logo Link
    const brandLink = document.getElementById('brandLink');
    if (brandLink) {
      brandLink.onclick = () => navigateTo('overview');
    }
  }

  // --- Initial Boot Sequence ---
  function initApp() {
    // 1. Setup Theme
    applyTheme(store.state.theme);

    // 2. Setup Navigation Event Listeners
    document.querySelectorAll('.nav-btn').forEach(btn => {
      btn.onclick = () => navigateTo(btn.dataset.page);
    });

    // 3. Init Global Modals & Controls
    initGlobalModals();

    // 4. Initial Navigation to Overview
    navigateTo('overview');
  }

  // Export public namespace for modal callbacks
  window.NexaApp = {
    navigateTo,
    closeGenericModal,
    showToast,
    store
  };

  // Run on DOM Ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initApp);
  } else {
    initApp();
  }
})();
