const homeState = {
    portal: "employee", // 'employee' | 'admin'
    employeeTab: "signin", // 'signin' | 'otp'
    adminTab: "signin", // 'signin' | 'otp'
};

window.onload = () => {
    renderHomePortal();
};

function setHomePortal(portal) {
    homeState.portal = portal;
    renderHomePortal();
}

function switchHomeUserTab(mode) {
    homeState.employeeTab = mode;
    renderHomePortal();
}

function switchHomeAdminTab(mode) {
    homeState.adminTab = mode;
    renderHomePortal();
}

function renderHomePortal() {
    const isAdmin = homeState.portal === "admin";
    const isEmpOtp = !isAdmin && homeState.employeeTab === "otp";
    const isAdmOtp = isAdmin && homeState.adminTab === "otp";
    const hasUser = Boolean(localStorage.getItem("echo_user_token"));
    const hasAdmin = Boolean(localStorage.getItem("echo_admin_token"));

    document.getElementById("appRoot").innerHTML = `
        <div class="auth-wrapper">
            <div class="auth-split">
                <div class="auth-hero">
                    <div class="live-pill">
                        <span class="live-dot"></span> Echo Intelligence 360
                    </div>
                    <h1>${isAdmin
                        ? "Govern company memory, permissions, and AI setup."
                        : "Every decision, fix, and team insight—right when you need it."}</h1>
                    <p class="lead">
                        ${isAdmin
                            ? "Sign in with your administrator account to manage department clearances, audit conflicting policies, and configure AI models."
                            : "Sign in with your organization account to search company memory, review Echo Radar discoveries, and trace Decision DNA."}
                    </p>
                    <div class="feature-list">
                        <div class="feature-row">
                            <div class="feature-icon" style="${isAdmin ? "color:#fbbf24;" : ""}">
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="m16.24 7.76-2.12 6.36-6.36 2.12 2.12-6.36 6.36-2.12z"/></svg>
                            </div>
                            <div>
                                <strong style="font-size:13.5px;">Echo Radar &amp; Decision DNA</strong>
                                <div style="font-size:12px;color:var(--text-secondary);">Surfaces past cross-team fixes and captures reasoning with source citations.</div>
                            </div>
                        </div>
                        <div class="feature-row">
                            <div class="feature-icon" style="${isAdmin ? "color:#fbbf24;" : ""}">
                                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="16" y1="13" x2="8" y2="13"/><line x1="16" y1="17" x2="8" y2="17"/></svg>
                            </div>
                            <div>
                                <strong style="font-size:13.5px;">Document Viewer &amp; OCR</strong>
                                <div style="font-size:12px;color:var(--text-secondary);">Inspect source PDFs inline, extract text from scans, and copy in one click.</div>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="auth-card ${isAdmin ? "portal-card-admin" : ""}">
                    <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;">
                        <div>
                            <div class="brand-logo ${isAdmin ? "admin-brand" : ""}">
                                ${renderBrandMarkSVG(isAdmin ? "#d97706" : "#3b82f6")}
                                Echo<span>.</span> ${isAdmin ? "Admin" : "Workspace"}
                            </div>
                            <p style="color:var(--text-secondary);font-size:12.5px;margin-top:4px;">
                                ${isAdmin ? "Sign in to Governance &amp; Administration" : "Sign in to your organization workspace"}
                            </p>
                        </div>
                    </div>

                    <div class="role-switch" role="tablist" aria-label="Select portal">
                        <button type="button" id="optEmployee" class="role-opt ${!isAdmin ? "active-emp" : ""}" onclick="setHomePortal('employee')">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg>
                            Employee
                        </button>
                        <button type="button" id="optAdmin" class="role-opt ${isAdmin ? "active-adm" : ""}" onclick="setHomePortal('admin')">
                            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg>
                            Administrator
                        </button>
                    </div>

                    ${!isAdmin ? `
                        <div class="auth-tabs">
                            <button type="button" class="auth-tab ${!isEmpOtp ? "active" : ""}" onclick="switchHomeUserTab('signin')">Password</button>
                            <button type="button" class="auth-tab ${isEmpOtp ? "active" : ""}" onclick="switchHomeUserTab('otp')">Email OTP</button>
                        </div>

                        ${isEmpOtp ? `
                            ${renderOtpLoginPaneHTML({
                                prefix: "homeEmpOtp",
                                emailId: "homeEmpOtpEmail",
                                otpId: "homeEmpOtpCode",
                                msgId: "homeEmpMsg",
                                portal: "member",
                                tokenKey: "echo_user_token",
                                redirectUrl: "/user",
                                btnLabel: "Verify & Sign in",
                                emailLabel: "Work or Gmail Address",
                            })}
                            ${renderGoogleAuthBlock("homeEmpGoogle", "Continue with Google")}
                            ${hasUser ? `<div style="margin-top:12px;text-align:center;"><a class="portal-switch-link" href="/user">Resume active employee session</a></div>` : ""}
                        ` : `
                            <div style="margin-bottom:12px;">
                                <label class="field-label">Email or Username</label>
                                <input type="email" id="homeEmpEmail" placeholder="name@company.com" autocomplete="email">
                            </div>
                            <div style="margin-bottom:14px;">
                                <label class="field-label">Password</label>
                                <div class="password-wrap">
                                    <input type="password" id="homeEmpPass" placeholder="Enter your password" autocomplete="current-password">
                                    <button type="button" class="eye-btn" title="Show or hide password" onclick="togglePasswordVisibility('homeEmpPass', this)">${getEyeIconSVG(false)}</button>
                                </div>
                            </div>
                            ${renderCaptchaWidgetHTML("homeEmp")}
                            <button class="btn-primary" style="width:100%;padding:11px;" onclick="submitHomeEmployeeLogin()">
                                Sign in
                            </button>
                            ${renderGoogleAuthBlock("homeEmpGoogle", "Continue with Google")}
                            ${hasUser ? `<div style="margin-top:12px;text-align:center;"><a class="portal-switch-link" href="/user">Resume active employee session</a></div>` : ""}
                        `}
                        <div id="homeEmpMsg"></div>
                    ` : `
                        <div class="auth-tabs">
                            <button type="button" class="auth-tab ${!isAdmOtp ? "active" : ""}" onclick="switchHomeAdminTab('signin')">Password</button>
                            <button type="button" class="auth-tab ${isAdmOtp ? "active" : ""}" onclick="switchHomeAdminTab('otp')">Email OTP</button>
                        </div>

                        ${isAdmOtp ? `
                            ${renderOtpLoginPaneHTML({
                                prefix: "homeAdmOtp",
                                emailId: "homeAdmOtpEmail",
                                otpId: "homeAdmOtpCode",
                                msgId: "homeAdminMsg",
                                portal: "admin",
                                tokenKey: "echo_admin_token",
                                redirectUrl: "/admin",
                                btnClass: "btn-primary btn-admin-cta",
                                btnLabel: "Verify & Sign in",
                                emailLabel: "Administrator Email",
                                emailPlaceholder: "admin@company.com",
                            })}
                        ` : `
                            <div style="margin-bottom:12px;">
                                <label class="field-label">Administrator Email or Username</label>
                                <input type="email" id="homeAdminEmail" placeholder="admin@company.com" autocomplete="email">
                            </div>
                            <div style="margin-bottom:14px;">
                                <label class="field-label">Password</label>
                                <div class="password-wrap">
                                    <input type="password" id="homeAdminPass" placeholder="Enter administrator password" autocomplete="current-password">
                                    <button type="button" class="eye-btn" title="Show or hide password" onclick="togglePasswordVisibility('homeAdminPass', this)">${getEyeIconSVG(false)}</button>
                                </div>
                            </div>
                            ${renderCaptchaWidgetHTML("homeAdm")}
                            <button class="btn-primary btn-admin-cta" style="width:100%;padding:11px;" onclick="submitHomeAdminLogin()">
                                Sign in to Admin Console
                            </button>
                        `}
                        ${renderGoogleAuthBlock("homeAdminGoogle", "Continue with Google")}
                        <div id="homeAdminMsg"></div>
                        ${hasAdmin ? `<div style="margin-top:12px;text-align:center;"><a class="portal-switch-link" href="/admin">Resume active administrator session</a></div>` : ""}
                    `}
                </div>
            </div>
        </div>
    `;

    if (isAdmin) {
        refreshCaptchaWidget(isAdmOtp ? "homeAdmOtp" : "homeAdm");
        initGoogleOAuthWidget({
            containerId: "homeAdminGoogle",
            msgId: "homeAdminMsg",
            portal: "admin",
            tokenKey: "echo_admin_token",
            redirectUrl: "/admin",
        });
    } else {
        refreshCaptchaWidget(isEmpOtp ? "homeEmpOtp" : "homeEmp");
        initGoogleOAuthWidget({
            containerId: "homeEmpGoogle",
            msgId: "homeEmpMsg",
            portal: "member",
            tokenKey: "echo_user_token",
            redirectUrl: "/user",
        });
    }
}

