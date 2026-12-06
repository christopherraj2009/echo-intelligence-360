const USER_TOKEN_KEY = "echo_user_token";

const userState = {
    user: null,
    companyName: "NexusCore Technologies",
    aiProvider: "grounded_local",
    activeTab: "home",
    stats: null,
    currentSessionId: null,
    chatMessages: [],
    conversations: [],
    pendingQuestion: null,
    pendingDiscovery: null,
};

const apiRequest = createApiClient(USER_TOKEN_KEY, (msg) => renderUserLogin(msg));

window.onload = async () => {
    const token = localStorage.getItem(USER_TOKEN_KEY);
    if (token) {
        try {
            const me = await apiRequest("/api/auth/me");
            userState.user = me.user;
            userState.companyName = me.company_name;
            userState.aiProvider = me.ai_provider;
            renderUserShell();
            return;
        } catch {
            localStorage.removeItem(USER_TOKEN_KEY);
        }
    }
    renderUserLogin();
};

function renderUserLogin(message = "") {
    const root = document.getElementById("appRoot");
    root.innerHTML = `
        <div class="auth-wrapper">
            <div class="auth-split">
                <div class="auth-hero">
                    ${renderHeroConstellationSVG("#60a5fa", "#a855f7")}
                    <div class="live-pill"><span class="live-dot"></span> Company Knowledge Memory</div>
                    <h1>Every decision, fix, and team insight—right when you need it.</h1>
                    <p class="lead">
                        Sign in with your team account to search across project history, uncover past solutions, and trace how decisions evolved.
                    </p>
                    <div class="feature-list">
                        <div class="feature-row">
                            <div class="feature-icon">✦</div>
                            <div>
                                <strong style="font-size:13.5px;">Echo Radar Discovery</strong>
                                <div style="font-size:12px;color:var(--text-secondary);">Surfaces solutions other teams documented months ago before you repeat work.</div>
                            </div>
                        </div>
                        <div class="feature-row">
                            <div class="feature-icon">🧬</div>
                            <div>
                                <strong style="font-size:13.5px;">Decision DNA & Context</strong>
                                <div style="font-size:12px;color:var(--text-secondary);">Captures why choices were made, supporting evidence, and alternatives considered.</div>
                            </div>
                        </div>
                        <div class="feature-row">
                            <div class="feature-icon">🕸</div>
                            <div>
                                <strong style="font-size:13.5px;">Source-Backed Answers</strong>
                                <div style="font-size:12px;color:var(--text-secondary);">Every response cites original company files scoped to your department access.</div>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="auth-card">
                    <div style="display:flex;justify-content:space-between;align-items:center;">
                        <div>
                            <div class="brand-logo">ECHO<span>.</span> WORKSPACE</div>
                            <p style="color:var(--text-secondary);font-size:12.5px;margin-top:2px;">
                                Team Knowledge & Memory Workspace
                            </p>
                        </div>
                        <span class="gmail-badge"><strong style="color:#ea4335;">G</strong> Gmail Sign-In</span>
                    </div>

                    <div class="auth-tabs">
                        <button type="button" class="auth-tab active" id="tabSignIn" onclick="switchAuthTab('signin')">Sign in with Gmail</button>
                        <button type="button" class="auth-tab" id="tabRegister" onclick="switchAuthTab('register')">Create Gmail Account</button>
                    </div>

                    <div id="authSignInPane">
                        <div style="margin-bottom:14px;">
                            <label class="field-label">Gmail Address (or Username)</label>
                            <input type="email" id="loginUser" placeholder="name@gmail.com" autocomplete="email">
                        </div>

                        <div style="margin-bottom:14px;">
                            <label class="field-label">Password</label>
                            <div class="password-wrap">
                                <input type="password" id="loginPass" placeholder="Enter your password" autocomplete="current-password">
                                <button type="button" class="eye-btn" title="Show or hide password" onclick="togglePasswordVisibility('loginPass', this)">👁</button>
                            </div>
                        </div>

                        ${renderCaptchaWidgetHTML("userLogin")}

                        <button class="btn-primary" style="width:100%;padding:12px;" onclick="submitUserLogin()">
                            Sign in with Gmail
                        </button>
                    </div>

                    <div id="authRegisterPane" style="display:none;">
                        <div style="margin-bottom:11px;">
                            <label class="field-label">Original Existing Email ID (for Verification)</label>
                            <input type="email" id="regEmail" placeholder="yourname@gmail.com" autocomplete="email">
                        </div>
                        <div class="grid-2" style="gap:10px;margin-bottom:11px;">
                            <div>
                                <label class="field-label">Full Name</label>
                                <input type="text" id="regName" placeholder="Full Name">
                            </div>
                            <div>
                                <label class="field-label">Department</label>
                                <select id="regDept">
                                    <option>Engineering</option>
                                    <option>Product</option>
                                    <option>Security</option>
                                    <option>Finance</option>
                                </select>
                            </div>
                        </div>
                        <div style="margin-bottom:12px;">
                            <label class="field-label">Create Password</label>
                            <div class="password-wrap">
                                <input type="password" id="regPass" placeholder="Min 4 characters">
                                <button type="button" class="eye-btn" title="Show or hide password" onclick="togglePasswordVisibility('regPass', this)">👁</button>
                            </div>
                        </div>
                        ${renderCaptchaWidgetHTML("userReg")}
                        <div class="otp-row">
                            <div>
                                <label class="field-label">Email Verification OTP (6 digits)</label>
                                <input type="text" id="regOtp" placeholder="Enter 6-digit code" maxlength="6" autocomplete="one-time-code">
                            </div>
                            <button type="button" class="btn-secondary btn-sm" style="height:40px;" onclick="sendEmailOtpHelper({emailInputId:'regEmail', captchaPrefix:'userReg', purpose:'register', msgId:'loginMsg', btnEl:this})">
                                ✉ Send OTP
                            </button>
                        </div>
                        <button class="btn-primary" style="width:100%;padding:12px;" onclick="submitUserRegister()">
                            Verify &amp; Sign In
                        </button>
                    </div>

                    <div id="loginMsg"${message ? ` style="margin-top:12px;"` : ""}>
                        ${message ? `<div class="badge badge-amber" style="width:100%;padding:9px 12px;border-radius:8px;">${escapeHTML(message)}</div>` : ""}
                    </div>

                    ${renderGoogleAuthBlock("userGoogleAuth", "Continue with Google (Gmail)")}

                    <div style="text-align:center;margin-top:18px;padding-top:14px;border-top:1px solid var(--border);">
                        <a class="portal-switch-link" href="/home">← Back to Echo Home (/home)</a>
                    </div>
                </div>
            </div>
        </div>
    `;
    refreshCaptchaWidget("userLogin");
    refreshCaptchaWidget("userReg");
    initGoogleOAuthWidget({
        containerId: "userGoogleAuth",
        msgId: "loginMsg",
        portal: "member",
        tokenKey: USER_TOKEN_KEY,
        redirectUrl: "/user",
    });
}

