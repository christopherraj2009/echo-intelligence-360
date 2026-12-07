const ADMIN_TOKEN_KEY = "echo_admin_token";

const adminState = {
    user: null,
    companyName: "NexusCore Technologies",
    activeTab: "governance",
    stats: null,
};

const apiRequest = createApiClient(ADMIN_TOKEN_KEY, (msg) => renderAdminLogin(msg));

window.onload = async () => {
    const token = localStorage.getItem(ADMIN_TOKEN_KEY);
    if (token) {
        try {
            const me = await apiRequest("/api/auth/me");
            if (me.user.role !== "admin") {
                throw new Error("Admin privileges required.");
            }
            adminState.user = me.user;
            adminState.companyName = me.company_name;
            renderAdminShell();
            return;
        } catch {
            localStorage.removeItem(ADMIN_TOKEN_KEY);
        }
    }
    renderAdminLogin();
};

function renderAdminLogin(message = "") {
    document.getElementById("appRoot").innerHTML = `
        <div class="auth-wrapper">
            <div class="auth-split">
                <div class="auth-hero">
                    <div class="live-pill"><span class="live-dot"></span> Knowledge Governance Console</div>
                    <h1>Manage company memory, access clearance, and policy health.</h1>
                    <p class="lead">
                        Monitor organization-wide insights, audit conflicting policies across teams, manage department permissions, and configure AI models.
                    </p>
                    <div class="feature-list">
                        <div class="feature-row">
                            <div class="feature-icon" style="color:#fbbf24;">
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
                            </div>
                            <div>
                                <strong style="font-size:13.5px;">Conflict &amp; Drift Audit</strong>
                                <div style="font-size:12px;color:var(--text-secondary);">Spot contradictory deadlines, outdated procedures, and policy mismatches side-by-side.</div>
                            </div>
                        </div>
                        <div class="feature-row">
                            <div class="feature-icon" style="color:#fbbf24;">
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
                            </div>
                            <div>
                                <strong style="font-size:13.5px;">Department Access Control</strong>
                                <div style="font-size:12px;color:var(--text-secondary);">Provision employee accounts and isolate Engineering, Product, Security, and Finance records.</div>
                            </div>
                        </div>
                        <div class="feature-row">
                            <div class="feature-icon" style="color:#fbbf24;">
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/></svg>
                            </div>
                            <div>
                                <strong style="font-size:13.5px;">Quality &amp; Gap Analytics</strong>
                                <div style="font-size:12px;color:var(--text-secondary);">Track grounding scores, citation accuracy, and unanswered team questions.</div>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="auth-card portal-card-admin">
                    <div>
                        <div class="brand-logo admin-brand">${renderBrandMarkSVG("#d97706")} Echo<span>.</span> Admin</div>
                        <p style="color:var(--text-secondary);font-size:12.5px;margin-top:4px;">
                            Knowledge Governance &amp; System Administration
                        </p>
                    </div>

                    <div class="auth-tabs">
                        <button type="button" class="auth-tab active" id="tabAdminPass" onclick="switchAdminAuthTab('pass')">Password</button>
                        <button type="button" class="auth-tab" id="tabAdminOtp" onclick="switchAdminAuthTab('otp')">Email OTP</button>
                    </div>

                    <div id="authAdminPassPane">
                        <div style="margin-bottom:14px;">
                            <label class="field-label">Administrator Email or Username</label>
                            <input type="email" id="adminUser" placeholder="admin@company.com" autocomplete="email">
                        </div>

                        <div style="margin-bottom:14px;">
                            <label class="field-label">Password</label>
                            <div class="password-wrap">
                                <input type="password" id="adminPass" placeholder="Enter administrator password" autocomplete="current-password">
                                <button type="button" class="eye-btn" title="Show or hide password" onclick="togglePasswordVisibility('adminPass', this)">${getEyeIconSVG(false)}</button>
                            </div>
                        </div>

                        ${renderCaptchaWidgetHTML("adminLogin")}

                        <button class="btn-primary btn-admin-cta" style="width:100%;padding:11px;" onclick="submitAdminLogin()">
                            Sign in to Admin Console
                        </button>
                    </div>

                    <div id="authAdminOtpPane" style="display:none;">
                        ${renderOtpLoginPaneHTML({
                            prefix: "adminOtpLogin",
                            emailId: "adminOtpEmail",
                            otpId: "adminOtpCode",
                            msgId: "adminLoginMsg",
                            portal: "admin",
                            tokenKey: ADMIN_TOKEN_KEY,
                            onSuccessFn: "onAdminOtpLoginSuccess",
                            btnClass: "btn-primary btn-admin-cta",
                            btnLabel: "Verify & Sign in",
                            emailLabel: "Administrator Email",
                            emailPlaceholder: "admin@company.com",
                        })}
                    </div>

                    ${renderGoogleAuthBlock("adminGoogleAuth", "Continue with Google")}

                    <div id="adminLoginMsg"${message ? ` style="margin-top:12px;"` : ""}>
                        ${message ? `<div class="badge badge-amber" style="width:100%;padding:9px 12px;border-radius:8px;">${escapeHTML(message)}</div>` : ""}
                    </div>

                    <div style="text-align:center;margin-top:18px;padding-top:14px;border-top:1px solid var(--border);">
                        <a class="portal-switch-link" href="/home">← Back to Portal Selection</a>
                    </div>
                </div>
            </div>
        </div>
    `;
    refreshCaptchaWidget("adminLogin");
    refreshCaptchaWidget("adminOtpLogin");
    initGoogleOAuthWidget({
        containerId: "adminGoogleAuth",
        msgId: "adminLoginMsg",
        portal: "admin",
        tokenKey: ADMIN_TOKEN_KEY,
        redirectUrl: "/admin",
    });
}

