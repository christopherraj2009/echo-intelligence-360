const API_BASE = window.location.origin;

function initEchoBackground() {
    if (document.getElementById("echoBgCanvas")) return;

    const aurora = document.createElement("div");
    aurora.className = "bg-aurora";
    aurora.innerHTML = `<div class="bg-orb bg-orb-1"></div><div class="bg-orb bg-orb-2"></div><div class="bg-orb bg-orb-3"></div>`;
    document.body.prepend(aurora);

    const canvas = document.createElement("canvas");
    canvas.id = "echoBgCanvas";
    document.body.prepend(canvas);

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    let width = (canvas.width = window.innerWidth);
    let height = (canvas.height = window.innerHeight);
    const mouse = { x: -9999, y: -9999 };

    window.addEventListener("resize", () => {
        width = canvas.width = window.innerWidth;
        height = canvas.height = window.innerHeight;
    });
    window.addEventListener("mousemove", (e) => {
        mouse.x = e.clientX;
        mouse.y = e.clientY;
    });

    const isAdmin = document.body.classList.contains("admin-theme");
    const palette = isAdmin
        ? ["rgba(251, 191, 36, 0.75)", "rgba(249, 115, 22, 0.68)", "rgba(245, 158, 11, 0.65)"]
        : ["rgba(96, 165, 250, 0.75)", "rgba(167, 139, 250, 0.68)", "rgba(34, 211, 238, 0.65)"];
    const lineRgb = isAdmin ? "251, 191, 36" : "96, 165, 250";

    const count = Math.min(54, Math.max(26, Math.floor((width * height) / 28000)));
    const nodes = Array.from({ length: count }, (_, i) => ({
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * 0.55,
        vy: (Math.random() - 0.5) * 0.55,
        r: 1.4 + Math.random() * 2.1,
        color: palette[i % palette.length],
    }));

    function tick() {
        ctx.clearRect(0, 0, width, height);
        for (let i = 0; i < nodes.length; i++) {
            const a = nodes[i];
            a.x += a.vx;
            a.y += a.vy;
            if (a.x < 0 || a.x > width) a.vx *= -1;
            if (a.y < 0 || a.y > height) a.vy *= -1;

            const mdx = mouse.x - a.x;
            const mdy = mouse.y - a.y;
            const mdist = Math.hypot(mdx, mdy);
            if (mdist < 165) {
                ctx.beginPath();
                ctx.moveTo(a.x, a.y);
                ctx.lineTo(mouse.x, mouse.y);
                ctx.strokeStyle = `rgba(${lineRgb}, ${(1 - mdist / 165) * 0.28})`;
                ctx.lineWidth = 1;
                ctx.stroke();
            }

            for (let j = i + 1; j < nodes.length; j++) {
                const b = nodes[j];
                const dist = Math.hypot(a.x - b.x, a.y - b.y);
                if (dist < 135) {
                    ctx.beginPath();
                    ctx.moveTo(a.x, a.y);
                    ctx.lineTo(b.x, b.y);
                    ctx.strokeStyle = `rgba(${lineRgb}, ${(1 - dist / 135) * 0.22})`;
                    ctx.lineWidth = 0.9;
                    ctx.stroke();
                }
            }

            ctx.beginPath();
            ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2);
            ctx.fillStyle = a.color;
            ctx.fill();
        }
        requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
}

document.addEventListener("DOMContentLoaded", initEchoBackground);

function escapeHTML(text) {
    const div = document.createElement("div");
    div.textContent = text == null ? "" : String(text);
    return div.innerHTML;
}

function renderHeroConstellationSVG(c1 = "#60a5fa", c2 = "#a855f7") {
    return `
        <svg class="hero-constellation" width="128" height="44" viewBox="0 0 128 44" fill="none" aria-hidden="true">
            <line x1="14" y1="22" x2="46" y2="10" stroke="${c1}" stroke-opacity="0.45" stroke-width="1.5"/>
            <line x1="46" y1="10" x2="82" y2="30" stroke="${c2}" stroke-opacity="0.45" stroke-width="1.5"/>
            <line x1="82" y1="30" x2="114" y2="14" stroke="${c1}" stroke-opacity="0.55" stroke-width="1.5"/>
            <line x1="14" y1="22" x2="54" y2="34" stroke="${c2}" stroke-opacity="0.35" stroke-width="1.3" stroke-dasharray="3 3"/>
            <line x1="54" y1="34" x2="114" y2="14" stroke="${c1}" stroke-opacity="0.3" stroke-width="1.3"/>
            <circle cx="14" cy="22" r="5" fill="${c1}"/>
            <circle cx="46" cy="10" r="4" fill="${c2}"/>
            <circle cx="54" cy="34" r="3.5" fill="${c1}" fill-opacity="0.8"/>
            <circle cx="82" cy="30" r="5.5" fill="${c2}"/>
            <circle cx="114" cy="14" r="6" fill="${c1}"/>
            <circle cx="114" cy="14" r="10" stroke="${c1}" stroke-opacity="0.28" stroke-width="1.5"/>
        </svg>
    `;
}

function toggleNavDrawer(forceOpen) {
    const drawer = document.getElementById("navDrawer");
    const backdrop = document.getElementById("navBackdrop");
    if (!drawer || !backdrop) return;
    const shouldOpen = typeof forceOpen === "boolean" ? forceOpen : !drawer.classList.contains("open");
    drawer.classList.toggle("open", shouldOpen);
    backdrop.classList.toggle("open", shouldOpen);
}