function switchAuthTab(mode) {
    const isReg = mode === "register";
    document.getElementById("authSignInPane").style.display = isReg ? "none" : "block";
    document.getElementById("authRegisterPane").style.display = isReg ? "block" : "none";
    document.getElementById("tabSignIn").classList.toggle("active", !isReg);
    document.getElementById("tabRegister").classList.toggle("active", isReg);
    const msgEl = document.getElementById("loginMsg");
    if (msgEl) { msgEl.innerHTML = ""; msgEl.style.marginTop = "0"; }
}

async function submitUserRegister() {
    const email = document.getElementById("regEmail").value.trim();
    const full_name = document.getElementById("regName").value.trim();
    const department = document.getElementById("regDept").value;
    const password = document.getElementById("regPass").value;
    const otp_code = document.getElementById("regOtp")?.value?.trim() || "";
    const { captcha_id, captcha_answer } = getCaptchaPayload("userReg");
    const msgEl = document.getElementById("loginMsg");
    if (!email || !full_name || password.length < 4 || !captcha_answer) {
        msgEl.style.marginTop = "12px";
        msgEl.innerHTML = `<div class="badge badge-red" style="width:100%;padding:9px 12px;border-radius:8px;">Enter your email, name, password (min 4 chars), and CAPTCHA code.</div>`;
        return;
    }
    try {
        const res = await apiRequest("/api/auth/register", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ email, full_name, department, password, otp_code: otp_code || null, captcha_id, captcha_answer }),
        });
        localStorage.setItem(USER_TOKEN_KEY, res.token);
        userState.user = res.user;
        userState.activeTab = "home";
        renderUserShell();
    } catch (err) {
        msgEl.style.marginTop = "12px";
        msgEl.innerHTML = `<div class="badge badge-red" style="width:100%;padding:9px 12px;border-radius:8px;">${escapeHTML(err.message)}</div>`;
        refreshCaptchaWidget("userReg");
    }
}