function switchAdminAuthTab(mode) {
    const isOtp = mode === "otp";
    document.getElementById("authAdminPassPane").style.display = isOtp ? "none" : "block";
    document.getElementById("authAdminOtpPane").style.display = isOtp ? "block" : "none";
    document.getElementById("tabAdminPass").classList.toggle("active", !isOtp);
    document.getElementById("tabAdminOtp").classList.toggle("active", isOtp);
    const msgEl = document.getElementById("adminLoginMsg");
    if (msgEl) { msgEl.innerHTML = ""; msgEl.style.marginTop = "0"; }
}

window.onAdminOtpLoginSuccess = (res) => {
    adminState.user = res.user;
    adminState.activeTab = "governance";
    renderAdminShell();
};

async function submitAdminLogin() {
    const username = document.getElementById("adminUser").value.trim();
    const password = document.getElementById("adminPass").value;
    const { captcha_id, captcha_answer } = getCaptchaPayload("adminLogin");
    const msgEl = document.getElementById("adminLoginMsg");

    if (!username || !password || !captcha_answer) {
        msgEl.style.marginTop = "12px";
        msgEl.innerHTML = `<div class="badge badge-red" style="width:100%;padding:9px 12px;border-radius:8px;">Enter administrator credentials and Security CAPTCHA code.</div>`;
        return;
    }
    try {
        const res = await apiRequest("/api/admin/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, password, portal: "admin", captcha_id, captcha_answer }),
        });
        localStorage.setItem(ADMIN_TOKEN_KEY, res.token);
        adminState.user = res.user;
        adminState.activeTab = "governance";
        renderAdminShell();
    } catch (err) {
        msgEl.style.marginTop = "12px";
        msgEl.innerHTML = `<div class="badge badge-red" style="width:100%;padding:9px 12px;border-radius:8px;">${escapeHTML(err.message)}</div>`;
        refreshCaptchaWidget("adminLogin");
    }
}

async function handleAdminLogout() {
    try {
        await apiRequest("/api/auth/logout", { method: "POST" });
    } catch {}
    localStorage.removeItem(ADMIN_TOKEN_KEY);
    adminState.user = null;
    window.location.href = "/home";
}

async function renderAdminShell() {
    const stats = await apiRequest("/api/stats");
    adminState.stats = stats;
    adminState.companyName = stats.companyName;
    const u = adminState.user;

    const navItems = [
        { id: "governance", label: "Governance Overview", icon: "◈" },
        { id: "adoption", label: "Adoption AI Setup", icon: "🚀" },
        { id: "users", label: "User & RBAC Directory", icon: "👥" },
        { id: "ai_settings", label: "AI & Company Settings", icon: "🤖" },
        { id: "conflicts", label: "Conflict Audit", icon: "⚖", badge: stats.conflictCount || 0 },
        { id: "vault", label: "Vault, PDF & OCR", icon: "🗄" },
        { id: "analytics", label: "Analytics & Gaps", icon: "📊" },
        { id: "architecture", label: "Architecture & Cloud", icon: "☁" },
    ];

    document.getElementById("appRoot").innerHTML = renderHamburgerShell({
        brandHTML: "ECHO<span>.</span> ADMIN",
        companyName: adminState.companyName,
        badgeClass: "badge-amber",
        portalBadgesHTML: `<span class="badge badge-amber">Control Plane</span> <span class="badge ${stats.externalAiConfigured ? "badge-green" : "badge-blue"}">${escapeHTML(stats.aiProvider)}</span>`,
        navGroupLabel: "Administration",
        navItems,
        activeTab: adminState.activeTab,
        onSelectTabFn: "switchAdminTab",
        user: u,
        onLogoutFn: "handleAdminLogout",
        mainId: "adminMainContent",
        topRightHTML: `<button class="btn-secondary btn-sm" onclick="switchAdminTab('adoption')">🚀 Adoption Setup</button>`,
        drawerExtraLinkHTML: `<br><a class="portal-switch-link" style="margin-top:6px;" href="/user" target="_blank">Open Employee Workspace ↗</a>`,
    });

    loadAdminTab(adminState.activeTab);
}

function switchAdminTab(tabId) {
    adminState.activeTab = tabId;
    renderAdminShell();
}

async function loadAdminTab(tabId) {
    const container = document.getElementById("adminMainContent");
    if (!container) return;
    if (tabId === "governance") return renderGovernanceOverview(container);
    if (tabId === "adoption") return renderAdoptionSetupTab(container);
    if (tabId === "users") return renderUsersTab(container);
    if (tabId === "ai_settings") return renderAISettingsTab(container);
    if (tabId === "conflicts") return renderConflictAuditTab(container);
    if (tabId === "vault") return renderAdminVaultTab(container);
    if (tabId === "analytics") return renderAnalyticsTab(container);
    if (tabId === "architecture") return renderArchitectureTab(container);
}