async function submitHomeEmployeeLogin() {
    const email = document.getElementById("homeEmpEmail").value.trim();
    const password = document.getElementById("homeEmpPass").value;
    const { captcha_id, captcha_answer } = getCaptchaPayload("homeEmp");
    const msgEl = document.getElementById("homeEmpMsg");
    if (!email || !password || !captcha_answer) {
        msgEl.style.marginTop = "12px";
        msgEl.innerHTML = `<div class="badge badge-red" style="width:100%;padding:9px 12px;border-radius:8px;">Enter your email, password, and Security CAPTCHA code.</div>`;
        return;
    }
    try {
        const resp = await fetch(`${API_BASE}/api/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username: email, password, portal: "member", captcha_id, captcha_answer }),
        });
        const data = await resp.json().catch(() => ({}));
        if (!resp.ok) throw new Error(data.detail || "Invalid credentials.");
        localStorage.setItem("echo_user_token", data.token);
        window.location.href = "/user";
    } catch (err) {
        msgEl.style.marginTop = "12px";
        msgEl.innerHTML = `<div class="badge badge-red" style="width:100%;padding:9px 12px;border-radius:8px;">${escapeHTML(err.message)}</div>`;
        refreshCaptchaWidget("homeEmp");
    }
}

async function submitHomeAdminLogin() {
    const email = document.getElementById("homeAdminEmail").value.trim();
    const password = document.getElementById("homeAdminPass").value;
    const { captcha_id, captcha_answer } = getCaptchaPayload("homeAdm");
    const msgEl = document.getElementById("homeAdminMsg");
    if (!email || !password || !captcha_answer) {
        msgEl.style.marginTop = "12px";
        msgEl.innerHTML = `<div class="badge badge-red" style="width:100%;padding:9px 12px;border-radius:8px;">Enter administrator email, password, and Security CAPTCHA code.</div>`;
        return;
    }
    try {
        const resp = await fetch(`${API_BASE}/api/admin/login`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username: email, password, portal: "admin", captcha_id, captcha_answer }),
        });
        const data = await resp.json().catch(() => ({}));
        if (!resp.ok) throw new Error(data.detail || "Invalid administrator credentials.");
        localStorage.setItem("echo_admin_token", data.token);
        window.location.href = "/admin";
    } catch (err) {
        msgEl.style.marginTop = "12px";
        msgEl.innerHTML = `<div class="badge badge-red" style="width:100%;padding:9px 12px;border-radius:8px;">${escapeHTML(err.message)}</div>`;
        refreshCaptchaWidget("homeAdm");
    }
}