function renderHamburgerShell(opts) {
    const activeItem = opts.navItems.find((i) => i.id === opts.activeTab) || opts.navItems[0];
    const totalBadges = opts.navItems.reduce((acc, i) => acc + (i.badge || 0), 0);
    return `
        <div class="workspace-layout">
            <header class="top-navbar">
                <div class="top-nav-left">
                    <button type="button" class="hamburger-btn" id="hamburgerToggle" aria-label="Open navigation menu" onclick="toggleNavDrawer(true)">
                        <span>☰</span>
                        <span>Menu</span>
                        ${totalBadges ? `<span class="nav-badge">${totalBadges}</span>` : ""}
                    </button>
                    <div class="brand-logo" style="font-size:19px;">${opts.brandHTML}</div>
                    <span class="badge ${opts.badgeClass}">${escapeHTML(activeItem.icon + " " + activeItem.label)}</span>
                </div>
                <div class="top-nav-right">
                    ${opts.topRightHTML || ""}
                    <span class="badge badge-purple">${escapeHTML(opts.user.full_name)}</span>
                    <button class="btn-secondary btn-sm" onclick="${opts.onLogoutFn}()">Sign Out</button>
                </div>
            </header>

            <div class="drawer-backdrop" id="navBackdrop" onclick="toggleNavDrawer(false)"></div>
            <aside class="drawer-sidebar" id="navDrawer">
                <div>
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
                        <div>
                            <div class="brand-logo" style="font-size:21px;">${opts.brandHTML}</div>
                            <div style="font-size:12px;color:var(--text-secondary);margin-top:2px;">${escapeHTML(opts.companyName)}</div>
                        </div>
                        <button type="button" class="btn-secondary btn-sm" aria-label="Close menu" onclick="toggleNavDrawer(false)">✕</button>
                    </div>
                    <div style="margin-top:6px;">
                        ${opts.portalBadgesHTML}
                    </div>

                    <div class="nav-group-label">${escapeHTML(opts.navGroupLabel)}</div>
                    ${opts.navItems.map((item) => `
                        <div class="nav-item ${opts.activeTab === item.id ? "active" : ""}" onclick="toggleNavDrawer(false); ${opts.onSelectTabFn}('${item.id}')">
                            <span>${item.icon} &nbsp;${escapeHTML(item.label)}</span>
                            ${item.badge ? `<span class="nav-badge">${item.badge}</span>` : ""}
                        </div>
                    `).join("")}

                    <div style="margin-top:16px;padding:0 10px;">
                        <a class="portal-switch-link" href="/home">← Switch Portal (/home)</a>
                        ${opts.drawerExtraLinkHTML || ""}
                    </div>
                </div>

                <div class="user-pill">
                    <div style="font-weight:700;">${escapeHTML(opts.user.full_name)}</div>
                    <div style="color:var(--text-secondary);font-size:11.5px;">${escapeHTML(opts.user.title)} · ${escapeHTML(opts.user.department)}</div>
                    <div style="margin-top:6px;display:flex;flex-wrap:wrap;gap:4px;">
                        ${opts.user.allowed_departments.map((d) => `<span class="badge badge-purple" style="font-size:10px;">${escapeHTML(d === "*" ? "All Depts" : d)}</span>`).join("")}
                    </div>
                    <button class="btn-secondary btn-sm" style="width:100%;margin-top:10px;" onclick="${opts.onLogoutFn}()">Sign Out</button>
                </div>
            </aside>

            <main class="main-area" id="${opts.mainId}" style="max-width:1360px;width:100%;margin:0 auto;">
                <div style="color:var(--text-secondary);">Loading...</div>
            </main>
        </div>
    `;
}

function togglePasswordVisibility(inputId, btn) {
    const input = document.getElementById(inputId);
    if (!input) return;
    const isHidden = input.type === "password";
    input.type = isHidden ? "text" : "password";
    if (btn) btn.textContent = isHidden ? "🙈" : "👁";
}

function formatAnswerHTML(text) {
    let safe = escapeHTML(text || "");
    safe = safe.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    safe = safe.replace(/###\s+(.+)/g, "<h4 style='color:#93c5fd;margin:8px 0 4px;'>$1</h4>");
    safe = safe.replace(/(\[S\d+\])/g, "<span class='badge badge-blue' style='padding:1px 6px;font-size:10.5px;'>$1</span>");
    return safe.replace(/\n/g, "<br>");
}

function createApiClient(tokenStorageKey, onUnauthorized) {
    return async function apiRequest(path, options = {}) {
        const token = localStorage.getItem(tokenStorageKey) || "";
        const headers = { ...(options.headers || {}) };
        if (token) {
            headers["Authorization"] = `Bearer ${token}`;
        }
        const resp = await fetch(`${API_BASE}${path}`, { ...options, headers });
        let data = {};
        try {
            data = await resp.json();
        } catch {
            data = {};
        }
        if (resp.status === 401 && !path.includes("/login")) {
            localStorage.removeItem(tokenStorageKey);
            if (onUnauthorized) onUnauthorized("Session expired. Please sign in again.");
            throw new Error("Session expired.");
        }
        if (!resp.ok) {
            const msg = typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail || `Error ${resp.status}`);
            throw new Error(msg);
        }
        return data;
    };
}

