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
                    ${renderHeroConstellationSVG(isAdmin ? "#fbbf24" : "#60a5fa", isAdmin ? "#f97316" : "#a855f7")}
                    <div class="live-pill" style="${isAdmin ? "color:#fcd34d;background:rgba(245,158,11,0.12);border-color:rgba(245,158,11,0.3);" : ""}">
                        <span class="live-dot"></span> Echo Intelligence 360
                    </div>
                    <h1>${isAdmin
                        ? "Govern company memory, permissions, and AI setup."
                        : "Every decision, fix, and team insight—right when you need it."}</h1>
                    <p class="lead">
                        ${isAdmin
                            ? "Sign in with your administrator email to manage department clearances, audit conflicting policies, and configure AI models."
                            : "Sign in with your Gmail account to search company memory, review Echo Radar discoveries, and trace Decision DNA."}
                    </p>
                    <div class="feature-list">
                        <div class="feature-row">
                            <div class="feature-icon" style="${isAdmin ? "color:#fcd34d;background:rgba(245,158,11,0.14);" : ""}">✦</div>
                            <div>
                                <strong style="font-size:13.5px;">Echo Radar & Decision DNA</strong>
                                <div style="font-size:12px;color:var(--text-secondary);">Surfaces past cross-team fixes and captures reasoning with source citations.</div>
                            </div>
                        </div>
                        <div class="feature-row">
                            <div class="feature-icon" style="${isAdmin ? "color:#fcd34d;background:rgba(245,158,11,0.14);" : ""}">📄</div>
                            <div>
                                <strong style="font-size:13.5px;">PDF Viewer & Tesseract OCR</strong>
                                <div style="font-size:12px;color:var(--text-secondary);">Inspect source PDFs inline, extract text from scans, and copy in one click.</div>
                            </div>
                        </div>
                    </div>
                </div>

                <div class="auth-card ${isAdmin ? "portal-card-admin" : ""}">
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:14px;">
                        <div>
                            <div class="brand-logo ${isAdmin ? "admin-brand" : ""}" style="font-size:22px;">
                                ECHO<span>.</span> ${isAdmin ? "ADMIN" : "HOME"}
                            </div>
                            <p style="color:var(--text-secondary);font-size:12px;margin-top:2px;">
                                Choose Employee or Admin email sign-in
                            </p>
                        </div>
                        <span class="gmail-badge"><strong style="color:#ea4335;">G</strong> Email Login</span>
                    </div>

                    <!-- Clean 2-Option Switch: Employee vs Admin -->
                    <div class="role-switch" role="tablist" aria-label="Select portal">
                        <button type="button" id="optEmployee" class="role-opt ${!isAdmin ? "active-emp" : ""}" onclick="setHomePortal('employee')">
                            👤 Employee
                        </button>
                        <button type="button" id="optAdmin" class="role-opt ${isAdmin ? "active-adm" : ""}" onclick="setHomePortal('admin')">
                            🛡️ Admin
                        </button>
                    </div>

                    ${!isAdmin ? `
                        <div class="auth-tabs" style="margin:12px 0 14px;">
                            <button type="button" class="auth-tab ${!isEmpOtp ? "active" : ""}" onclick="switchHomeUserTab('signin')">Sign In</button>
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
                                btnLabel: "Verify OTP & Open Workspace →",
                            })}
                            ${renderGoogleAuthBlock("homeEmpGoogle", "Continue with Google (Gmail)")}
                            ${hasUser ? `<div style="margin-top:12px;text-align:center;"><a class="portal-switch-link" href="/user">Continue active employee session →</a></div>` : ""}
                        ` : `
                            <div style="margin-bottom:12px;">
                                <label class="field-label">Employee Gmail (or Username)</label>
                                <input type="email" id="homeEmpEmail" placeholder="name@gmail.com" autocomplete="email">
                            </div>
                            <div style="margin-bottom:12px;">
                                <label class="field-label">Password</label>
                                <div class="password-wrap">
                                    <input type="password" id="homeEmpPass" placeholder="Enter your password" autocomplete="current-password">
                                    <button type="button" class="eye-btn" title="Show or hide password" onclick="togglePasswordVisibility('homeEmpPass', this)">👁</button>
                                </div>
                            </div>
                            ${renderCaptchaWidgetHTML("homeEmp")}
                            <button class="btn-primary" style="width:100%;padding:12px;" onclick="submitHomeEmployeeLogin()">
                                Open Employee Workspace →
                            </button>
                            ${renderGoogleAuthBlock("homeEmpGoogle", "Continue with Google (Gmail)")}
                            ${hasUser ? `<div style="margin-top:12px;text-align:center;"><a class="portal-switch-link" href="/user">Continue active employee session →</a></div>` : ""}
                        `}
                        <div id="homeEmpMsg"></div>
                    ` : `
                        <div class="auth-tabs" style="margin:12px 0 14px;">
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
                                btnLabel: "Verify OTP & Open Admin Console →",
                                emailLabel: "Administrator Gmail (or Email)",
                                emailPlaceholder: "admin@gmail.com",
                            })}
                        ` : `
                            <div style="margin:14px 0 12px;">
                                <label class="field-label">Administrator Gmail (or Username)</label>
                                <input type="email" id="homeAdminEmail" placeholder="admin@gmail.com" autocomplete="email">
                            </div>
                            <div style="margin-bottom:12px;">
                                <label class="field-label">Administrator Password</label>
                                <div class="password-wrap">
                                    <input type="password" id="homeAdminPass" placeholder="Enter admin password" autocomplete="current-password">
                                    <button type="button" class="eye-btn" title="Show or hide password" onclick="togglePasswordVisibility('homeAdminPass', this)">👁</button>
                                </div>
                            </div>
                            ${renderCaptchaWidgetHTML("homeAdm")}
                            <button class="btn-primary btn-admin-cta" style="width:100%;padding:12px;" onclick="submitHomeAdminLogin()">
                                Open Admin Console →
                            </button>
                        `}
                        ${renderGoogleAuthBlock("homeAdminGoogle", "Continue with Admin Google (Gmail)")}
                        <div id="homeAdminMsg"></div>
                        ${hasAdmin ? `<div style="margin-top:12px;text-align:center;"><a class="portal-switch-link" href="/admin">Continue active admin session →</a></div>` : ""}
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