async function reviewRadarAlert(alertId, status) {
    await apiRequest(`/api/radar/${alertId}/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status }),
    });
    renderAdminShell();
}

async function renderGovernanceOverview(container) {
    const s = adminState.stats;
    const graph = await apiRequest("/api/graph");
    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>Intelligence Dashboard & Governance</h1>
                <p>Real-time organizational database metrics, Echo Radar discoveries, repeated issues, and evidence-backed graph.</p>
            </div>
            <div style="display:flex;gap:10px;">
                <button class="btn-secondary" onclick="switchAdminTab('adoption')">🚀 AI Adoption Setup</button>
                <button class="btn-primary" onclick="switchAdminTab('ai_settings')">Configure AI</button>
            </div>
        </div>

        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-head"><span class="kpi-label">Total Documents</span><span class="kpi-icon">📄</span></div>
                <div class="kpi-value">${s.documentCount}</div>
                <div class="kpi-sub">${s.projectCount} projects · ${s.chunkCount} chunks</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-head"><span class="kpi-label">Historical Decisions</span><span class="kpi-icon">🧬</span></div>
                <div class="kpi-value">${s.activeDecisionCount}/${s.decisionCount}</div>
                <div class="kpi-sub">Decision DNA records</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-head"><span class="kpi-label">Echo Radar</span><span class="kpi-icon">✦</span></div>
                <div class="kpi-value">${s.discoveredConnectionsCount || 0}</div>
                <div class="kpi-sub">${s.pendingRadarCount || 0} pending review</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-head"><span class="kpi-label">Repeated Issues</span><span class="kpi-icon">🔁</span></div>
                <div class="kpi-value">${s.repeatedIssuesCount || 0}</div>
                <div class="kpi-sub">Cross-project recurring issues</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-head"><span class="kpi-label">Open Conflicts</span><span class="kpi-icon">⚖</span></div>
                <div class="kpi-value" style="color:${s.conflictCount ? "#f87171" : "#4ade80"};">${s.conflictCount}</div>
                <div class="kpi-sub">Needs reviewer confirmation</div>
            </div>
        </div>

        ${renderActivityChartsHTML(s)}

        <div class="grid-2">
            <div class="panel">
                <h2>Echo Radar & Conflict Alerts</h2>
                ${renderAlertsListHTML(s.alerts)}
            </div>
            <div class="panel">
                <h2>Evidence-Backed Knowledge Graph</h2>
                <p class="panel-sub">Click any node (${graph.nodes.length} nodes, ${graph.edges.length} evidenced edges) to inspect source snippets.</p>
                <div class="graph-stage" id="graphStage" style="height:360px;"></div>
                <div id="graphInspector" style="margin-top:10px;"></div>
            </div>
        </div>
    `;
    drawKnowledgeGraph(graph);
}

async function renderAdoptionSetupTab(container) {
    const [adoption, settings] = await Promise.all([
        apiRequest("/api/admin/adoption"),
        apiRequest("/api/admin/settings"),
    ]);

    const score = adoption.readinessScore || 0;
    const radius = 64;
    const circumference = 2 * Math.PI * radius;
    const dashOffset = circumference - (score / 100) * circumference;

    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>AI Adoption & Rollout Setup</h1>
                <p>Guide your organization from initial setup to live AI-powered knowledge retrieval across every department.</p>
            </div>
            <button class="btn-primary" onclick="runLiveAITest()">⚡ Test Active AI Engine</button>
        </div>

        <div class="ai-briefing-card adoption-hero">
            <div class="gauge-wrap">
                <svg width="160" height="160" viewBox="0 0 160 160">
                    <circle cx="80" cy="80" r="${radius}" fill="none" stroke="rgba(148,163,184,0.16)" stroke-width="12"></circle>
                    <circle cx="80" cy="80" r="${radius}" fill="none" stroke="url(#adoptGrad)" stroke-width="12"
                        stroke-linecap="round" stroke-dasharray="${circumference}" stroke-dashoffset="${dashOffset}"
                        transform="rotate(-90 80 80)"></circle>
                    <defs>
                        <linearGradient id="adoptGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                            <stop offset="0%" stop-color="#f59e0b" />
                            <stop offset="100%" stop-color="#22c55e" />
                        </linearGradient>
                    </defs>
                </svg>
                <div class="gauge-label">
                    <div style="font-size:30px;font-weight:800;color:#fff;">${score}%</div>
                    <div style="font-size:11px;color:var(--text-secondary);">Adoption Score</div>
                </div>
            </div>

            <div>
                <div style="display:flex;align-items:center;gap:8px;margin-bottom:8px;">
                    <span class="live-dot"></span>
                    <strong style="font-size:17px;">Organization Rollout Status: ${adoption.completedSteps}/${adoption.totalSteps} Milestones Ready</strong>
                </div>
                <p style="font-size:13px;color:var(--text-secondary);margin-bottom:12px;">
                    Active Engine: <strong>${escapeHTML(adoption.activeProvider)}</strong> · Active Accounts: <strong>${adoption.activeUsers}</strong> ·
                    Covered Departments: <strong>${escapeHTML((adoption.coveredDepartments || []).join(", ") || "None")}</strong>
                </p>
                <div id="liveAiTestOut"></div>
            </div>
        </div>

        <div class="grid-2">
            <div class="panel">
                <h2>Company Onboarding Checklist</h2>
                <p class="panel-sub">Real-time readiness steps computed from your SQLite & ChromaDB database.</p>
                ${(adoption.steps || []).map((st) => `
                    <div class="adoption-step ${st.completed ? "done" : ""}">
                        <div>
                            <div style="display:flex;align-items:center;gap:8px;">
                                <span class="badge ${st.completed ? "badge-green" : "badge-amber"}">${st.completed ? "✓ Ready" : "Action"}</span>
                                <strong style="font-size:13.5px;">${escapeHTML(st.title)}</strong>
                            </div>
                            <div style="font-size:12px;color:var(--text-secondary);margin-top:4px;">${escapeHTML(st.detail)}</div>
                        </div>
                        <button class="btn-secondary btn-sm" onclick="switchAdminTab('${escapeHTML(st.action_tab)}')">${escapeHTML(st.action_label)} →</button>
                    </div>
                `).join("")}
            </div>

            <div class="panel">
                <h2>Quick AI Engine Setup</h2>
                <p class="panel-sub">Choose how Echo generates answers and insights across teams.</p>

                <div class="provider-grid" id="adoptProviderGrid">
                    <button type="button" class="provider-card ${settings.ai_provider === "gemini" ? "selected" : ""}" onclick="selectAdoptProvider('gemini', 'gemini-2.5-flash', this)">
                        <strong>✨ Google Gemini</strong>
                        <div style="font-size:11.5px;margin-top:4px;">Fast reasoning via <code>google-genai</code></div>
                    </button>
                    <button type="button" class="provider-card ${settings.ai_provider === "openai" ? "selected" : ""}" onclick="selectAdoptProvider('openai', 'gpt-4o-mini', this)">
                        <strong>🧠 OpenAI / Compatible</strong>
                        <div style="font-size:11.5px;margin-top:4px;">GPT or custom vLLM / Ollama URL</div>
                    </button>
                    <button type="button" class="provider-card ${settings.ai_provider === "grounded_local" || settings.ai_provider === "auto" ? "selected" : ""}" onclick="selectAdoptProvider('grounded_local', 'grounded-local', this)">
                        <strong>🛡 Zero-Leakage Local</strong>
                        <div style="font-size:11.5px;margin-top:4px;">Offline grounded synthesis</div>
                    </button>
                </div>

                <input type="hidden" id="adoptProvider" value="${escapeHTML(settings.ai_provider)}">
                <label class="field-label">Model Name</label>
                <input type="text" id="adoptModel" value="${escapeHTML(settings.llm_model)}" style="margin-bottom:10px;">

                <label class="field-label">Gemini API Key ${settings.gemini_key_configured ? "(Configured)" : "(Optional)"}</label>
                <input type="password" id="adoptGeminiKey" placeholder="Paste Gemini key (leave blank to keep current)" style="margin-bottom:10px;">

                <label class="field-label">OpenAI-Compatible API Key ${settings.llm_key_configured ? "(Configured)" : "(Optional)"}</label>
                <input type="password" id="adoptLlmKey" placeholder="Paste OpenAI key (leave blank to keep current)" style="margin-bottom:14px;">

                <div style="display:flex;gap:10px;flex-wrap:wrap;">
                    <button class="btn-primary" onclick="saveAdoptionSetup()">Save & Activate AI</button>
                    <button class="btn-secondary" onclick="runLiveAITest()">⚡ Verify Connection</button>
                </div>
                <div id="adoptSaveMsg" style="margin-top:10px;"></div>
            </div>
        </div>
    `;
}

function selectAdoptProvider(provider, defaultModel, btn) {
    document.getElementById("adoptProvider").value = provider;
    document.getElementById("adoptModel").value = defaultModel;
    document.querySelectorAll("#adoptProviderGrid .provider-card").forEach((el) => el.classList.remove("selected"));
    if (btn) btn.classList.add("selected");
}

async function saveAdoptionSetup() {
    const msg = document.getElementById("adoptSaveMsg");
    try {
        await apiRequest("/api/admin/settings", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                ai_provider: document.getElementById("adoptProvider").value,
                llm_model: document.getElementById("adoptModel").value,
                gemini_api_key: document.getElementById("adoptGeminiKey").value || null,
                llm_api_key: document.getElementById("adoptLlmKey").value || null,
            }),
        });
        msg.innerHTML = `<span class="badge badge-green">AI Setup updated!</span>`;
        setTimeout(() => renderAdminShell(), 600);
    } catch (err) {
        msg.innerHTML = `<span class="badge badge-red">${escapeHTML(err.message)}</span>`;
    }
}

async function runLiveAITest() {
    const out = document.getElementById("liveAiTestOut") || document.getElementById("adminCfgMsg");
    if (out) out.innerHTML = `<span style="color:#fcd34d;font-size:12.5px;">Testing active AI engine...</span>`;
    try {
        const res = await apiRequest("/api/admin/test-ai", { method: "POST" });
        const cls = res.ok ? "badge-green" : "badge-red";
        if (out) {
            out.innerHTML = `<div class="badge ${cls}" style="padding:8px 12px;border-radius:10px;display:inline-flex;white-space:normal;">${escapeHTML(res.provider)} (${escapeHTML(res.model)}, ${res.latency_ms} ms): ${escapeHTML(res.message)}</div>`;
        }
    } catch (err) {
        if (out) out.innerHTML = `<span class="badge badge-red">${escapeHTML(err.message)}</span>`;
    }
}

async function renderUsersTab(container) {
    const res = await apiRequest("/api/admin/users");
    const users = res.users || [];
    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>User & RBAC Clearance Directory</h1>
                <p>Control which departments each employee can access during retrieval and discovery.</p>
            </div>
        </div>

        <div class="grid-2">
            <div class="panel">
                <h2>Active Accounts (${users.length})</h2>
                <div class="table-wrap">
                    <table>
                        <thead><tr><th>Account</th><th>Role</th><th>Department</th><th>Clearance</th><th></th></tr></thead>
                        <tbody>
                            ${users.map((u) => `
                                <tr>
                                    <td>
                                        <strong>${escapeHTML(u.email || u.username)}</strong>
                                        <span class="badge ${u.email_verified ? "badge-green" : "badge-amber"}" style="margin-left:6px;font-size:10px;">
                                            ${u.email_verified ? "✓ Verified" : "Pending OTP"}
                                        </span>
                                        <br><span style="font-size:11.5px;color:var(--text-muted);">${escapeHTML(u.full_name)} · @${escapeHTML(u.username)} (${escapeHTML(u.auth_provider || "local")})</span>
                                    </td>
                                    <td><span class="badge ${u.role === "admin" ? "badge-amber" : "badge-blue"}">${escapeHTML(u.role)}</span></td>
                                    <td>${escapeHTML(u.department)}</td>
                                    <td>${u.allowed_departments.map((d) => `<span class="badge badge-purple" style="margin:1px;">${escapeHTML(d)}</span>`).join("")}</td>
                                    <td>${u.username !== "admin" ? `<button class="btn-danger btn-sm" onclick="removeUser('${u.username}')">Remove</button>` : ""}</td>
                                </tr>
                            `).join("")}
                        </tbody>
                    </table>
                </div>
            </div>

            <div class="panel">
                <h2>Provision New Employee / Admin</h2>
                <div class="grid-2" style="gap:10px;margin-bottom:10px;">
                    <div>
                        <label class="field-label">Gmail / Work Email</label>
                        <input type="email" id="newEmail" placeholder="sam.lee@gmail.com">
                    </div>
                    <div>
                        <label class="field-label">Username</label>
                        <input type="text" id="newUsername" placeholder="e.g., sam.lee">
                    </div>
                </div>
                <div style="margin-bottom:10px;">
                    <label class="field-label">Full Name</label>
                    <input type="text" id="newFullName" placeholder="Sam Lee">
                </div>
                <div class="grid-2" style="gap:10px;margin-bottom:10px;">
                    <div>
                        <label class="field-label">Role</label>
                        <select id="newRole">
                            <option value="member">Employee (Member)</option>
                            <option value="admin">Administrator</option>
                        </select>
                    </div>
                    <div>
                        <label class="field-label">Primary Department</label>
                        <select id="newDept">
                            <option>Engineering</option>
                            <option>Product</option>
                            <option>Security</option>
                            <option>Finance</option>
                            <option>Executive</option>
                        </select>
                    </div>
                </div>
                <div style="margin-bottom:14px;">
                    <label class="field-label">Password</label>
                    <input type="password" id="newPass" placeholder="Min 4 characters">
                </div>
                <button class="btn-primary" onclick="addCompanyUser()">Create Account</button>
            </div>
        </div>
    `;
}

async function addCompanyUser() {
    const email = document.getElementById("newEmail").value.trim();
    const username = document.getElementById("newUsername").value.trim() || (email.includes("@") ? email.split("@")[0] : "");
    const full_name = document.getElementById("newFullName").value.trim();
    const role = document.getElementById("newRole").value;
    const department = document.getElementById("newDept").value;
    const password = document.getElementById("newPass").value;
    if (!username || !full_name || password.length < 4) {
        alert("Provide Gmail/username, full name, and a password of at least 4 characters.");
        return;
    }
    const allowed_departments = role === "admin" ? ["*"] : ["Public", department];
    try {
        await apiRequest("/api/admin/users", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, email, full_name, role, department, allowed_departments, password }),
        });
        renderUsersTab(document.getElementById("adminMainContent"));
    } catch (err) {
        alert(err.message);
    }
}