function startVoiceInput(targetId) {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        alert("Browser voice recognition requires Chrome/Edge.");
        return;
    }
    const rec = new SpeechRecognition();
    rec.lang = "en-US";
    const el = document.getElementById(targetId);
    if (!el) return;
    const orig = el.placeholder;
    el.placeholder = "Listening... Speak now";
    rec.onresult = (e) => {
        el.value = e.results[0][0].transcript;
        el.placeholder = orig;
    };
    rec.onerror = () => { el.placeholder = orig; };
    rec.onend = () => { el.placeholder = orig; };
    rec.start();
}

function renderAlertsListHTML(alerts, onReviewFnName = "reviewRadarAlert") {
    if (!alerts || !alerts.length) {
        return `<p style="color:var(--text-muted);">No Echo Radar discoveries yet. Ingest documents to detect cross-project insights.</p>`;
    }
    return alerts.map((a) => {
        const cls = a.category === "conflict" ? "badge-red" : a.category === "evolution" ? "badge-amber" : "badge-purple";
        const label = a.category === "conflict" ? "Conflict" : a.category === "evolution" ? "Memory Evolved" : "Echo Radar";
        const status = a.review_status || "pending";
        const statusCls = status === "reviewed" ? "badge-green" : status === "dismissed" ? "badge-amber" : "badge-blue";
        const topics = (a.topics || []).map((t) => `<span class="badge badge-blue" style="font-size:10px;">#${escapeHTML(t)}</span>`).join(" ");
        return `
            <div class="item-card">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">
                    <strong style="font-size:13.5px;">${escapeHTML(a.title)}</strong>
                    <div style="display:flex;gap:5px;align-items:center;">
                        <span class="badge ${cls}">${label}</span>
                        <span class="badge ${statusCls}">${escapeHTML(status)}</span>
                    </div>
                </div>
                <p style="font-size:12.5px;color:var(--text-secondary);">${escapeHTML(a.explanation || a.summary)}</p>
                ${topics ? `<div style="margin-top:6px;display:flex;gap:4px;flex-wrap:wrap;">${topics}</div>` : ""}
                <div style="margin-top:8px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                    <span style="font-size:11px;color:var(--text-muted);">Project: ${escapeHTML(a.project)}${a.reviewed_by ? ` · Reviewed by ${escapeHTML(a.reviewed_by)}` : ""}</span>
                    ${status === "pending" ? `
                        <div style="display:flex;gap:6px;">
                            <button class="btn-secondary btn-sm" onclick="${onReviewFnName}(${a.id}, 'reviewed')">✓ Review</button>
                            <button class="btn-secondary btn-sm" onclick="${onReviewFnName}(${a.id}, 'dismissed')">Dismiss</button>
                        </div>
                    ` : ""}
                </div>
            </div>
        `;
    }).join("");
}

function renderDecisionDnaListHTML(decisions) {
    if (!decisions || !decisions.length) {
        return `<p style="color:var(--text-muted);">No documented decisions found within your access scope.</p>`;
    }
    return decisions.map((d) => `
        <div class="item-card">
            <div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
                <strong style="font-size:14px;">🧬 ${escapeHTML(d.decision_text)}</strong>
                <span class="badge ${d.status === "superseded" ? "badge-amber" : "badge-green"}">${escapeHTML(d.status)}</span>
            </div>
            <div class="grid-2" style="gap:8px;font-size:12.5px;color:var(--text-secondary);">
                <div><strong>Reasoning:</strong> ${escapeHTML(d.reasoning || "Not documented")}</div>
                <div><strong>Supporting Evidence:</strong> ${escapeHTML(d.supporting_evidence || "Not documented")}</div>
                <div><strong>Alternatives Considered:</strong> ${escapeHTML(d.alternatives_considered || "Not documented")}</div>
                <div><strong>Expected Outcome:</strong> ${escapeHTML(d.expected_outcome || "Not documented")}</div>
            </div>
            <div style="font-size:11.5px;color:var(--text-muted);margin-top:8px;">
                Project: <strong>${escapeHTML(d.project)}</strong> · Date: ${escapeHTML(d.doc_date)} · Owner: ${escapeHTML(d.owner)} · Source: ${escapeHTML(d.doc_title)} (${escapeHTML(d.filename || "")})
            </div>
        </div>
    `).join("");
}

function renderActivityChartsHTML(a) {
    const maxCat = Math.max(1, ...Object.values(a.bySourceType || {}));
    const maxAct = Math.max(1, ...Object.values(a.activityOverTime || {}));
    return `
        <div class="grid-2">
            <div class="panel">
                <h2>Document Categories</h2>
                ${Object.entries(a.bySourceType || {}).map(([k, v]) => `
                    <div class="bar-row">
                        <div style="display:flex;justify-content:space-between;font-size:12.5px;"><span>${escapeHTML(k)}</span><strong>${v}</strong></div>
                        <div class="bar-track"><div class="bar-fill" style="width:${(v / maxCat) * 100}%;"></div></div>
                    </div>
                `).join("")}
            </div>
            <div class="panel">
                <h2>Knowledge Activity Over Time</h2>
                ${Object.entries(a.activityOverTime || {}).map(([k, v]) => `
                    <div class="bar-row">
                        <div style="display:flex;justify-content:space-between;font-size:12.5px;"><span>${escapeHTML(k)}</span><strong>${v} record(s)</strong></div>
                        <div class="bar-track"><div class="bar-fill" style="width:${(v / maxAct) * 100}%;"></div></div>
                    </div>
                `).join("")}
            </div>
        </div>
    `;
}