async function submitUserLogin() {
    const username = document.getElementById("loginUser").value.trim();
    const password = document.getElementById("loginPass").value;
    const { captcha_id, captcha_answer } = getCaptchaPayload("userLogin");
    const msgEl = document.getElementById("loginMsg");

    if (!username || !password || !captcha_answer) {
        msgEl.style.marginTop = "12px";
        msgEl.innerHTML = `<div class="badge badge-red" style="width:100%;padding:9px 12px;border-radius:8px;">Enter your email/username, password, and Security CAPTCHA code.</div>`;
        return;
    }
    try {
        const res = await apiRequest("/api/auth/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username, password, portal: "member", captcha_id, captcha_answer }),
        });
        localStorage.setItem(USER_TOKEN_KEY, res.token);
        userState.user = res.user;
        userState.activeTab = "home";
        renderUserShell();
    } catch (err) {
        msgEl.style.marginTop = "12px";
        msgEl.innerHTML = `<div class="badge badge-red" style="width:100%;padding:9px 12px;border-radius:8px;">${escapeHTML(err.message)}</div>`;
        refreshCaptchaWidget("userLogin");
    }
}

async function handleUserLogout() {
    try {
        await apiRequest("/api/auth/logout", { method: "POST" });
    } catch {}
    localStorage.removeItem(USER_TOKEN_KEY);
    userState.user = null;
    userState.currentSessionId = null;
    userState.chatMessages = [];
    window.location.href = "/home";
}

async function renderUserShell() {
    const stats = await apiRequest("/api/stats");
    userState.stats = stats;
    userState.companyName = stats.companyName;
    userState.aiProvider = stats.aiProvider;
    const u = userState.user;

    const navItems = [
        { id: "home", label: "Workspace Home", icon: "◈" },
        { id: "ask", label: "Ask Memory (Chat)", icon: "💬" },
        { id: "discover", label: "Echo Radar", icon: "✦", badge: stats.pendingRadarCount || 0 },
        { id: "contribute", label: "Vault, PDF & OCR", icon: "📥" },
        { id: "decisions", label: "Decision DNA & Timeline", icon: "🧬" },
        { id: "graph", label: "Knowledge Graph", icon: "🕸" },
        { id: "adoption", label: "Adoption AI Setup", icon: "🚀" },
    ];

    document.getElementById("appRoot").innerHTML = renderHamburgerShell({
        brandHTML: "ECHO<span>.</span>",
        companyName: userState.companyName,
        badgeClass: "badge-blue",
        portalBadgesHTML: `<span class="badge badge-blue">Employee Workspace</span>`,
        navGroupLabel: "My Knowledge Tools",
        navItems,
        activeTab: userState.activeTab,
        onSelectTabFn: "switchUserTab",
        user: u,
        onLogoutFn: "handleUserLogout",
        mainId: "userMainContent",
        topRightHTML: `<button class="btn-secondary btn-sm" onclick="switchUserTab('ask')">💬 Quick Ask</button>`,
    });

    loadUserTab(userState.activeTab);
}

function switchUserTab(tabId) {
    userState.activeTab = tabId;
    renderUserShell();
}

async function loadUserTab(tabId) {
    const container = document.getElementById("userMainContent");
    if (!container) return;
    if (tabId === "home") return renderUserHome(container);
    if (tabId === "ask") return renderAskView(container);
    if (tabId === "discover") return renderDiscoverView(container);
    if (tabId === "contribute") return renderContributeView(container);
    if (tabId === "decisions") return renderDecisionsAndTimeline(container);
    if (tabId === "graph") return renderGraphView(container);
    if (tabId === "adoption") return renderUserAdoptionTab(container);
}

