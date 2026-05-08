document.addEventListener('DOMContentLoaded', () => {
    // Tab Switching
    const navLinks = document.querySelectorAll('.nav-link');
    const tabContents = document.querySelectorAll('.tab-content');

    navLinks.forEach(link => {
        link.addEventListener('click', () => {
            const target = link.dataset.tab;
            
            navLinks.forEach(l => l.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active'));
            
            link.classList.add('active');
            document.getElementById(target).classList.add('active');
        });
    });

    // API Integration
    const searchBtn = document.getElementById('search-btn');
    const issuesTable = document.querySelector('#issues-table tbody');
    const statusText = document.getElementById('status-text');

    searchBtn.addEventListener('click', async () => {
        const lang = document.getElementById('lang-select').value;
        const org = document.getElementById('org-select').value;
        const query = document.getElementById('query-input').value;
        
        statusText.innerText = 'SCANNING MATRIX...';
        
        try {
            const response = await fetch(`/api/search?lang=${lang}&query=${org} ${query}`);
            const data = await response.json();
            
            if (data.status === 'success') {
                issuesTable.innerHTML = '';
                data.issues.forEach(issue => {
                    const tr = document.createElement('tr');
                    tr.innerHTML = `
                        <td>${issue.title}</td>
                        <td>${issue.repo}</td>
                        <td>${issue.created_at}</td>
                    `;
                    tr.addEventListener('click', () => selectIssue(issue));
                    issuesTable.appendChild(tr);
                });
                statusText.innerText = `FOUND ${data.issues.length} OPPORTUNITIES.`;
            } else {
                statusText.innerText = `SCAN ERROR: ${data.message || 'Unknown'}`;
            }
        } catch (err) {
            statusText.innerText = 'CONNECTION ERROR.';
        }
    });

    function selectIssue(issue) {
        document.getElementById('details-section').classList.remove('hidden');
        document.getElementById('detail-repo').innerText = issue.repo;
        document.getElementById('detail-title').innerText = issue.title;
        
        // Store selected issue for analysis
        window.selectedIssue = issue;
        
        // In a real app, we'd fetch readme here
        document.getElementById('doc-content').innerText = `Issue selected: ${issue.title}. Ready for analysis.`;
    }

    const analyzeBtn = document.getElementById('analyze-btn');
    const automateBtn = document.getElementById('automate-btn');
    const generatePlanBtn = document.getElementById('generate-plan-btn');
    const gotoDeployBtn = document.getElementById('goto-deploy-btn');
    const analysisResult = document.getElementById('analysis-result');

    analyzeBtn.addEventListener('click', () => {
        if (!window.selectedIssue) return;
        document.getElementById('ws-target-repo').innerText = window.selectedIssue.repo;
        document.getElementById('ws-target-title').innerText = window.selectedIssue.title;
        document.querySelector('[data-tab="workspace"]').click();
    });

    automateBtn.addEventListener('click', () => {
        if (!window.selectedIssue) return;
        document.querySelector('[data-tab="deploy"]').click();
    });

    generatePlanBtn.addEventListener('click', async () => {
        if (!window.selectedIssue) return;
        analysisResult.innerHTML = '<div class="loader">SYNTHESIZING PLAN...</div>';
        document.querySelector('[data-tab="analysis"]').click();
        
        try {
            const response = await fetch('/api/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(window.selectedIssue)
            });
            const data = await response.json();
            analysisResult.innerText = data.analysis;
        } catch (err) { analysisResult.innerText = 'Error connecting to brain.'; }
    });

    gotoDeployBtn.addEventListener('click', () => {
        document.querySelector('[data-tab="deploy"]').click();
    });

    const finalPushBtn = document.getElementById('final-push-btn');
    const deployMonitor = document.getElementById('deploy-monitor');
    const deployLogs = document.getElementById('deploy-logs');
    const prStatusVal = document.getElementById('pr-status-val');
    const companyFeedback = document.getElementById('company-feedback');

    finalPushBtn.addEventListener('click', async () => {
        if (!window.selectedIssue) return;
        
        deployMonitor.classList.remove('hidden');
        finalPushBtn.disabled = true;
        prStatusVal.innerText = 'UPLOADING...';
        
        try {
            await fetch('/api/push', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(window.selectedIssue)
            });
            
            pollDeployStatus();
        } catch (err) {
            console.error('Push failed');
        }
    });

    let deployInterval;
    function pollDeployStatus() {
        if (deployInterval) clearInterval(deployInterval);
        
        deployInterval = setInterval(async () => {
            const response = await fetch('/api/automation_status');
            const data = await response.json();
            
            deployLogs.innerHTML = data.logs.map(log => `<div class="log-entry">${log}</div>`).join('');
            deployLogs.scrollTop = deployLogs.scrollHeight;
            
            if (data.status === 'success') {
                clearInterval(deployInterval);
                prStatusVal.innerText = 'OPEN (AWAITING REVIEW)';
                prStatusVal.className = 'green';
                companyFeedback.innerText = 'Maintainers have been notified. Checking for feedback...';
                refreshReport();
            } else if (data.status === 'error') {
                clearInterval(deployInterval);
                prStatusVal.innerText = 'ERROR';
                prStatusVal.className = 'red';
            }
        }, 1000);
    }

    // ── LEARNING LAB ──────────────────────────────────────────────
    const explainBtn = document.getElementById('explain-btn');
    const termInput = document.getElementById('term-input');
    const termResult = document.getElementById('term-result');
    const responseCard = document.getElementById('lab-response-card');
    const decodedHistory = document.getElementById('decoded-history');
    const topicBtns = document.querySelectorAll('.topic-btn');
    const decodedTerms = [];

    // Topic button clicks
    topicBtns.forEach(btn => {
        btn.addEventListener('click', () => {
            const term = btn.dataset.term;
            termInput.value = term;
            
            // Visual active state
            topicBtns.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            
            decodeTerm(term);
        });
    });

    // Decode button click
    explainBtn.addEventListener('click', () => {
        const term = termInput.value.trim();
        if (!term) return;
        topicBtns.forEach(b => b.classList.remove('active'));
        decodeTerm(term);
    });

    // Enter key support
    termInput.addEventListener('keydown', (e) => {
        if (e.key === 'Enter') {
            e.preventDefault();
            explainBtn.click();
        }
    });

    async function decodeTerm(term) {
        // Show loader
        responseCard.classList.add('loading');
        termResult.innerHTML = `
            <div class="lab-loader">
                <div class="lab-loader-spinner"></div>
                <span class="lab-loader-text">DECODING: ${term.toUpperCase()}...</span>
            </div>
        `;

        try {
            const response = await fetch('/api/explain_term', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ term })
            });
            const data = await response.json();
            responseCard.classList.remove('loading');

            if (data.status === 'success') {
                // Format the response with structure
                const formatted = formatExplanation(data.explanation);
                termResult.innerHTML = `
                    <div class="ai-explanation">
                        <div class="ai-explanation-header">
                            <span class="ai-term-badge">${term}</span>
                        </div>
                        <div class="ai-explanation-body">${formatted}</div>
                    </div>
                `;

                // Add to history
                addToHistory(term);
            } else {
                termResult.innerHTML = `
                    <div class="ai-explanation">
                        <div class="ai-explanation-header">
                            <span class="ai-term-badge" style="background:#ef4444">ERROR</span>
                        </div>
                        <div class="ai-explanation-body" style="color:#f87171">${data.message || 'Unknown error'}</div>
                    </div>
                `;
            }
        } catch (err) {
            responseCard.classList.remove('loading');
            termResult.innerHTML = `
                <div class="ai-explanation">
                    <div class="ai-explanation-header">
                        <span class="ai-term-badge" style="background:#ef4444">CONNECTION ERROR</span>
                    </div>
                    <div class="ai-explanation-body" style="color:#f87171">Could not reach the AI engine. Is the server running?</div>
                </div>
            `;
        }
    }

    function formatExplanation(text) {
        // Bold markdown-style **text**
        let formatted = text.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        // Convert newlines to breaks
        formatted = formatted.replace(/\n/g, '<br>');
        // Highlight numbered steps (1. 2. 3.)
        formatted = formatted.replace(/(\d+)\.\s/g, '<br><strong style="color:var(--primary)">$1.</strong> ');
        return formatted;
    }

    function addToHistory(term) {
        if (decodedTerms.includes(term.toLowerCase())) return;
        decodedTerms.push(term.toLowerCase());

        // Clear the placeholder text
        if (decodedTerms.length === 1) {
            decodedHistory.innerHTML = '';
        }

        const chip = document.createElement('span');
        chip.className = 'decoded-chip';
        chip.textContent = term;
        chip.addEventListener('click', () => {
            termInput.value = term;
            decodeTerm(term);
        });
        decodedHistory.prepend(chip);
    }

    // ── REPORT TAB ──────────────────────────────────────────────────
    const refreshReportBtn = document.getElementById('refresh-report-btn');
    refreshReportBtn.addEventListener('click', refreshReport);

    // Code tab switching
    document.querySelectorAll('.code-tab').forEach(tab => {
        tab.addEventListener('click', () => {
            document.querySelectorAll('.code-tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.code-pane').forEach(p => p.classList.remove('active'));
            tab.classList.add('active');
            const view = tab.dataset.codeView;
            document.getElementById(`code-${view}`).classList.add('active');
        });
    });

    async function refreshReport() {
        const response = await fetch('/api/report');
        const data = await response.json();

        // Badge + Title
        const badge = document.getElementById('report-badge');
        const title = document.getElementById('report-title');
        const repoName = document.getElementById('report-repo-name');
        const prLink = document.getElementById('report-pr-link');

        if (data.success === 'PR LIVE') {
            badge.textContent = 'PR LIVE';
            badge.className = 'report-status-badge live';
            title.textContent = data.issue;
            if (data.pr_url) {
                prLink.href = data.pr_url;
                prLink.style.display = 'inline-block';
            }
        } else {
            badge.textContent = data.success || 'AWAITING';
            badge.className = 'report-status-badge';
            title.textContent = data.issue || 'No contribution yet';
            prLink.style.display = 'none';
        }
        repoName.textContent = data.repo || '-';

        // Explanation
        const explanationEl = document.getElementById('report-explanation');
        explanationEl.textContent = data.explanation || 'Submit a contribution to see the reasoning here.';

        // Code Viewer
        const filePath = document.getElementById('report-file-path');
        const codeBefore = document.getElementById('code-before');
        const codeAfter = document.getElementById('code-after');
        filePath.textContent = data.target_file || '-';
        codeBefore.textContent = data.original_code || 'Original code will appear here after a contribution.';
        codeAfter.textContent = data.new_code || 'Modified code will appear here after a contribution.';

        // Key Changes
        const keyChangesEl = document.getElementById('report-key-changes');
        if (data.key_changes) {
            const formatted = data.key_changes
                .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
                .replace(/- /g, '<br>• ')
                .replace(/\n/g, '<br>');
            keyChangesEl.innerHTML = formatted;
        } else {
            keyChangesEl.innerHTML = '<p class="text-dim">No changes recorded yet.</p>';
        }

        // Terms Glossary
        const termsEl = document.getElementById('report-terms');
        if (data.terms_used) {
            const lines = data.terms_used.split('\n').filter(l => l.trim());
            let termsHtml = '';
            lines.forEach(line => {
                // Try to parse "Term: definition" or "- Term: definition"
                const cleaned = line.replace(/^[-•*]\s*/, '').trim();
                const colonIdx = cleaned.indexOf(':');
                if (colonIdx > 0) {
                    const name = cleaned.substring(0, colonIdx).trim();
                    const def = cleaned.substring(colonIdx + 1).trim();
                    termsHtml += `<div class="term-item" onclick="document.getElementById('term-input').value='${name}'; document.querySelector('[data-tab=workspace]').click();">
                        <div class="term-name">${name}</div>
                        <div class="term-def">${def}</div>
                    </div>`;
                } else {
                    termsHtml += `<div class="term-item">
                        <div class="term-name">${cleaned}</div>
                    </div>`;
                }
            });
            termsEl.innerHTML = termsHtml;
        } else {
            termsEl.innerHTML = '<p class="text-dim">Technical terms from the fix will appear here.</p>';
        }
    }

    const setupBtn = document.getElementById('save-setup-btn');
    setupBtn.addEventListener('click', async () => {
        const token = document.getElementById('gh-token').value;
        const status = document.getElementById('setup-status');
        
        const response = await fetch('/api/init', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ token })
        });
        const data = await response.json();
        status.innerText = data.message;
    });

    // Initial load
    refreshReport();
});