function renderDocumentsTableHTML(docs, canDeleteFn) {
    return `
        <div class="table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>Title & File</th>
                        <th>Type</th>
                        <th>Project</th>
                        <th>Clearance</th>
                        <th>Date</th>
                        <th>Status</th>
                        <th>Chunks</th>
                        <th></th>
                    </tr>
                </thead>
                <tbody>
                    ${docs.map((d) => `
                        <tr>
                            <td><strong>${escapeHTML(d.title)}</strong><br><span style="font-size:11.5px;color:var(--text-muted);">${escapeHTML(d.filename)} · ${escapeHTML(d.author)}</span></td>
                            <td><span class="badge badge-blue">${escapeHTML(d.source_type)}</span></td>
                            <td>${escapeHTML(d.project)}</td>
                            <td><span class="badge badge-purple">${escapeHTML(d.access_level)}</span></td>
                            <td>${escapeHTML(d.doc_date)}</td>
                            <td><span class="badge ${d.status === "superseded" ? "badge-amber" : "badge-green"}">${escapeHTML(d.status)}</span></td>
                            <td>${d.chunk_count}</td>
                            <td style="white-space:nowrap;">
                                <button class="btn-secondary btn-sm" onclick="viewDocumentModal('${d.doc_id}')">📄 View</button>
                                ${canDeleteFn(d) ? `<button class="btn-danger btn-sm" style="margin-left:4px;" onclick="removeDoc('${d.doc_id}')">Delete</button>` : ""}
                            </td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>
        </div>
    `;
}

function renderIngestFormsHTML() {
    return `
        <div class="grid-2">
            <div class="panel">
                <h2>Live Text / Meeting / Slack Capture</h2>
                <p class="panel-sub">Ingest unstructured notes immediately—Echo extracts decisions, entities, and cross-doc conflicts.</p>
                <div class="grid-2" style="gap:10px;margin-bottom:10px;">
                    <div>
                        <label class="field-label">Title</label>
                        <input type="text" id="textTitle" placeholder="e.g., Q4 Payments Failover Decision">
                    </div>
                    <div>
                        <label class="field-label">Project</label>
                        <input type="text" id="textProject" value="Payments-Service">
                    </div>
                </div>
                <div class="grid-2" style="gap:10px;margin-bottom:10px;">
                    <div>
                        <label class="field-label">Source Type</label>
                        <select id="textSourceType">
                            <option>Meeting Transcript</option>
                            <option>Incident Report</option>
                            <option>Architecture RFC</option>
                            <option>Slack/Teams Log</option>
                            <option>Email Thread</option>
                            <option>Policy Doc</option>
                        </select>
                    </div>
                    <div>
                        <label class="field-label">Department & Access Clearance</label>
                        <select id="textAccess">
                            <option value="Public">Public (All Company)</option>
                            <option value="Engineering">Engineering Only</option>
                            <option value="Product">Product Only</option>
                            <option value="Security">Security & Compliance Only</option>
                            <option value="Finance">Finance Only</option>
                        </select>
                    </div>
                </div>
                <label class="field-label">Content (Tip: include "Decision:" and "Reasoning:" lines)</label>
                <textarea id="textBody" rows="5" placeholder="Paste meeting notes, email thread, or incident summary..."></textarea>
                <div style="margin-top:12px;">
                    <button class="btn-primary" onclick="submitLiveText()">Ingest & Extract Knowledge</button>
                </div>
                <div id="textIngestStatus" style="margin-top:10px;"></div>
            </div>

            <div class="panel">
                <h2>Upload Organizational Files</h2>
                <p class="panel-sub">Supports PDF, DOCX, TXT, MD, CSV, and JSON exports.</p>
                <div class="grid-2" style="gap:10px;margin-bottom:12px;">
                    <div>
                        <label class="field-label">Project</label>
                        <input type="text" id="fileProject" value="Core-Operations">
                    </div>
                    <div>
                        <label class="field-label">Access Clearance</label>
                        <select id="fileAccess">
                            <option value="Public">Public (All Company)</option>
                            <option value="Engineering">Engineering Only</option>
                            <option value="Product">Product Only</option>
                            <option value="Security">Security Only</option>
                            <option value="Finance">Finance Only</option>
                        </select>
                    </div>
                </div>
                <div class="upload-dropzone" onclick="document.getElementById('ingestFileInput').click()">
                    <div style="font-size:28px;margin-bottom:6px;">📄</div>
                    <strong>Click to select files</strong>
                    <p style="font-size:12px;color:var(--text-secondary);margin-top:4px;">PDF, DOCX, TXT, MD, CSV, JSON, PNG, JPG</p>
                </div>
                <input type="file" id="ingestFileInput" style="display:none;" multiple accept=".pdf,.docx,.txt,.md,.csv,.json,.log,.png,.jpg,.jpeg,.webp,.bmp,.tiff" onchange="uploadIngestFiles()">
                <div id="fileIngestStatus" style="margin-top:12px;"></div>
            </div>
        </div>

        <div class="panel">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:8px;">
                <div>
                    <h2>📷 OCR Scanner & Text Copier (Tesseract OCR)</h2>
                    <p class="panel-sub" style="margin-bottom:0;">Extract text from scanned PDFs, screenshots, or whiteboard photos—copy instantly or save directly to Echo Memory.</p>
                </div>
                <span class="badge badge-purple" id="ocrEngineBadge">Tesseract OCR Ready</span>
            </div>
            <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:14px 0;">
                <input type="file" id="ocrFileInput" accept=".pdf,.png,.jpg,.jpeg,.webp,.bmp,.tiff" style="max-width:360px;">
                <button class="btn-primary" onclick="runOcrTextCopier()">🔍 Extract Text (OCR)</button>
                <button class="btn-secondary" onclick="copyTextField('ocrOutputBox', this)">📋 Copy Extracted Text</button>
                <button class="btn-secondary" onclick="sendOcrToLiveCapture()">📥 Send to Live Capture</button>
            </div>
            <textarea id="ocrOutputBox" rows="6" placeholder="Extracted OCR text will appear here ready to edit, copy, or save..."></textarea>
            <div id="ocrStatusMsg" style="margin-top:8px;"></div>
        </div>

        <div class="panel">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:12px;">
                <div>
                    <h2>🎙️ Meeting → PDF Converter (Offline &amp; Online)</h2>
                    <p class="panel-sub" style="margin-bottom:0;">Convert in-person offline meetings (mic dictation / room audio / notes) or online meetings (Zoom / MS Teams / Google Meet .vtt, .srt, transcript, audio) into formatted PDF minutes.</p>
                </div>
                <div style="display:flex;gap:6px;">
                    <button type="button" class="btn-primary btn-sm" id="btnModeOffline" onclick="setMeetingPdfMode('Offline Meeting')">🏢 Offline Meeting</button>
                    <button type="button" class="btn-secondary btn-sm" id="btnModeOnline" onclick="setMeetingPdfMode('Online Meeting')">💻 Online Meeting</button>
                </div>
            </div>

            <input type="hidden" id="mtgMode" value="Offline Meeting">
            <div class="grid-2" style="gap:10px;margin-bottom:10px;">
                <div>
                    <label class="field-label">Meeting Title</label>
                    <input type="text" id="mtgTitle" placeholder="e.g., Q4 Architecture & Incident Review">
                </div>
                <div>
                    <label class="field-label" id="mtgLocationLabel">Room / Location</label>
                    <input type="text" id="mtgLocation" value="Boardroom A (In-Person)">
                </div>
            </div>

            <div class="grid-2" style="gap:10px;margin-bottom:10px;">
                <div>
                    <label class="field-label">Project</label>
                    <input type="text" id="mtgProject" value="Core-Operations">
                </div>
                <div>
                    <label class="field-label">Attendees (comma-separated, optional)</label>
                    <input type="text" id="mtgAttendees" placeholder="Priya Sharma, Arjun Patel, Maya Lin">
                </div>
            </div>

            <div class="grid-2" style="gap:10px;margin-bottom:10px;">
                <div>
                    <label class="field-label">Access Clearance</label>
                    <select id="mtgAccess">
                        <option value="Public">Public (All Company)</option>
                        <option value="Engineering">Engineering Only</option>
                        <option value="Product">Product Only</option>
                        <option value="Security">Security Only</option>
                        <option value="Finance">Finance Only</option>
                    </select>
                </div>
                <div>
                    <label class="field-label">Upload Meeting Recording / Captions (.vtt, .srt, .txt, .wav, .pdf)</label>
                    <input type="file" id="mtgFileInput" accept=".vtt,.srt,.txt,.md,.wav,.flac,.aiff,.pdf,.docx,.png,.jpg,.jpeg">
                </div>
            </div>

            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;flex-wrap:wrap;gap:8px;">
                <label class="field-label" style="margin-bottom:0;">Meeting Transcript / Dictated Notes</label>
                <button type="button" class="btn-secondary btn-sm" id="mtgMicBtn" onclick="toggleMeetingMic()">🔴 Start Live Mic Dictation</button>
            </div>
            <textarea id="mtgTranscript" rows="5" placeholder="Dictate live offline meeting speech, paste Zoom/Teams/Meet captions, or include 'Decision:' and 'Action Item:' lines..."></textarea>

            <div style="margin-top:12px;display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
                <button type="button" class="btn-primary" onclick="convertMeetingToPdf()">📄 Convert to PDF &amp; Save</button>
                <label style="font-size:12.5px;color:var(--text-secondary);display:inline-flex;align-items:center;gap:6px;cursor:pointer;">
                    <input type="checkbox" id="mtgSaveMemory" checked style="width:auto;"> Also index into Echo Memory
                </label>
            </div>
            <div id="mtgPdfStatus" style="margin-top:12px;"></div>
        </div>
    `;
}

function setMeetingPdfMode(mode) {
    const modeEl = document.getElementById("mtgMode");
    const locLabel = document.getElementById("mtgLocationLabel");
    const locInput = document.getElementById("mtgLocation");
    const offBtn = document.getElementById("btnModeOffline");
    const onBtn = document.getElementById("btnModeOnline");
    if (modeEl) modeEl.value = mode;
    const isOnline = mode === "Online Meeting";
    if (locLabel) locLabel.textContent = isOnline ? "Platform (Zoom / Teams / Meet)" : "Room / Location";
    if (locInput) locInput.value = isOnline ? "Google Meet / Zoom" : "Boardroom A (In-Person)";
    if (offBtn) offBtn.className = isOnline ? "btn-secondary btn-sm" : "btn-primary btn-sm";
    if (onBtn) onBtn.className = isOnline ? "btn-primary btn-sm" : "btn-secondary btn-sm";
}

let __meetingRecognizer = null;
function toggleMeetingMic() {
    const btn = document.getElementById("mtgMicBtn");
    const box = document.getElementById("mtgTranscript");
    if (__meetingRecognizer) {
        __meetingRecognizer.stop();
        __meetingRecognizer = null;
        if (btn) btn.textContent = "🔴 Start Live Mic Dictation";
        return;
    }
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
        alert("Live microphone dictation requires Chrome or Edge.");
        return;
    }
    const rec = new SpeechRecognition();
    rec.lang = "en-US";
    rec.continuous = true;
    rec.interimResults = false;
    rec.onresult = (event) => {
        for (let i = event.resultIndex; i < event.results.length; i++) {
            if (event.results[i].isFinal && box) {
                const line = event.results[i][0].transcript.trim();
                if (line) box.value = (box.value ? box.value + "\n" : "") + line;
            }
        }
    };
    rec.onend = () => {
        __meetingRecognizer = null;
        if (btn) btn.textContent = "🔴 Start Live Mic Dictation";
    };
    rec.onerror = () => {
        __meetingRecognizer = null;
        if (btn) btn.textContent = "🔴 Start Live Mic Dictation";
    };
    __meetingRecognizer = rec;
    if (btn) btn.textContent = "⏹ Stop Mic Dictation";
    rec.start();
}

async function convertMeetingToPdf() {
    const title = document.getElementById("mtgTitle")?.value.trim();
    const transcript = document.getElementById("mtgTranscript")?.value.trim();
    const fileInput = document.getElementById("mtgFileInput");
    const status = document.getElementById("mtgPdfStatus");
    if (!title) {
        status.innerHTML = `<span class="badge badge-red">Enter a meeting title first.</span>`;
        return;
    }
    if (!transcript && (!fileInput || !fileInput.files.length)) {
        status.innerHTML = `<span class="badge badge-red">Provide meeting notes/transcript or upload a meeting file (.vtt, .srt, .txt, .wav).</span>`;
        return;
    }
    status.innerHTML = `<span style="color:#60a5fa;font-size:12.5px;">Generating Meeting Minutes PDF...</span>`;

    const fd = new FormData();
    fd.append("title", title);
    fd.append("meeting_mode", document.getElementById("mtgMode")?.value || "Offline Meeting");
    fd.append("platform_or_room", document.getElementById("mtgLocation")?.value.trim() || "");
    fd.append("project", document.getElementById("mtgProject")?.value.trim() || "Core-Operations");
    const access = document.getElementById("mtgAccess")?.value || "Public";
    fd.append("access_level", access);
    fd.append("department", access === "Public" ? "Engineering" : access);
    fd.append("attendees", document.getElementById("mtgAttendees")?.value.trim() || "");
    fd.append("transcript_text", transcript || "");
    fd.append("save_to_memory", document.getElementById("mtgSaveMemory")?.checked ? "true" : "false");
    if (fileInput && fileInput.files.length) {
        fd.append("file", fileInput.files[0]);
    }

    try {
        const res = await apiRequest("/api/meetings/to-pdf", { method: "POST", body: fd });
        const token = getActiveAuthToken();
        const pdfUrl = res.doc_id ? `${API_BASE}/api/documents/${res.doc_id}/file?token=${encodeURIComponent(token)}` : "";
        status.innerHTML = `
            <div class="item-card" style="margin-bottom:0;border-color:rgba(34,197,94,0.4);">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
                    <div>
                        <strong style="color:#86efac;">✓ PDF Generated: ${escapeHTML(res.filename)}</strong>
                        <div style="font-size:12px;color:var(--text-secondary);margin-top:3px;">
                            Mode: ${escapeHTML(res.meeting_mode)} · Decisions: ${res.decisions_extracted} · Action Items: ${res.action_items_count} · Chunks: ${res.chunks_added}
                        </div>
                    </div>
                    <div style="display:flex;gap:8px;">
                        ${res.doc_id ? `<button type="button" class="btn-primary btn-sm" onclick="viewDocumentModal('${res.doc_id}')">📄 Open PDF Viewer</button>` : ""}
                        ${pdfUrl ? `<a class="btn-secondary btn-sm" style="text-decoration:none;" href="${pdfUrl}" download="${escapeHTML(res.filename)}">⬇ Download PDF</a>` : ""}
                    </div>
                </div>
            </div>
        `;
    } catch (err) {
        status.innerHTML = `<span class="badge badge-red">${escapeHTML(err.message)}</span>`;
    }
}

async function copyTextField(elementId, btn) {
    const el = document.getElementById(elementId);
    const txt = el ? (el.value !== undefined ? el.value : el.textContent) : "";
    if (!txt || !txt.trim()) {
        alert("No text available to copy yet.");
        return;
    }
    try {
        await navigator.clipboard.writeText(txt);
    } catch {
        if (el && el.select) {
            el.select();
            document.execCommand("copy");
        }
    }
    if (btn) {
        const orig = btn.textContent;
        btn.textContent = "✓ Copied!";
        setTimeout(() => { btn.textContent = orig; }, 1600);
    }
}

async function runOcrTextCopier() {
    const input = document.getElementById("ocrFileInput");
    const box = document.getElementById("ocrOutputBox");
    const msg = document.getElementById("ocrStatusMsg");
    const badge = document.getElementById("ocrEngineBadge");
    if (!input || !input.files.length) {
        msg.innerHTML = `<span class="badge badge-amber">Select a PDF or image file first.</span>`;
        return;
    }
    msg.innerHTML = `<span style="color:#60a5fa;font-size:12.5px;">Running OCR extraction...</span>`;
    const fd = new FormData();
    fd.append("file", input.files[0]);
    try {
        const res = await apiRequest("/api/ocr/extract", { method: "POST", body: fd });
        box.value = res.text || "";
        if (badge) badge.textContent = res.engine || "OCR Complete";
        msg.innerHTML = `<span class="badge badge-green">Extracted ${res.text.length} characters using ${escapeHTML(res.engine)}.</span>`;
    } catch (err) {
        msg.innerHTML = `<span class="badge badge-red">${escapeHTML(err.message)}</span>`;
    }
}

function sendOcrToLiveCapture() {
    const text = document.getElementById("ocrOutputBox")?.value.trim();
    if (!text) {
        alert("Extract OCR text first.");
        return;
    }
    const file = document.getElementById("ocrFileInput")?.files?.[0];
    const titleEl = document.getElementById("textTitle");
    const bodyEl = document.getElementById("textBody");
    if (titleEl && !titleEl.value.trim() && file) {
        titleEl.value = file.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ");
    }
    if (bodyEl) {
        bodyEl.value = text;
        bodyEl.scrollIntoView({ behavior: "smooth" });
    }
}

function getActiveAuthToken() {
    if (typeof USER_TOKEN_KEY !== "undefined" && localStorage.getItem(USER_TOKEN_KEY)) {
        return localStorage.getItem(USER_TOKEN_KEY);
    }
    if (typeof ADMIN_TOKEN_KEY !== "undefined" && localStorage.getItem(ADMIN_TOKEN_KEY)) {
        return localStorage.getItem(ADMIN_TOKEN_KEY);
    }
    return localStorage.getItem("echo_user_token") || localStorage.getItem("echo_admin_token") || "";
}

async function viewDocumentModal(docId) {
    const existing = document.getElementById("docViewerModal");
    if (existing) existing.remove();

    const modal = document.createElement("div");
    modal.id = "docViewerModal";
    modal.className = "modal-backdrop";
    modal.innerHTML = `<div class="modal-window"><div style="color:#60a5fa;">Loading PDF & Document Viewer...</div></div>`;
    document.body.appendChild(modal);

    try {
        const data = await apiRequest(`/api/documents/${docId}/view`);
        const d = data.document;
        const token = getActiveAuthToken();
        const pdfUrl = `${API_BASE}/api/documents/${docId}/file?token=${encodeURIComponent(token)}`;

        modal.innerHTML = `
            <div class="modal-window">
                <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap;">
                    <div>
                        <h2 style="font-size:18px;margin-bottom:4px;">📄 ${escapeHTML(d.title)}</h2>
                        <div style="display:flex;gap:6px;flex-wrap:wrap;font-size:12px;">
                            <span class="badge badge-blue">${escapeHTML(d.source_type)}</span>
                            <span class="badge badge-purple">${escapeHTML(d.project)}</span>
                            <span class="badge ${d.status === "superseded" ? "badge-amber" : "badge-green"}">${escapeHTML(d.status)}</span>
                            <span style="color:var(--text-muted);">${escapeHTML(d.filename)} · ${escapeHTML(d.author)} · ${escapeHTML(d.doc_date)}</span>
                        </div>
                    </div>
                    <div style="display:flex;gap:8px;">
                        <button class="btn-secondary btn-sm" onclick="copyTextField('viewerExtractedText', this)">📋 Copy Text</button>
                        ${data.has_pdf ? `<a class="btn-primary btn-sm" style="text-decoration:none;" href="${pdfUrl}" target="_blank">Open PDF Tab ↗</a>` : ""}
                        <button class="btn-danger btn-sm" onclick="document.getElementById('docViewerModal').remove()">✕ Close</button>
                    </div>
                </div>
                ${data.has_pdf ? `
                    <div class="viewer-split">
                        <iframe class="pdf-frame" src="${pdfUrl}" title="PDF Viewer"></iframe>
                        <textarea id="viewerExtractedText" class="text-reader-box" readonly>${escapeHTML(data.full_text)}</textarea>
                    </div>
                ` : `
                    <div style="margin-top:14px;">
                        <textarea id="viewerExtractedText" class="text-reader-box" readonly>${escapeHTML(data.full_text)}</textarea>
                    </div>
                `}
            </div>
        `;
    } catch (err) {
        modal.innerHTML = `
            <div class="modal-window">
                <div class="badge badge-red">${escapeHTML(err.message)}</div>
                <button class="btn-secondary btn-sm" style="margin-top:12px;align-self:flex-start;" onclick="document.getElementById('docViewerModal').remove()">Close</button>
            </div>
        `;
    }
}

function drawKnowledgeGraph(graph) {
    const stage = document.getElementById("graphStage");
    if (!stage) return;
    const w = stage.clientWidth || 860;
    const h = 460;
    const nodes = graph.nodes || [];
    const edges = graph.edges || [];

    if (!nodes.length) {
        stage.innerHTML = `<div style="padding:40px;color:var(--text-muted);">No graph entities available.</div>`;
        return;
    }

    const typeColors = {
        project: "#3b82f6",
        document: "#a855f7",
        meeting: "#38bdf8",
        event: "#f472b6",
        person: "#22c55e",
        system: "#f59e0b",
        issue: "#ef4444",
        solution: "#10b981",
        decision: "#eab308",
    };

    const pos = {};
    nodes.forEach((n, i) => {
        const ring = n.type === "project" ? 0.22 : (n.type === "document" || n.type === "meeting" || n.type === "event") ? 0.48 : 0.78;
        const angle = (2 * Math.PI * i) / nodes.length;
        pos[n.id] = {
            x: w / 2 + Math.cos(angle) * (w * 0.42 * ring),
            y: h / 2 + Math.sin(angle) * (h * 0.40 * ring),
        };
    });

    for (let iter = 0; iter < 40; iter++) {
        for (let i = 0; i < nodes.length; i++) {
            for (let j = i + 1; j < nodes.length; j++) {
                const a = pos[nodes[i].id];
                const b = pos[nodes[j].id];
                const dx = b.x - a.x;
                const dy = b.y - a.y;
                const dist = Math.hypot(dx, dy) || 1;
                if (dist < 85) {
                    const push = (85 - dist) * 0.18;
                    a.x -= (dx / dist) * push;
                    a.y -= (dy / dist) * push;
                    b.x += (dx / dist) * push;
                    b.y += (dy / dist) * push;
                }
            }
        }
        edges.forEach((e) => {
            const a = pos[e.source];
            const b = pos[e.target];
            if (!a || !b) return;
            const dx = b.x - a.x;
            const dy = b.y - a.y;
            a.x += dx * 0.04;
            a.y += dy * 0.04;
            b.x -= dx * 0.04;
            b.y -= dy * 0.04;
        });
        nodes.forEach((n) => {
            pos[n.id].x = Math.max(46, Math.min(w - 56, pos[n.id].x));
            pos[n.id].y = Math.max(48, Math.min(h - 28, pos[n.id].y));
        });
    }

    const svgEdges = edges.map((e) => {
        const a = pos[e.source];
        const b = pos[e.target];
        if (!a || !b) return "";
        const stroke = e.relation === "supersedes" ? "#f59e0b" : "#2b3b57";
        const dash = e.relation === "supersedes" ? "stroke-dasharray='4 3'" : "";
        return `<line x1="${a.x}" y1="${a.y}" x2="${b.x}" y2="${b.y}" stroke="${stroke}" ${dash} stroke-width="1.3" opacity="0.8"/>`;
    }).join("");

    const svgNodes = nodes.map((n, idx) => {
        const p = pos[n.id];
        const color = typeColors[n.type] || "#94a3b8";
        const r = n.type === "project" ? 11 : (n.type === "document" || n.type === "meeting" || n.type === "event") ? 8 : 7;
        return `
            <g style="cursor:pointer;" onclick="inspectGraphNode(${idx})">
                <circle cx="${p.x}" cy="${p.y}" r="${r + 4}" fill="${color}" opacity="0.16"></circle>
                <circle cx="${p.x}" cy="${p.y}" r="${r}" fill="${color}" stroke="#070b14" stroke-width="2"></circle>
                <text x="${p.x + r + 5}" y="${p.y + 3}" fill="#e2e8f0" font-size="10.5" font-weight="500">${escapeHTML(n.label)}</text>
            </g>
        `;
    }).join("");

    window.__graphCache = graph;
    stage.innerHTML = `<div class="graph-hud">✦ Live Evidence Network · Click any node to trace sources</div><svg width="100%" height="${h}" viewBox="0 0 ${w} ${h}">${svgEdges}${svgNodes}</svg>`;
}

function inspectGraphNode(idx) {
    const graph = window.__graphCache;
    if (!graph) return;
    const node = graph.nodes[idx];
    const connected = graph.edges.filter((e) => e.source === node.id || e.target === node.id);
    const nodeMap = Object.fromEntries(graph.nodes.map((n) => [n.id, n]));
    const insp = document.getElementById("graphInspector");
    if (!insp) return;
    insp.innerHTML = `
        <div class="item-card" style="margin-bottom:0;">
            <strong>Selected Node: ${escapeHTML(node.meta?.full_title || node.label)}</strong>
            <span class="badge badge-blue" style="margin-left:8px;">${escapeHTML(node.type)}</span>
            <div style="margin-top:10px;">
                <div style="font-size:11.5px;font-weight:700;color:var(--text-muted);margin-bottom:6px;">SOURCE-EVIDENCED RELATIONSHIPS (${connected.length})</div>
                ${connected.map((e) => {
                    const other = e.source === node.id ? nodeMap[e.target] : nodeMap[e.source];
                    return `
                        <div class="source-chip" style="margin-top:6px;">
                            <span class="badge badge-purple">${escapeHTML(e.relation)}</span>
                            <strong style="margin-left:6px;">${escapeHTML(other ? other.label : "")}</strong>
                            <span style="color:var(--text-muted);margin-left:6px;">(Source: ${escapeHTML(e.evidence_title || "")})</span>
                            ${e.evidence_snippet ? `<div style="margin-top:3px;">"${escapeHTML(e.evidence_snippet)}"</div>` : ""}
                        </div>
                    `;
                }).join("")}
            </div>
        </div>
    `;
}