async function removeUser(username) {
    await apiRequest(`/api/admin/users/${username}`, { method: "DELETE" });
    renderUsersTab(document.getElementById("adminMainContent"));
}

async function renderAISettingsTab(container) {
    const settings = await apiRequest("/api/admin/settings");
    const sec = settings.security_telemetry || {};
    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>AI Provider, Security &amp; Encryption Configuration</h1>
                <p>Configure organization branding, AI provider, real email OTP verification (SMTP TLS), Google OAuth 2.0, and inspect AES-256-GCM encryption posture.</p>
            </div>
        </div>

        <div class="panel" style="max-width:720px;margin-bottom:18px;">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;flex-wrap:wrap;gap:8px;">
                <strong style="font-size:15px;">🔒 High-Strength Encryption &amp; Security Posture</strong>
                <span class="badge badge-green">AES-256-GCM + HKDF-SHA256 Active</span>
            </div>
            <div class="grid-3" style="gap:10px;font-size:12.5px;">
                <div class="item-card" style="margin-bottom:0;">
                    <div style="color:var(--text-muted);">Storage Cipher</div>
                    <strong>${escapeHTML(sec.cipher || "AES-256-GCM")}</strong>
                </div>
                <div class="item-card" style="margin-bottom:0;">
                    <div style="color:var(--text-muted);">Passwords &amp; Sessions</div>
                    <strong>bcrypt + SHA-256 Tokens</strong>
                </div>
                <div class="item-card" style="margin-bottom:0;">
                    <div style="color:var(--text-muted);">Bot Defense</div>
                    <strong>Single-Use SVG CAPTCHA</strong>
                </div>
                <div class="item-card" style="margin-bottom:0;">
                    <div style="color:var(--text-muted);">Encrypted Doc Summaries</div>
                    <strong>${sec.encrypted_doc_summaries ?? 0} / ${sec.total_docs ?? 0}</strong>
                </div>
                <div class="item-card" style="margin-bottom:0;">
                    <div style="color:var(--text-muted);">Encrypted Disk Files</div>
                    <strong>${sec.encrypted_disk_files ?? 0} uploads</strong>
                </div>
                <div class="item-card" style="margin-bottom:0;">
                    <div style="color:var(--text-muted);">Encrypted Chat Messages</div>
                    <strong>${sec.encrypted_chat_messages ?? 0} / ${sec.total_chat_messages ?? 0}</strong>
                </div>
            </div>
        </div>

        <div class="panel" style="max-width:720px;">
            <label class="field-label">Company Name</label>
            <input type="text" id="cfgCompany" value="${escapeHTML(settings.company_name)}" style="margin-bottom:12px;">

            <label class="field-label">AI Provider Mode</label>
            <select id="cfgProvider" style="margin-bottom:12px;">
                <option value="auto" ${settings.ai_provider === "auto" ? "selected" : ""}>Auto (Use Configured Key or Local Grounded)</option>
                <option value="gemini" ${settings.ai_provider === "gemini" ? "selected" : ""}>Google Gemini (google-genai)</option>
                <option value="openai" ${settings.ai_provider === "openai" ? "selected" : ""}>OpenAI-Compatible</option>
                <option value="grounded_local" ${settings.ai_provider === "grounded_local" ? "selected" : ""}>Local Grounded Synthesis (Zero External Calls)</option>
            </select>

            <label class="field-label">Model Name</label>
            <input type="text" id="cfgModel" value="${escapeHTML(settings.llm_model)}" style="margin-bottom:12px;">

            <label class="field-label">Gemini API Key ${settings.gemini_key_configured ? "(Encrypted & Configured)" : "(Not set)"}</label>
            <input type="password" id="cfgGeminiKey" placeholder="Leave blank to keep existing" style="margin-bottom:12px;">

            <label class="field-label">OpenAI-Compatible API Key ${settings.llm_key_configured ? "(Encrypted & Configured)" : "(Not set)"}</label>
            <input type="password" id="cfgLlmKey" placeholder="Leave blank to keep existing" style="margin-bottom:16px;">

            <hr style="border:none;border-top:1px solid var(--border);margin:16px 0;">

            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
                <strong style="font-size:14px;">✉ Original Existing Email OTP Verification (SMTP TLS)</strong>
                <span class="badge ${settings.smtp_configured ? "badge-green" : "badge-amber"}">
                    ${settings.smtp_configured ? "SMTP Configured" : "SMTP Credentials Needed"}
                </span>
            </div>
            <p style="font-size:11.5px;color:var(--text-muted);margin-bottom:10px;">
                Sends 6-digit verification codes directly to users&apos; real Gmail/work inboxes over TLS. For Gmail, use a 16-character Google App Password (encrypted with AES-256-GCM at rest).
            </p>
            <div class="grid-3" style="gap:10px;margin-bottom:10px;">
                <div>
                    <label class="field-label">SMTP Host</label>
                    <input type="text" id="cfgSmtpHost" value="${escapeHTML(settings.smtp_host || "smtp.gmail.com")}">
                </div>
                <div>
                    <label class="field-label">SMTP Port</label>
                    <input type="text" id="cfgSmtpPort" value="${escapeHTML(settings.smtp_port || "587")}">
                </div>
                <div>
                    <label class="field-label">OTP Requirement</label>
                    <select id="cfgRequireEmailVerify">
                        <option value="auto" ${settings.require_email_verification === "auto" ? "selected" : ""}>Auto (Enforce if SMTP set)</option>
                        <option value="true" ${settings.require_email_verification === "true" ? "selected" : ""}>Always Required</option>
                        <option value="false" ${settings.require_email_verification === "false" ? "selected" : ""}>Optional</option>
                    </select>
                </div>
            </div>
            <div class="grid-2" style="gap:10px;margin-bottom:10px;">
                <div>
                    <label class="field-label">Sender Gmail / SMTP User</label>
                    <input type="email" id="cfgSmtpUser" value="${escapeHTML(settings.smtp_user || "")}" placeholder="yourteam@gmail.com">
                </div>
                <div>
                    <label class="field-label">SMTP / Gmail App Password ${settings.smtp_password_configured ? "(Encrypted & Saved)" : "(Not set)"}</label>
                    <input type="password" id="cfgSmtpPass" placeholder="Leave blank to keep existing">
                </div>
            </div>
            <label class="field-label">Sender Display Email (Optional)</label>
            <input type="email" id="cfgSmtpFrom" value="${escapeHTML(settings.smtp_from || "")}" placeholder="Defaults to SMTP User" style="margin-bottom:16px;">

            <hr style="border:none;border-top:1px solid var(--border);margin:16px 0;">

            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
                <strong style="font-size:14px;">Gmail Web / Google OAuth 2.0 Login</strong>
                <span class="badge ${settings.google_oauth_configured ? "badge-green" : "badge-amber"}">
                    ${settings.google_oauth_configured ? "OAuth Configured" : "Client ID Required"}
                </span>
            </div>
            <label class="field-label">Google OAuth Web Client ID</label>
            <input type="text" id="cfgGoogleClientId" value="${escapeHTML(settings.google_client_id || "")}" placeholder="1234567890-abcdefg.apps.googleusercontent.com" style="margin-bottom:8px;">
            <p style="font-size:11.5px;color:var(--text-muted);margin-bottom:12px;">
                Add <code>http://127.0.0.1:8000</code> &amp; <code>http://localhost:8000</code> as Authorized JavaScript origins in Google Cloud Console.
            </p>

            <label class="field-label">Authorized Admin Gmail Addresses (comma-separated)</label>
            <input type="text" id="cfgGoogleAdmins" value="${escapeHTML(settings.google_admin_emails || "admin@gmail.com")}" placeholder="admin@gmail.com, lead@gmail.com" style="margin-bottom:16px;">

            <div style="display:flex;gap:10px;flex-wrap:wrap;">
                <button class="btn-primary" onclick="saveAdminSettings()">Save Configuration</button>
                <button class="btn-secondary" onclick="reseedDemo()">Refresh Sample Records</button>
            </div>
            <div id="adminCfgMsg" style="margin-top:12px;"></div>
        </div>
    `;
}

async function saveAdminSettings() {
    const msg = document.getElementById("adminCfgMsg");
    try {
        await apiRequest("/api/admin/settings", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                company_name: document.getElementById("cfgCompany").value,
                ai_provider: document.getElementById("cfgProvider").value,
                llm_model: document.getElementById("cfgModel").value,
                gemini_api_key: document.getElementById("cfgGeminiKey").value || null,
                llm_api_key: document.getElementById("cfgLlmKey").value || null,
                smtp_host: document.getElementById("cfgSmtpHost").value,
                smtp_port: document.getElementById("cfgSmtpPort").value,
                smtp_user: document.getElementById("cfgSmtpUser").value,
                smtp_password: document.getElementById("cfgSmtpPass").value || null,
                smtp_from: document.getElementById("cfgSmtpFrom").value,
                require_email_verification: document.getElementById("cfgRequireEmailVerify").value,
                google_client_id: document.getElementById("cfgGoogleClientId").value,
                google_admin_emails: document.getElementById("cfgGoogleAdmins").value,
            }),
        });
        __googleOAuthConfig = null;
        msg.innerHTML = `<span class="badge badge-green">Configuration saved &amp; secrets encrypted!</span>`;
        setTimeout(() => renderAdminShell(), 600);
    } catch (err) {
        msg.innerHTML = `<span class="badge badge-red">${escapeHTML(err.message)}</span>`;
    }
}

async function reseedDemo() {
    const res = await apiRequest("/api/admin/seed-demo", { method: "POST" });
    alert(`Seeded ${res.seeded} company records (total: ${res.total}).`);
    renderAdminShell();
}

async function renderConflictAuditTab(container) {
    const [confRes, decRes] = await Promise.all([
        apiRequest("/api/conflicts"),
        apiRequest("/api/decisions"),
    ]);
    const conflicts = confRes.conflicts || [];
    const decisions = decRes.decisions || [];

    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>Policy Conflict Audit & Decision Registry</h1>
                <p>Resolve contradictory organizational policies and audit decision reasoning across all departments.</p>
            </div>
        </div>

        <div class="panel">
            <h2>Cross-Document Conflicts (${conflicts.length})</h2>
            <p class="panel-sub">Shows both source documents side-by-side without silently picking a winner.</p>
            ${conflicts.map((c) => `
                <div class="item-card" style="border-color:${c.resolved ? "var(--border)" : "rgba(239,68,68,0.45)"};">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:8px;">
                        <div>
                            <strong>⚖ ${escapeHTML(c.topic)}</strong>
                            <span class="badge badge-purple" style="margin-left:6px;">${escapeHTML(c.conflict_type || "policy")}</span>
                            <span class="badge ${c.severity === "high" ? "badge-red" : "badge-amber"}" style="margin-left:6px;">${escapeHTML(c.severity.toUpperCase())}</span>
                            ${c.resolved ? `<span class="badge badge-green" style="margin-left:6px;">Reviewed / Resolved</span>` : ""}
                        </div>
                        ${!c.resolved ? `<button class="btn-secondary btn-sm" onclick="markConflictResolved(${c.id})">Mark Reviewed</button>` : ""}
                    </div>
                    <p style="font-size:13px;color:var(--text-secondary);margin-bottom:10px;">${escapeHTML(c.description)}</p>
                    <div class="grid-2" style="gap:12px;">
                        <div class="source-chip" style="margin-top:0;"><strong>${escapeHTML(c.doc_a_title)}</strong> (${escapeHTML(c.doc_a_date)})<div>${escapeHTML(c.doc_a_excerpt)}...</div></div>
                        <div class="source-chip" style="margin-top:0;border-left-color:var(--danger);"><strong>${escapeHTML(c.doc_b_title)}</strong> (${escapeHTML(c.doc_b_date)})<div>${escapeHTML(c.doc_b_excerpt)}...</div></div>
                    </div>
                </div>
            `).join("")}
        </div>

        <div class="panel">
            <h2>Decision DNA Registry (${decisions.length})</h2>
            ${renderDecisionDnaListHTML(decisions)}
        </div>
    `;
}