async function renderUserHome(container) {
    const s = userState.stats;
    let briefing = null;
    try {
        briefing = await apiRequest("/api/ai/briefing");
    } catch {}

    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>Welcome back, ${escapeHTML(userState.user.full_name)}</h1>
                <p>Personalized company memory scoped to your clearance: <strong>${escapeHTML(userState.user.allowed_departments.join(", "))}</strong>.</p>
            </div>
            <div style="display:flex;gap:10px;">
                <button class="btn-secondary" onclick="switchUserTab('contribute')">+ Share Note / File</button>
                <button class="btn-primary" onclick="switchUserTab('ask')">💬 Ask AI</button>
            </div>
        </div>

        <div class="ai-briefing-card">
            <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:8px;">
                <div style="display:flex;align-items:center;gap:8px;">
                    <span class="live-dot"></span>
                    <strong style="font-size:15px;">✦ ${escapeHTML(briefing ? briefing.greeting : "AI Memory Copilot")}</strong>
                </div>
                <span class="badge badge-blue">${escapeHTML(briefing ? `${briefing.provider} · ${briefing.model}` : "Grounded AI")}</span>
            </div>
            ${briefing ? `
                <ul style="padding-left:18px;font-size:13px;color:var(--text-primary);display:grid;gap:4px;">
                    ${briefing.highlights.map((h) => `<li>${escapeHTML(h)}</li>`).join("")}
                </ul>
            ` : ""}
            <div class="ai-command-bar">
                <span>🔍</span>
                <input type="text" id="homeQuickAsk" placeholder="Ask Echo AI anything across your team's decisions, incidents, or docs..." onkeydown="if(event.key==='Enter' && this.value.trim()) quickAsk(this.value.trim())">
                <button class="btn-secondary btn-sm" title="Voice input" onclick="startVoiceInput('homeQuickAsk')">🎤</button>
                <button class="btn-primary btn-sm" onclick="const v=document.getElementById('homeQuickAsk').value.trim(); if(v) quickAsk(v);">Ask AI</button>
            </div>
            <div class="suggestion-pills">
                <button class="suggestion-pill" onclick="quickAsk('Why was the PostgreSQL 16 migration postponed in Q2, and what changed in Q3?')">Why was PG 16 migration postponed & later approved?</button>
                <button class="suggestion-pill" onclick="quickDiscover('Billing-Engine PostgreSQL CPU is spiking to 90% with slow invoice queries and direct connection queuing during peak traffic. Should we upgrade RDS instance size?', 'Billing-Engine')">Check past fixes for Billing-Engine latency</button>
                <button class="suggestion-pill" onclick="quickAsk('Is TLS 1.2 or Legacy API v1 still allowed for partner webhooks?')">Check TLS 1.2 / API v1 guidance</button>
            </div>
        </div>

        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-head"><span class="kpi-label">Accessible Documents</span><span class="kpi-icon">📄</span></div>
                <div class="kpi-value">${s.documentCount}</div>
                <div class="kpi-sub">Across ${s.projectCount} projects</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-head"><span class="kpi-label">Active Decisions</span><span class="kpi-icon">🧬</span></div>
                <div class="kpi-value">${s.activeDecisionCount}</div>
                <div class="kpi-sub">${s.decisionCount} total recorded</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-head"><span class="kpi-label">Proactive Alerts</span><span class="kpi-icon">✦</span></div>
                <div class="kpi-value">${(s.alerts || []).length}</div>
                <div class="kpi-sub">Matches & updates for your team</div>
            </div>
        </div>

        <div class="grid-2">
            <div class="panel">
                <h2>Relevant Alerts for Your Department</h2>
                <p class="panel-sub">Cross-project knowledge and decision updates relevant to your access scope.</p>
                ${renderAlertsListHTML(s.alerts)}
            </div>

            <div class="panel">
                <h2>Common Team Questions</h2>
                <p class="panel-sub">Start with a frequent cross-team lookup or check whether another team already solved an issue.</p>

                <div class="item-card">
                    <strong>💬 Decision History</strong>
                    <p style="font-size:12.5px;color:var(--text-secondary);margin:6px 0 10px;">
                        "Why was the PostgreSQL 16 migration postponed in Q2, and what changed in Q3?"
                    </p>
                    <button class="btn-primary btn-sm" onclick="quickAsk('Why was the PostgreSQL 16 migration postponed in Q2, and what changed in Q3?')">Ask Now →</button>
                </div>

                <div class="item-card">
                    <strong>✦ Find Past Fixes</strong>
                    <p style="font-size:12.5px;color:var(--text-secondary);margin:6px 0 10px;">
                        Billing-Engine is seeing PostgreSQL CPU at 90% and slow invoice queries. Check if another team solved this.
                    </p>
                    <button class="btn-primary btn-sm" onclick="quickDiscover('Billing-Engine PostgreSQL CPU is spiking to 90% with slow invoice queries and direct connection queuing during peak traffic. Should we upgrade RDS instance size?', 'Billing-Engine')">Find Past Fix →</button>
                </div>
            </div>
        </div>
    `;
}

async function reviewRadarAlert(alertId, status) {
    await apiRequest(`/api/radar/${alertId}/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status }),
    });
    renderUserShell();
}

function quickAsk(question) {
    userState.activeTab = "ask";
    userState.pendingQuestion = question;
    renderUserShell();
}

function quickDiscover(problem, project) {
    userState.activeTab = "discover";
    userState.pendingDiscovery = { problem, project };
    renderUserShell();
}

