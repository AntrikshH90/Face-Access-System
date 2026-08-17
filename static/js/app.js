// VOLTEX FACE ACCESS SYSTEM - FRONTEND APP CONTROLLER

document.addEventListener('DOMContentLoaded', () => {
    // 1. Clock Updates
    function updateClock() {
        const now = new Date();
        const clockEl = document.getElementById('system-clock');
        if (clockEl) {
            clockEl.textContent = now.toLocaleTimeString('en-US', {
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit',
                hour12: true
            });
        }
    }
    setInterval(updateClock, 1000);
    updateClock();

    // 2. Fetch and Update System Status
    async function fetchStatus() {
        try {
            const res = await fetch('/api/status');
            if (!res.ok) return;
            const data = await res.json();

            // Update Gate Pill
            const gatePill = document.getElementById('gate-status-pill');
            const gateIcon = document.getElementById('gate-status-icon');
            const gateText = document.getElementById('gate-status-text');

            if (data.gate_unlocked) {
                gatePill.className = 'status-pill unlocked';
                gateIcon.className = 'fa-solid fa-lock-open';
                gateText.textContent = 'GATE UNLOCKED';
            } else {
                gatePill.className = 'status-pill locked';
                gateIcon.className = 'fa-solid fa-lock';
                gateText.textContent = 'GATE LOCKED';
            }

            // Update Metrics
            document.getElementById('stat-total').textContent = data.stats.total_today || 0;
            document.getElementById('stat-granted').textContent = data.stats.granted_today || 0;
            document.getElementById('stat-denied').textContent = data.stats.denied_today || 0;

            // Camera source name
            document.getElementById('camera-source-name').textContent = data.camera_mode === 'esp32' ? 'ESP32-CAM (STREAM)' : 'WEBCAM (DEV 0)';

            // Last detected user
            if (data.last_user) {
                document.getElementById('last-detected-name').textContent = `User: ${data.last_user}`;
            }

        } catch (err) {
            console.error('Error fetching status:', err);
        }
    }
    setInterval(fetchStatus, 2000);
    fetchStatus();

    // 3. Fetch Users List
    async function fetchUsers() {
        try {
            const res = await fetch('/api/users');
            if (!res.ok) return;
            const users = await res.json();
            const container = document.getElementById('users-list');
            
            if (users.length === 0) {
                container.innerHTML = '<span class="text-muted" style="font-size:12px;">No authorized users yet. Click Add User to register.</span>';
                return;
            }

            container.innerHTML = users.map(u => `
                <div class="user-chip">
                    <i class="fa-solid fa-user-check"></i>
                    <span>${u.name}</span>
                    <span class="count">${u.images_count} photos</span>
                </div>
            `).join('');

        } catch (err) {
            console.error('Error fetching users:', err);
        }
    }
    fetchUsers();

    // 4. Fetch & Render Logs Table
    let currentSearch = '';
    let currentFilter = 'ALL';

    async function fetchLogs() {
        try {
            const url = `/api/logs?search=${encodeURIComponent(currentSearch)}&status=${encodeURIComponent(currentFilter)}`;
            const res = await fetch(url);
            if (!res.ok) return;
            const logs = await res.json();

            const tbody = document.getElementById('logs-table-body');
            if (logs.length === 0) {
                tbody.innerHTML = '<tr><td colspan="7" style="text-align:center; padding: 20px; color:#64748b;">No access logs recorded yet.</td></tr>';
                return;
            }

            tbody.innerHTML = logs.map(l => {
                const isGranted = l.status === 'GRANTED';
                const statusBadge = isGranted
                    ? `<span class="badge badge-granted"><i class="fa-solid fa-circle-check"></i> GRANTED</span>`
                    : `<span class="badge badge-denied"><i class="fa-solid fa-circle-xmark"></i> DENIED</span>`;

                const snapBtn = l.snapshot
                    ? `<a href="/${l.snapshot}" target="_blank" style="color:var(--primary); font-size:12px;"><i class="fa-solid fa-image"></i> View</a>`
                    : `<span style="color:#64748b; font-size:12px;">N/A</span>`;

                return `
                    <tr>
                        <td class="time-cell">${l.time}</td>
                        <td>${l.date}</td>
                        <td style="font-weight:600;">${l.name}</td>
                        <td><span style="font-size:12px; color:#94a3b8;">${l.event_type || 'ENTRY'}</span></td>
                        <td>${statusBadge}</td>
                        <td>${l.confidence ? l.confidence : '-'}</td>
                        <td>${snapBtn}</td>
                    </tr>
                `;
            }).join('');

        } catch (err) {
            console.error('Error fetching logs:', err);
        }
    }

    setInterval(fetchLogs, 3000);
    fetchLogs();

    // Search and Filter Listeners
    const searchInput = document.getElementById('log-search-input');
    const filterSelect = document.getElementById('log-status-filter');

    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            currentSearch = e.target.value;
            fetchLogs();
        });
    }

    if (filterSelect) {
        filterSelect.addEventListener('change', (e) => {
            currentFilter = e.target.value;
            fetchLogs();
        });
    }

    // 5. Manual Gate Control Buttons
    const unlockBtn = document.getElementById('unlock-gate-btn');
    const lockBtn = document.getElementById('lock-gate-btn');

    if (unlockBtn) {
        unlockBtn.addEventListener('click', async () => {
            try {
                unlockBtn.disabled = true;
                unlockBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> UNLOCKING...';
                await fetch('/api/gate/unlock', { method: 'POST' });
                setTimeout(() => {
                    unlockBtn.disabled = false;
                    unlockBtn.innerHTML = '<i class="fa-solid fa-key"></i> MANUALLY OPEN GATE (5s)';
                    fetchStatus();
                }, 1000);
            } catch (err) {
                alert('Failed to send unlock command');
            }
        });
    }

    if (lockBtn) {
        lockBtn.addEventListener('click', async () => {
            try {
                await fetch('/api/gate/lock', { method: 'POST' });
                fetchStatus();
            } catch (err) {
                alert('Failed to send lock command');
            }
        });
    }

    // 6. User Enrollment Modal Logic
    const enrollModal = document.getElementById('enroll-modal');
    const openEnrollBtn = document.getElementById('open-enroll-btn');
    const closeEnrollBtn = document.getElementById('close-enroll-modal');
    const cancelEnrollBtn = document.getElementById('cancel-enroll-btn');
    const enrollForm = document.getElementById('enroll-form');

    if (openEnrollBtn) openEnrollBtn.addEventListener('click', () => enrollModal.classList.add('active'));
    if (closeEnrollBtn) closeEnrollBtn.addEventListener('click', () => enrollModal.classList.remove('active'));
    if (cancelEnrollBtn) cancelEnrollBtn.addEventListener('click', () => enrollModal.classList.remove('active'));

    if (enrollForm) {
        enrollForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const name = document.getElementById('enroll-name').value.trim();
            const samples = parseInt(document.getElementById('enroll-samples').value) || 20;

            if (!name) return;

            const submitBtn = document.getElementById('start-capture-btn');
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="fa-solid fa-spinner fa-spin"></i> Capturing & Training...';

            try {
                const res = await fetch('/api/users/add', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name, samples })
                });
                const data = await res.json();

                if (res.ok) {
                    alert(data.message || 'User registered and model trained successfully!');
                    enrollModal.classList.remove('active');
                    document.getElementById('enroll-name').value = '';
                    fetchUsers();
                } else {
                    alert(data.error || 'Failed to capture photos');
                }
            } catch (err) {
                alert('Server error during user registration.');
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="fa-solid fa-camera"></i> Start Capture & Train';
            }
        });
    }

    // 7. Settings Modal Logic
    const settingsModal = document.getElementById('settings-modal');
    const openSettingsBtn = document.getElementById('open-settings-btn');
    const closeSettingsBtn = document.getElementById('close-settings-modal');
    const cancelSettingsBtn = document.getElementById('cancel-settings-btn');
    const settingsForm = document.getElementById('settings-form');
    const confSlider = document.getElementById('confidence-threshold');
    const confValSpan = document.getElementById('conf-val');

    if (openSettingsBtn) {
        openSettingsBtn.addEventListener('click', async () => {
            // Load current settings from backend
            try {
                const res = await fetch('/api/settings');
                if (res.ok) {
                    const s = await res.json();
                    document.getElementById('camera-mode').value = s.camera_mode || 'webcam';
                    document.getElementById('esp32-ip').value = s.esp32_ip || '';
                    document.getElementById('esp32-relay-url').value = s.esp32_relay_url || '';
                    document.getElementById('confidence-threshold').value = s.confidence_threshold || 75;
                    document.getElementById('conf-val').textContent = s.confidence_threshold || 75;
                    document.getElementById('debounce-sec').value = s.debounce_seconds || 5;
                }
            } catch (err) {
                console.error('Failed to load settings:', err);
            }
            settingsModal.classList.add('active');
        });
    }

    if (closeSettingsBtn) closeSettingsBtn.addEventListener('click', () => settingsModal.classList.remove('active'));
    if (cancelSettingsBtn) cancelSettingsBtn.addEventListener('click', () => settingsModal.classList.remove('active'));

    if (confSlider && confValSpan) {
        confSlider.addEventListener('input', (e) => {
            confValSpan.textContent = e.target.value;
        });
    }

    if (settingsForm) {
        settingsForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const config = {
                camera_mode: document.getElementById('camera-mode').value,
                esp32_ip: document.getElementById('esp32-ip').value.trim(),
                esp32_relay_url: document.getElementById('esp32-relay-url').value.trim(),
                confidence_threshold: parseInt(document.getElementById('confidence-threshold').value),
                debounce_seconds: parseInt(document.getElementById('debounce-sec').value)
            };

            try {
                const res = await fetch('/api/settings', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(config)
                });
                if (res.ok) {
                    alert('Settings updated successfully!');
                    settingsModal.classList.remove('active');
                    fetchStatus();
                } else {
                    alert('Failed to update settings');
                }
            } catch (err) {
                alert('Error updating settings');
            }
        });
    }
});