async function markConflictResolved(id) {
    await apiRequest(`/api/conflicts/${id}/resolve`, { method: "POST" });
    renderConflictAuditTab(document.getElementById("adminMainContent"));
}

async function renderAdminVaultTab(container) {
    const docsRes = await apiRequest("/api/documents");
    const docs = docsRes.documents || [];
    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>Full Knowledge Vault & Ingestion</h1>
                <p>Admin view across every department's uploaded files, live captures, and vector chunks.</p>
            </div>
        </div>
        ${renderIngestFormsHTML()}
        <div class="panel">
            <h2>All Company Records (${docs.length})</h2>
            ${renderDocumentsTableHTML(docs, () => true)}
        </div>
    `;
}

async function submitLiveText() {
    const title = document.getElementById("textTitle").value.trim();
    const project = document.getElementById("textProject").value.trim();
    const source_type = document.getElementById("textSourceType").value;
    const access_level = document.getElementById("textAccess").value;
    const content = document.getElementById("textBody").value.trim();
    const status = document.getElementById("textIngestStatus");

    if (!title || content.length < 10) {
        status.innerHTML = `<span class="badge badge-red">Provide a title and at least 10 characters.</span>`;
        return;
    }
    const res = await apiRequest("/api/ingest/text", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
            title, project, source_type,
            department: access_level === "Public" ? "Engineering" : access_level,
            access_level, content,
        }),
    });
    status.innerHTML = `<span class="badge badge-green">Ingested ${res.chunks_added} chunks & ${res.decisions_extracted} decision(s).</span>`;
    setTimeout(() => renderAdminVaultTab(document.getElementById("adminMainContent")), 700);
}

async function uploadIngestFiles() {
    const input = document.getElementById("ingestFileInput");
    const status = document.getElementById("fileIngestStatus");
    if (!input.files.length) return;
    const fd = new FormData();
    for (const f of input.files) fd.append("files", f);
    fd.append("project", document.getElementById("fileProject").value.trim() || "Core-Operations");
    const access = document.getElementById("fileAccess").value;
    fd.append("access_level", access);
    fd.append("department", access === "Public" ? "Engineering" : access);
    const res = await apiRequest("/api/ingest/files", { method: "POST", body: fd });
    status.innerHTML = `<span class="badge badge-green">Uploaded ${res.files_processed} file(s).</span>`;
    setTimeout(() => renderAdminVaultTab(document.getElementById("adminMainContent")), 700);
}

async function removeDoc(docId) {
    await apiRequest(`/api/documents/${docId}`, { method: "DELETE" });
    renderAdminVaultTab(document.getElementById("adminMainContent"));
}

async function renderAnalyticsTab(container) {
    const a = await apiRequest("/api/analytics");
    const maxDept = Math.max(1, ...Object.values(a.byDepartment || {}));

    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>Intelligence Analytics & RAG Evaluation</h1>
                <p>Monitor organizational coverage, Retrieval Relevance, Citation Correctness, Unsupported-Answer Handling, and Knowledge Gaps.</p>
            </div>
            <button class="btn-primary" onclick="runEvalSuiteUI()">▶ Run Live RAG Evaluation Suite</button>
        </div>
        <div class="kpi-grid">
            <div class="kpi-card"><div class="kpi-label">Total Queries</div><div class="kpi-value">${a.totalQueries}</div></div>
            <div class="kpi-card"><div class="kpi-label">Retrieval Relevance</div><div class="kpi-value" style="color:#60a5fa;">${Math.round((a.avgRetrievalRelevance || 0) * 100)}%</div></div>
            <div class="kpi-card"><div class="kpi-label">Citation Correctness</div><div class="kpi-value" style="color:#4ade80;">${Math.round((a.avgCitationCorrectness || 0) * 100)}%</div></div>
            <div class="kpi-card"><div class="kpi-label">Mean Grounding</div><div class="kpi-value" style="color:#4ade80;">${Math.round((a.avgGroundingScore || 0) * 100)}%</div></div>
            <div class="kpi-card"><div class="kpi-label">Knowledge Gaps</div><div class="kpi-value" style="color:#f87171;">${(a.knowledgeGaps || []).length}</div></div>
        </div>
        <div id="evalSuiteResults"></div>
        ${renderActivityChartsHTML(a)}
        <div class="panel">
            <h2>Department Coverage</h2>
            ${Object.entries(a.byDepartment || {}).map(([k, v]) => `
                <div class="bar-row">
                    <div style="display:flex;justify-content:space-between;font-size:12.5px;"><span>${escapeHTML(k)}</span><strong>${v} docs</strong></div>
                    <div class="bar-track"><div class="bar-fill" style="width:${(v / maxDept) * 100}%;"></div></div>
                </div>
            `).join("")}
        </div>
        <div class="panel">
            <h2>Logged Knowledge Gaps & Recent Evaluations</h2>
            ${(a.knowledgeGaps || []).length ? a.knowledgeGaps.map((g) => `<div class="item-card"><strong>Gap:</strong> ${escapeHTML(g.query)} (${escapeHTML(g.department)})</div>`).join("") : `<p style="color:var(--text-muted);margin-bottom:10px;">No knowledge gaps detected yet.</p>`}
            ${(a.recentQueries || []).map((q) => `<div class="item-card"><strong>${escapeHTML(q.query)}</strong> · Grounding: <span class="badge badge-blue">${Math.round(q.grounding_score * 100)}%</span> · Citations: <span class="badge badge-green">${Math.round((q.citation_correctness || 0) * 100)}%</span> · ${escapeHTML(q.response_mode)}</div>`).join("")}
        </div>
    `;
}