async function renderAskView(container) {
    const [convsRes, docsRes] = await Promise.all([
        apiRequest("/api/conversations"),
        apiRequest("/api/documents"),
    ]);
    userState.conversations = convsRes.conversations || [];
    const projects = [...new Set((docsRes.documents || []).map((d) => d.project))];

    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>Ask Organizational Memory</h1>
                <p>Natural-language Q&A with multi-turn follow-ups, [S#] citations, and groundedness verification.</p>
            </div>
            <button class="btn-secondary" onclick="startNewChat()">+ New Thread</button>
        </div>

        <div class="chat-layout">
            <div class="panel" style="padding:14px;margin-bottom:0;">
                <div style="font-size:12px;font-weight:700;color:var(--text-muted);margin-bottom:10px;">MY CONVERSATIONS</div>
                ${userState.conversations.length === 0 ? `<p style="font-size:12px;color:var(--text-muted);">No threads yet.</p>` : userState.conversations.map((c) => `
                    <div class="item-card" style="padding:9px;cursor:pointer;border-color:${userState.currentSessionId === c.session_id ? "var(--accent)" : "var(--border)"};" onclick="loadConversation('${c.session_id}')">
                        <div style="font-size:12px;font-weight:600;">${escapeHTML(c.title)}</div>
                    </div>
                `).join("")}
            </div>

            <div class="panel" style="margin-bottom:0;display:flex;flex-direction:column;min-height:520px;">
                <div style="display:flex;gap:10px;margin-bottom:14px;align-items:center;flex-wrap:wrap;">
                    <select id="askProjectFilter" style="max-width:240px;">
                        <option value="">All Accessible Projects</option>
                        ${projects.map((p) => `<option value="${escapeHTML(p)}">${escapeHTML(p)}</option>`).join("")}
                    </select>
                    <span style="font-size:12px;color:var(--text-muted);">Ask follow-ups like "Who owns that rollback plan?"</span>
                </div>

                <div class="chat-history-box" id="chatMessagesBox" style="flex:1;">
                    ${renderChatMessagesHTML()}
                </div>

                <div style="display:flex;gap:10px;margin-top:14px;padding-top:14px;border-top:1px solid var(--border);">
                    <input type="text" id="askInput" placeholder="Ask a question about projects, incidents, or decisions..." onkeydown="if(event.key==='Enter') sendQuestion()">
                    <button class="btn-secondary" title="Voice input" onclick="startVoiceInput('askInput')">🎤</button>
                    <button class="btn-primary" onclick="sendQuestion()">Ask Echo</button>
                </div>
            </div>
        </div>
    `;

    if (userState.pendingQuestion) {
        const q = userState.pendingQuestion;
        userState.pendingQuestion = null;
        document.getElementById("askInput").value = q;
        sendQuestion();
    }
}

function renderChatMessagesHTML() {
    if (!userState.chatMessages.length) {
        return `<div style="text-align:center;padding:60px 20px;color:var(--text-muted);">Ask any question about ${escapeHTML(userState.companyName)}'s decisions, incidents, or policies.</div>`;
    }
    return userState.chatMessages.map((m) => {
        if (m.role === "user") {
            return `<div class="chat-bubble user"><strong>You</strong><div style="margin-top:4px;">${escapeHTML(m.content)}</div></div>`;
        }
        const ev = m.evaluation || {};
        const confClass = ev.confidence === "High" ? "badge-green" : ev.confidence === "Medium" ? "badge-amber" : "badge-red";
        const sources = m.sources || [];
        return `
            <div class="chat-bubble assistant">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
                    <strong>Echo Memory AI</strong>
                    <div style="display:flex;gap:6px;flex-wrap:wrap;">
                        ${ev.confidence ? `<span class="badge ${confClass}">Confidence: ${escapeHTML(ev.confidence)} (${Math.round((ev.grounding_score || 0) * 100)}% grounded)</span>` : ""}
                        ${ev.retrieval_relevance != null ? `<span class="badge badge-purple">Relevance: ${Math.round(ev.retrieval_relevance * 100)}%</span>` : ""}
                        ${ev.citation_correctness != null ? `<span class="badge badge-green">Citations: ${Math.round(ev.citation_correctness * 100)}%</span>` : ""}
                        ${m.response_mode ? `<span class="badge badge-blue">${escapeHTML(m.response_mode)}</span>` : ""}
                    </div>
                </div>
                <div>${formatAnswerHTML(m.content)}</div>
                ${sources.length ? `
                    <div style="margin-top:12px;">
                        <div style="font-size:11px;color:var(--text-muted);font-weight:700;margin-bottom:4px;">SOURCES (${sources.length})</div>
                        ${sources.map((s) => `
                            <div class="source-chip">
                                <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;">
                                    <span><strong>${escapeHTML(s.id)} ${escapeHTML(s.title)}</strong> · ${escapeHTML(s.project)} (${escapeHTML(s.doc_date)})</span>
                                    <div style="display:flex;gap:6px;align-items:center;">
                                        <span class="badge ${s.status === "superseded" ? "badge-amber" : "badge-green"}">${escapeHTML(s.status || "active")}</span>
                                        ${s.doc_id ? `<button class="btn-secondary btn-sm" style="padding:2px 8px;font-size:11px;" onclick="viewDocumentModal('${s.doc_id}')">📄 View</button>` : ""}
                                    </div>
                                </div>
                                <div style="margin-top:4px;">"${escapeHTML(s.content.slice(0, 220))}${s.content.length > 220 ? "..." : ""}"</div>
                            </div>
                        `).join("")}
                    </div>
                ` : ""}
                ${(m.follow_up_suggestions && m.follow_up_suggestions.length) ? `
                    <div class="suggestion-pills" style="margin-top:12px;">
                        ${m.follow_up_suggestions.map((sug) => `
                            <button class="suggestion-pill" onclick="document.getElementById('askInput').value=this.dataset.q; sendQuestion();" data-q="${escapeHTML(sug)}">↪ ${escapeHTML(sug)}</button>
                        `).join("")}
                    </div>
                ` : ""}
            </div>
        `;
    }).join("");
}

function startNewChat() {
    userState.currentSessionId = null;
    userState.chatMessages = [];
    renderAskView(document.getElementById("userMainContent"));
}

async function loadConversation(sessionId) {
    const res = await apiRequest(`/api/conversations/${sessionId}`);
    userState.currentSessionId = sessionId;
    userState.chatMessages = res.messages || [];
    renderAskView(document.getElementById("userMainContent"));
}

async function sendQuestion() {
    const input = document.getElementById("askInput");
    const question = input.value.trim();
    if (!question) return;
    const projectFilter = document.getElementById("askProjectFilter").value;

    input.value = "";
    userState.chatMessages.push({ role: "user", content: question });
    const box = document.getElementById("chatMessagesBox");
    box.innerHTML = renderChatMessagesHTML() + `<div style="color:#60a5fa;padding:10px;">Searching organizational memory...</div>`;
    box.scrollTop = box.scrollHeight;

    try {
        const res = await apiRequest("/api/search", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                question,
                session_id: userState.currentSessionId,
                project_filter: projectFilter || null,
                top_k: 5,
            }),
        });
        userState.currentSessionId = res.session_id;
        userState.chatMessages.push({
            role: "assistant",
            content: res.answer,
            sources: res.sources,
            evaluation: res.evaluation,
            response_mode: res.response_mode,
            follow_up_suggestions: res.follow_up_suggestions || [],
        });
        box.innerHTML = renderChatMessagesHTML();
        box.scrollTop = box.scrollHeight;
    } catch (err) {
        box.innerHTML = renderChatMessagesHTML() + `<div class="badge badge-red">${escapeHTML(err.message)}</div>`;
    }
}