async function runEvalSuiteUI() {
    const out = document.getElementById("evalSuiteResults");
    out.innerHTML = `<div class="panel"><p style="color:#fbbf24;">Running automated RAG evaluation probes...</p></div>`;
    const res = await apiRequest("/api/evaluate/suite", { method: "POST" });
    const a = await apiRequest("/api/analytics");
    const kpis = document.querySelectorAll("#adminMainContent .kpi-card .kpi-value");
    if (kpis.length >= 5) {
        kpis[0].textContent = a.totalQueries;
        kpis[1].textContent = `${Math.round((a.avgRetrievalRelevance || 0) * 100)}%`;
        kpis[2].textContent = `${Math.round((a.avgCitationCorrectness || 0) * 100)}%`;
        kpis[3].textContent = `${Math.round((a.avgGroundingScore || 0) * 100)}%`;
        kpis[4].textContent = (a.knowledgeGaps || []).length;
    }
    out.innerHTML = `
        <div class="panel">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
                <h2>RAG Evaluation Suite Results</h2>
                <span class="badge ${res.pass_rate === 1 ? "badge-green" : "badge-amber"}">Passed ${res.passed_cases}/${res.total_cases} (${Math.round(res.pass_rate * 100)}%)</span>
            </div>
            <div class="table-wrap">
                <table>
                    <thead><tr><th>Test Case</th><th>Hits</th><th>Relevance</th><th>Citations</th><th>Unsupported Handled</th><th>Status</th></tr></thead>
                    <tbody>
                        ${res.cases.map((c) => `
                            <tr>
                                <td><strong>${escapeHTML(c.case)}</strong><br><span style="font-size:11px;color:var(--text-muted);">${escapeHTML(c.query)}</span></td>
                                <td>${c.hit_count}</td>
                                <td>${Math.round(c.retrieval_relevance * 100)}%</td>
                                <td>${Math.round(c.citation_correctness * 100)}%</td>
                                <td>${c.unsupported_handled ? "Yes" : "No"}</td>
                                <td><span class="badge ${c.passed ? "badge-green" : "badge-red"}">${c.passed ? "PASS" : "FAIL"}</span></td>
                            </tr>
                        `).join("")}
                    </tbody>
                </table>
            </div>
        </div>
    `;
}

function renderArchitectureTab(container) {
    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>Architecture, AI Evaluation & Cloud Readiness</h1>
                <p>Technical design, model governance, and deployment architecture.</p>
            </div>
        </div>
        <div class="grid-2">
            <div class="panel">
                <h2>Separated Web Architecture</h2>
                <p style="font-size:13px;color:var(--text-secondary);">
                    <strong>Employee Web</strong> (<code>/</code>) and <strong>Admin Control Plane</strong> (<code>/admin</code>) run as isolated frontend applications with independent session tokens (<code>echo_user_token</code> vs <code>echo_admin_token</code>) backed by RBAC-enforced FastAPI APIs.
                </p>
            </div>
            <div class="panel">
                <h2>AI & Evaluation Pipeline</h2>
                <p style="font-size:13px;color:var(--text-secondary);">
                    Supports Google Gemini, OpenAI-compatible models, and zero-key Local Grounded Synthesis. Every answer is scored for citation density and lexical grounding before logging to Analytics.
                </p>
            </div>
        </div>
    `;
}