function renderDiscoverView(container) {
    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>Forgotten Knowledge Discovery</h1>
                <p>Surface historical solutions and past decisions from other teams relevant to what you are working on now.</p>
            </div>
        </div>

        <div class="panel">
            <h2>Current Problem or Project Activity</h2>
            <div class="grid-2" style="margin-bottom:12px;">
                <div>
                    <label class="field-label">Current Project (optional)</label>
                    <input type="text" id="discoverProject" placeholder="e.g., Billing-Engine" value="${userState.pendingDiscovery ? escapeHTML(userState.pendingDiscovery.project || "") : ""}">
                </div>
                <div>
                    <label class="field-label">Or Pick a Live Scenario</label>
                    <select onchange="if(this.value){const p=JSON.parse(this.value);document.getElementById('discoverProject').value=p.proj;document.getElementById('discoverProblem').value=p.prob;}">
                        <option value="">-- Choose company scenario --</option>
                        <option value='${escapeHTML(JSON.stringify({ proj: "Billing-Engine", prob: "Billing-Engine PostgreSQL CPU is spiking to 90% with slow invoice queries and direct connection queuing during peak load. Should we scale the RDS instance?" }))}'>Billing-Engine DB Latency vs Checkout Postmortem</option>
                        <option value='${escapeHTML(JSON.stringify({ proj: "Partner-Onboarding-Q4", prob: "A new retail partner wants to connect using TLS 1.2 and Legacy API v1 webhooks. Is that still allowed?" }))}'>Partner TLS 1.2 Request vs Security Mandate</option>
                    </select>
                </div>
            </div>
            <label class="field-label">Describe Issue / Proposal</label>
            <textarea id="discoverProblem" rows="4" placeholder="Paste an incident or problem description...">${userState.pendingDiscovery ? escapeHTML(userState.pendingDiscovery.problem || "") : ""}</textarea>
            <div style="margin-top:14px;">
                <button class="btn-primary" onclick="runDiscovery()">✦ Discover Forgotten Knowledge</button>
            </div>
        </div>
        <div id="discoverOutput"></div>
    `;

    if (userState.pendingDiscovery) {
        userState.pendingDiscovery = null;
        runDiscovery();
    }
}

async function runDiscovery() {
    const problem = document.getElementById("discoverProblem").value.trim();
    const currentProject = document.getElementById("discoverProject").value.trim();
    const out = document.getElementById("discoverOutput");
    if (!problem) return;

    out.innerHTML = `<div class="panel"><p style="color:#60a5fa;">Scanning historical memory across projects...</p></div>`;
    try {
        const res = await apiRequest("/api/discover", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ problem, current_project: currentProject || null, top_k: 5 }),
        });
        const ev = res.evaluation || {};
        out.innerHTML = `
            <div class="panel">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:12px;">
                    <h2>✦ Discovered Historical Connections</h2>
                    <span class="badge badge-green">Grounding: ${Math.round((ev.grounding_score || 0) * 100)}%</span>
                </div>
                <div style="font-size:14px;line-height:1.65;">${formatAnswerHTML(res.answer)}</div>
                <div style="margin-top:16px;">
                    ${(res.sources || []).map((s) => `
                        <div class="source-chip">
                            <strong>${escapeHTML(s.id)} ${escapeHTML(s.title)}</strong> · Project: <strong>${escapeHTML(s.project)}</strong> (${escapeHTML(s.doc_date)})
                            <div style="margin-top:4px;">"${escapeHTML(s.content.slice(0, 260))}..."</div>
                        </div>
                    `).join("")}
                </div>
            </div>
        `;
    } catch (err) {
        out.innerHTML = `<div class="panel"><span class="badge badge-red">${escapeHTML(err.message)}</span></div>`;
    }
}

async function renderContributeView(container) {
    const docsRes = await apiRequest("/api/documents");
    const docs = docsRes.documents || [];
    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>Contribute & Knowledge Vault</h1>
                <p>Share documents, meeting notes, or Slack discussions with your team.</p>
            </div>
        </div>
        ${renderIngestFormsHTML()}
        <div class="panel">
            <h2>Accessible Company Documents (${docs.length})</h2>
            ${renderDocumentsTableHTML(docs, (d) => d.author.toLowerCase() === userState.user.full_name.toLowerCase())}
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
        status.innerHTML = `<span class="badge badge-red">Provide a title and at least 10 characters of content.</span>`;
        return;
    }
    try {
        const res = await apiRequest("/api/ingest/text", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                title, project, source_type,
                department: access_level === "Public" ? userState.user.department : access_level,
                access_level, content,
            }),
        });
        status.innerHTML = `<span class="badge badge-green">Saved ${res.chunks_added} chunks & ${res.decisions_extracted} decision(s)!</span>`;
        setTimeout(() => renderContributeView(document.getElementById("userMainContent")), 700);
    } catch (err) {
        status.innerHTML = `<span class="badge badge-red">${escapeHTML(err.message)}</span>`;
    }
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
    fd.append("department", access === "Public" ? userState.user.department : access);
    try {
        const res = await apiRequest("/api/ingest/files", { method: "POST", body: fd });
        status.innerHTML = `<span class="badge badge-green">Uploaded ${res.files_processed} file(s) (${res.chunks_added} chunks).</span>`;
        setTimeout(() => renderContributeView(document.getElementById("userMainContent")), 700);
    } catch (err) {
        status.innerHTML = `<span class="badge badge-red">${escapeHTML(err.message)}</span>`;
    }
}

async function removeDoc(docId) {
    await apiRequest(`/api/documents/${docId}`, { method: "DELETE" });
    renderContributeView(document.getElementById("userMainContent"));
}

async function renderDecisionsAndTimeline(container) {
    const [decRes, tlRes] = await Promise.all([
        apiRequest("/api/decisions"),
        apiRequest("/api/timeline"),
    ]);
    const decisions = decRes.decisions || [];
    const timeline = tlRes.timeline || [];

    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>Decision DNA & Memory Timeline</h1>
                <p>Structured decisions capturing statement, date, reasoning, supporting evidence, alternatives considered, and expected outcomes.</p>
            </div>
        </div>
        <div class="panel">
            <h2>Decision DNA Registry (${decisions.length})</h2>
            ${renderDecisionDnaListHTML(decisions)}
        </div>
        <div class="panel">
            <h2>Memory Evolution Timeline</h2>
            ${timeline.map((item) => `
                <div class="item-card" style="border-left:3px solid ${item.status === "superseded" ? "var(--warning)" : "var(--accent)"};">
                    <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;">
                        <strong>${escapeHTML(item.doc_date)} — ${escapeHTML(item.title)}</strong>
                        <span class="badge ${item.status === "superseded" ? "badge-amber" : "badge-green"}">${escapeHTML(item.status)}</span>
                    </div>
                    <p style="font-size:12.5px;color:var(--text-secondary);margin-top:6px;">${escapeHTML(item.summary)}</p>
                </div>
            `).join("")}
        </div>
    `;
}

async function renderGraphView(container) {
    const graph = await apiRequest("/api/graph");
    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>Organizational Knowledge Graph</h1>
                <p>Evidence-backed relationships across projects, decisions, technical issues, historical solutions, meetings, and events.</p>
            </div>
        </div>
        <div class="panel">
            <div style="display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px;">
                <span class="badge badge-blue">Project</span>
                <span class="badge badge-amber">Decision / System</span>
                <span class="badge badge-red">Technical Issue</span>
                <span class="badge badge-green">Solution / Person</span>
                <span class="badge badge-purple">Meeting / Event / Doc</span>
            </div>
            <div class="graph-stage" id="graphStage"></div>
            <div id="graphInspector" style="margin-top:12px;"></div>
        </div>
    `;
    drawKnowledgeGraph(graph);
}

async function renderUserAdoptionTab(container) {
    const adoption = await apiRequest("/api/adoption");
    const score = adoption.readinessScore || 0;
    const radius = 64;
    const circumference = 2 * Math.PI * radius;
    const dashOffset = circumference - (score / 100) * circumference;

    container.innerHTML = `
        <div class="page-header">
            <div>
                <h1>Adoption AI Setup</h1>
                <p>Track how your organization is adopting Echo Memory AI across teams, documents, and decisions.</p>
            </div>
        </div>

        <div class="ai-briefing-card adoption-hero">
            <div class="gauge-wrap">
                <svg width="160" height="160" viewBox="0 0 160 160">
                    <circle cx="80" cy="80" r="${radius}" fill="none" stroke="rgba(148,163,184,0.16)" stroke-width="12"></circle>
                    <circle cx="80" cy="80" r="${radius}" fill="none" stroke="url(#userAdoptGrad)" stroke-width="12"
                        stroke-linecap="round" stroke-dasharray="${circumference}" stroke-dashoffset="${dashOffset}"
                        transform="rotate(-90 80 80)"></circle>
                    <defs>
                        <linearGradient id="userAdoptGrad" x1="0%" y1="0%" x2="100%" y2="0%">
                            <stop offset="0%" stop-color="#3b82f6" />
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
                <strong style="font-size:17px;">Team Rollout Progress: ${adoption.completedSteps}/${adoption.totalSteps} Milestones Ready</strong>
                <p style="font-size:13px;color:var(--text-secondary);margin-top:6px;">
                    Active AI Engine: <strong>${escapeHTML(adoption.activeProvider)}</strong> · Active Team Members: <strong>${adoption.activeUsers}</strong> ·
                    Departments: <strong>${escapeHTML((adoption.coveredDepartments || []).join(", ") || "None")}</strong>
                </p>
            </div>
        </div>

        <div class="panel">
            <h2>Adoption Readiness Checklist</h2>
            ${(adoption.steps || []).map((st) => `
                <div class="adoption-step ${st.completed ? "done" : ""}">
                    <div>
                        <div style="display:flex;align-items:center;gap:8px;">
                            <span class="badge ${st.completed ? "badge-green" : "badge-amber"}">${st.completed ? "✓ Ready" : "Pending"}</span>
                            <strong style="font-size:13.5px;">${escapeHTML(st.title)}</strong>
                        </div>
                        <div style="font-size:12px;color:var(--text-secondary);margin-top:4px;">${escapeHTML(st.detail)}</div>
                    </div>
                </div>
            `).join("")}
        </div>
    `;
}
