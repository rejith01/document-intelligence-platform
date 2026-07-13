// API_BASE comes from auth.js

const params = new URLSearchParams(window.location.search);
const documentId = params.get('id');

const docTitle = document.getElementById('doc-title');
const docSubtitle = document.getElementById('doc-subtitle');
const overviewContainer = document.getElementById('document-overview');
const latestFactsContainer = document.getElementById('latest-facts');
const factHistoryContainer = document.getElementById('fact-history');
const workflowStepsContainer = document.getElementById('workflow-steps');
const auditTrailContainer = document.getElementById('audit-trail');
// Edit modal elements
const editFactsBtn = document.getElementById('edit-facts-btn');
const editFactsModal = document.getElementById('edit-facts-modal');
const editFactsContainer = document.getElementById('edit-facts-container');
const saveFactsBtn = document.getElementById('save-facts-btn');
const cancelFactsBtn = document.getElementById('cancel-facts-btn');

let currentFacts = [];
let latestFactSnapshot = null;

function formatTimestamp(value) {
    if (!value) return '-';

    return new Date(value.replace(' ', 'T') + 'Z').toLocaleString('en-IN', {
        dateStyle: 'medium',
        timeStyle: 'short'
    });
}

async function initDocumentPage() {
    if (!documentId) {
        docTitle.textContent = 'Document not found';
        docSubtitle.textContent = 'Missing document id.';
        return;
    }

    setupEventListeners();
    await loadDocumentPage();
}

async function loadDocumentPage() {
    try {
        const [documentResponse, factsResponse, workflowStepsResponse, auditLogsResponse] = await Promise.all([
            fetch(`${API_BASE}/documents/${documentId}`, {
                headers: {
                    'Authorization': `Bearer ${auth.getToken()}`
                }
            }),
            fetch(`${API_BASE}/documents/${documentId}/facts`, {
                headers: {
                    'Authorization': `Bearer ${auth.getToken()}`
                }
            }),
            fetch(`${API_BASE}/documents/${documentId}/workflow-steps`, {
                headers: {
                    'Authorization': `Bearer ${auth.getToken()}`
                }
            }),
            fetch(`${API_BASE}/documents/${documentId}/audit-logs`, {
                headers: {
                    'Authorization': `Bearer ${auth.getToken()}`
                }
            })
        ]);

        if (
            documentResponse.status === 401 ||
            factsResponse.status === 401 ||
            workflowStepsResponse.status === 401 ||
            auditLogsResponse.status === 401
        ) {
            auth.logout();
            return;
        }

        if (!documentResponse.ok) throw new Error('Failed to fetch document');
        if (!factsResponse.ok) throw new Error('Failed to fetch facts');
        if (!workflowStepsResponse.ok) throw new Error('Failed to fetch workflow steps');
        if (!auditLogsResponse.ok) throw new Error('Failed to fetch audit logs');

        const doc = await documentResponse.json();
        const facts = await factsResponse.json();
        const workflowSteps = await workflowStepsResponse.json();
        const auditLogs = await auditLogsResponse.json();

        currentFacts = facts;
        latestFactSnapshot = facts && facts.length > 0 ? facts[0] : null;

        renderDocumentOverview(doc, facts);
        renderLatestFacts(facts);
        renderWorkflowSteps(workflowSteps);
        renderAuditTrail(auditLogs);
        renderFactHistory(facts);
    } catch (error) {
        console.error('Document detail page error:', error);
        docTitle.textContent = 'Error loading document';
        docSubtitle.textContent = 'Please try again.';
    }
}

function renderDocumentOverview(doc, facts) {
    if (!doc) {
        docTitle.textContent = 'Document not found';
        docSubtitle.textContent = 'This document could not be loaded.';
        overviewContainer.innerHTML = '<p>No document overview available.</p>';
        return;
    }

    docTitle.textContent = doc.name || 'Document';
    docSubtitle.textContent = `Status: ${doc.status || 'UNKNOWN'}`;

    const latestFact = facts && facts.length > 0 ? facts[0] : null;
    const latestFactData = latestFact?.facts || {};

    const documentType = latestFactData.document_type
        ? formatPlainValue(latestFactData.document_type)
        : '-';

    const classificationConfidence =
        latestFactData.classification_confidence !== undefined &&
        latestFactData.classification_confidence !== null
            ? latestFactData.classification_confidence
            : '-';

    overviewContainer.innerHTML = `
        <div class="fact-item">
            <span class="fact-key">Document ID</span>
            <span class="fact-value">${doc.id || '-'}</span>
        </div>

        <div class="fact-item">
            <span class="fact-key">Uploaded At</span>
            <span class="fact-value">${formatTimestamp(doc.created_at)}</span>
        </div>

        <div class="fact-item">
            <span class="fact-key">Status</span>
            <span class="fact-value">${doc.status || '-'}</span>
        </div>

        <div class="fact-item">
            <span class="fact-key">Document Type</span>
            <span class="fact-value">${documentType}</span>
        </div>

        <div class="fact-item">
            <span class="fact-key">Classification Confidence</span>
            <span class="fact-value">${classificationConfidence}</span>
        </div>

        <div class="fact-item">
            <span class="fact-key">Snapshot Count</span>
            <span class="fact-value">${facts?.length || 0}</span>
        </div>

        <div class="fact-item">
            <span class="fact-key">Latest Snapshot At</span>
            <span class="fact-value">${latestFact ? formatTimestamp(latestFact.created_at) : '-'}</span>
        </div>

        <div class="fact-item">
            <span class="fact-key">Workflow Run ID</span>
            <span class="fact-value">${doc.workflow_run_id || '-'}</span>
        </div>

        <div class="fact-item">
            <span class="fact-key">Document Version ID</span>
            <span class="fact-value">${latestFact?.document_version_id || '-'}</span>
        </div>
    `;
}

function renderLatestFacts(facts) {
    if (!facts || facts.length === 0) {
        latestFactsContainer.innerHTML = '<p>No facts extracted yet.</p>';
        if (editFactsBtn) editFactsBtn.style.display = 'none';
        return;
    }

    if (editFactsBtn) editFactsBtn.style.display = 'inline-flex';

    const latest = facts[0];
    const factData = latest.facts || {};

    latestFactsContainer.innerHTML = Object.entries(factData).map(([key, value]) => `
        <div class="fact-item">
            <span class="fact-key">${formatKey(key)}</span>
            <span class="fact-value">${renderFactValue(value)}</span>
        </div>
    `).join('');
}

function renderWorkflowSteps(steps) {
    if (!workflowStepsContainer) return;

    if (!steps || steps.length === 0) {
        workflowStepsContainer.innerHTML = '<p>No workflow steps available.</p>';
        return;
    }

    workflowStepsContainer.innerHTML = `
        <div style="overflow-x:auto;">
            <table style="width:100%; border-collapse: collapse;">
                <thead>
                    <tr style="text-align:left; border-bottom: 1px solid rgba(255,255,255,0.08);">
                        <th style="padding: 12px 8px;">Order</th>
                        <th style="padding: 12px 8px;">Step</th>
                        <th style="padding: 12px 8px;">Status</th>
                        <th style="padding: 12px 8px;">Error</th>
                    </tr>
                </thead>
                <tbody>
                    ${steps.map(step => `
                        <tr style="border-bottom: 1px solid rgba(255,255,255,0.05);">
                            <td style="padding: 12px 8px;">${step.step_order ?? '-'}</td>
                            <td style="padding: 12px 8px;">${escapeHtml(formatKey(step.step_name || ''))}</td>
                            <td style="padding: 12px 8px;">
                                <span class="status-badge status-completed">
                                    ${escapeHtml((step.status || 'unknown').toUpperCase())}
                                </span>
                            </td>
                            <td style="padding: 12px 8px; color: var(--text-secondary, #aaa);">
                                ${step.error_message ? escapeHtml(step.error_message) : '-'}
                            </td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
}


function renderAuditTrail(logs) {
    if (!auditTrailContainer) return;

    const visibleLogs = (logs || []).filter(
        log => !['WORKFLOW_STARTED', 'WORKFLOW_COMPLETED'].includes(log.action)
    );

    if (visibleLogs.length === 0) {
        auditTrailContainer.innerHTML = '<p>No audit events available.</p>';
        return;
    }

    auditTrailContainer.innerHTML = visibleLogs.map(log => {
        const metadata = log.event_metadata || {};
        const prettyMetadata = formatAuditMetadata(log.action, metadata);

        return `
            <div class="card" style="margin-bottom: 16px; padding: 16px;">
                <div style="display:flex; justify-content:space-between; align-items:center; gap:12px; margin-bottom:10px; flex-wrap:wrap;">
                    <div>
                        <strong>${escapeHtml(log.action || 'UNKNOWN_ACTION')}</strong>
                    </div>
                    <div style="color: var(--text-secondary, #aaa); font-size: 0.9rem;">
                        ${formatTimestamp(log.created_at)}
                    </div>
                </div>

                <div style="margin-bottom: 8px; color: var(--text-secondary, #aaa); font-size: 0.92rem;">
                    Actor: ${escapeHtml(log.actor || '-')} • Entity: ${escapeHtml(log.entity_type || '-')}
                </div>

                <div style="margin-top: 12px;">
                    ${prettyMetadata}
                </div>
            </div>
        `;
    }).join('');
}


function formatAuditMetadata(action, metadata) {
    if (!metadata || typeof metadata !== 'object') {
        return '<div style="color: var(--text-secondary, #aaa);">No metadata</div>';
    }

    if (action === 'DOCUMENT_UPLOADED') {
        return `
            <div class="fact-list">
                <div class="fact-item">
                    <span class="fact-key">Document Name</span>
                    <span class="fact-value">${formatValue(metadata.document_name)}</span>
                </div>
                <div class="fact-item">
                    <span class="fact-key">Workflow Run ID</span>
                    <span class="fact-value">${formatValue(metadata.workflow_run_id)}</span>
                </div>
                <div class="fact-item">
                    <span class="fact-key">Document Version ID</span>
                    <span class="fact-value">${formatValue(metadata.document_version_id)}</span>
                </div>
                <div class="fact-item">
                    <span class="fact-key">Uploaded By</span>
                    <span class="fact-value">${formatValue(metadata.uploaded_by)}</span>
                </div>
            </div>
        `;
    }

    if (action === 'MANUAL_FACT_DIFF_RECORDED') {
        const diff = metadata.diff || {};
        const diffEntries = Object.entries(diff);

        if (diffEntries.length === 0) {
            return '<div style="color: var(--text-secondary, #aaa);">No field-level diff available.</div>';
        }

        return `
            <div class="fact-list">
                ${diffEntries.map(([field, values]) => `
                    <div class="fact-item">
                        <span class="fact-key">${formatKey(field)}</span>
                        <span class="fact-value">
                            ${formatValue(values.old)} → ${formatValue(values.new)}
                        </span>
                    </div>
                `).join('')}
            </div>
        `;
    }

    if (action === 'MANUAL_FACT_SNAPSHOT_CREATED') {
        return `
            <div class="fact-list">
                <div class="fact-item">
                    <span class="fact-key">Edited By</span>
                    <span class="fact-value">${formatValue(metadata.edited_by)}</span>
                </div>
                <div class="fact-item">
                    <span class="fact-key">Changed Field Count</span>
                    <span class="fact-value">${formatValue(metadata.changed_field_count)}</span>
                </div>
                <div class="fact-item">
                    <span class="fact-key">Previous Fact ID</span>
                    <span class="fact-value">${formatValue(metadata.previous_fact_id)}</span>
                </div>
            </div>
        `;
    }

    return `
        <pre style="
            white-space: pre-wrap;
            word-break: break-word;
            background: #111a2e;
            padding: 12px;
            border-radius: 12px;
            overflow-x: auto;
            margin: 0;
        ">${escapeHtml(JSON.stringify(metadata, null, 2))}</pre>
    `;
}

function renderFactHistory(facts) {
    if (!facts || facts.length === 0) {
        factHistoryContainer.innerHTML = '<p>No fact history available.</p>';
        return;
    }

    const latestExtractedIndex = facts.findIndex(
        fact => fact.workflow_run_id !== 'manual_tweak'
    );

    factHistoryContainer.innerHTML = facts.map((fact, index) => {
        const factData = fact.facts || {};
        const isLatestOverall = index === 0;
        const isManualEdit = fact.workflow_run_id === 'manual_tweak';
        const isLatestExtracted = !isManualEdit && index === latestExtractedIndex;

        const snapshotNumber = facts.length - index;

        let badgeLabel = 'Extracted Snapshot';

        if (isManualEdit && isLatestOverall) {
            badgeLabel = 'Latest Manual Edit';
        } else if (isManualEdit) {
            badgeLabel = 'Manual Edit';
        } else if (isLatestExtracted && isLatestOverall) {
            badgeLabel = 'Latest Extracted';
        } else if (isLatestExtracted) {
            badgeLabel = 'Original Extracted';
        }

        return `
            <div class="card" style="margin-bottom: 16px; padding: 16px;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
                    <div>
                        <strong>Snapshot ${snapshotNumber}</strong>
                    </div>
                    <div class="status-badge status-completed" style="font-size: 0.75rem;">
                        ${badgeLabel}
                    </div>
                </div>

                <div style="margin-bottom: 12px; color: var(--text-secondary, #aaa); font-size: 0.9rem;">
                    Created: ${formatTimestamp(fact.created_at)}
                </div>

                <div style="margin-bottom: 12px; color: var(--text-secondary, #aaa); font-size: 0.9rem;">
                    Workflow Run: ${fact.workflow_run_id || '-'}
                </div>

                ${fact.edited_by ? `
                    <div style="margin-bottom: 12px; color: var(--text-secondary, #aaa); font-size: 0.9rem;">
                        Edited By: ${escapeHtml(String(fact.edited_by))}
                    </div>
                ` : ''}

                <div class="fact-list">
                    ${Object.entries(factData).map(([key, value]) => `
                        <div class="fact-item">
                            <span class="fact-key">${formatKey(key)}</span>
                            <span class="fact-value">${renderFactValue(value)}</span>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    }).join('');
}

function openEditFactsModal() {
    if (!latestFactSnapshot || !latestFactSnapshot.facts) {
        alert('No facts available to edit.');
        return;
    }

    const factData = latestFactSnapshot.facts;

    editFactsContainer.innerHTML = Object.entries(factData).map(([key, value]) => `
        <div class="fact-item" style="margin-bottom: 12px;">
            <span class="fact-key">${formatKey(key)}</span>
            <input
                type="text"
                class="fact-edit-input"
                data-key="${key}"
                value="${escapeHtml(value === null || value === undefined ? '' : serializeForEdit(value))}"
                style="
                    width: 100%;
                    margin-top: 8px;
                    padding: 10px 12px;
                    border-radius: 10px;
                    border: 1px solid rgba(255,255,255,0.08);
                    background: #111a2e;
                    color: #fff;
                    outline: none;
                "
            />
        </div>
    `).join('');

    editFactsModal.style.display = 'flex';
}

function closeEditFactsModal() {
    if (editFactsModal) {
        editFactsModal.style.display = 'none';
    }
}

async function saveEditedFacts() {
    if (!documentId) return;

    const inputs = editFactsContainer.querySelectorAll('.fact-edit-input');
    const updatedFacts = {};

    inputs.forEach(input => {
        const key = input.dataset.key;
        const rawValue = input.value.trim();
        updatedFacts[key] = parseEditedValue(rawValue);
    });

    try {
        const response = await fetch(`${API_BASE}/documents/${documentId}/facts`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${auth.getToken()}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(updatedFacts)
        });

        if (response.status === 401) {
            auth.logout();
            return;
        }

        if (!response.ok) {
            let errorMessage = 'Failed to save edited facts.';

            try {
                const errorBody = await response.json();
                if (errorBody?.detail) {
                    errorMessage = errorBody.detail;
                }
            } catch (_) {
                // ignore JSON parse failure and keep default message
            }

            throw new Error(errorMessage);
        }

        closeEditFactsModal();
        await loadDocumentPage();
        alert('Manual fact snapshot saved successfully.');
    } catch (error) {
        console.error('Save edited facts error:', error);
        alert(error.message || 'Failed to save edited facts.');
    }
}

function parseEditedValue(rawValue) {
    if (rawValue === '') return '';

    // JSON array / object support
    if (
        (rawValue.startsWith('[') && rawValue.endsWith(']')) ||
        (rawValue.startsWith('{') && rawValue.endsWith('}'))
    ) {
        try {
            return JSON.parse(rawValue);
        } catch {
            // fall through and treat as plain string
        }
    }

    if (!isNaN(rawValue) && rawValue.trim() !== '') {
        return Number(rawValue);
    }

    if (rawValue === 'true') return true;
    if (rawValue === 'false') return false;

    return rawValue;
}

function setupEventListeners() {
    if (editFactsBtn) {
        editFactsBtn.addEventListener('click', openEditFactsModal);
    }

    if (cancelFactsBtn) {
        cancelFactsBtn.addEventListener('click', closeEditFactsModal);
    }

    if (saveFactsBtn) {
        saveFactsBtn.addEventListener('click', saveEditedFacts);
    }

    window.addEventListener('click', (e) => {
        if (e.target === editFactsModal) {
            closeEditFactsModal();
        }
    });
}

function formatKey(key) {
    return key.replace(/_/g, ' ').replace(/\b\w/g, c => c.toUpperCase());
}

function formatPlainValue(value) {
    if (value === null || value === undefined) return '-';
    if (Array.isArray(value)) return value.join(', ');
    if (typeof value === 'object') return JSON.stringify(value);
    return String(value);
}

function formatValue(value) {
    return escapeHtml(formatPlainValue(value));
}

function renderFactValue(value) {
    if (value === null || value === undefined) {
        return '-';
    }

    // Arrays => pretty stacked items
    if (Array.isArray(value)) {
        if (value.length === 0) return '-';

        return `
            <div style="display:flex; flex-direction:column; gap:8px;">
                ${value.map(item => `
                    <div style="
                        padding:10px 12px;
                        border-radius:10px;
                        background:#111a2e;
                        border:1px solid rgba(255,255,255,0.05);
                        line-height:1.5;
                        white-space:normal;
                        word-break:break-word;
                    ">
                        ${escapeHtml(formatPlainValue(item))}
                    </div>
                `).join('')}
            </div>
        `;
    }

    // Nested objects => key/value blocks
    if (typeof value === 'object') {
        const entries = Object.entries(value);
        if (entries.length === 0) return '-';

        return `
            <div style="display:flex; flex-direction:column; gap:8px;">
                ${entries.map(([k, v]) => `
                    <div style="
                        padding:10px 12px;
                        border-radius:10px;
                        background:#111a2e;
                        border:1px solid rgba(255,255,255,0.05);
                        line-height:1.5;
                        white-space:normal;
                        word-break:break-word;
                    ">
                        <strong>${escapeHtml(formatKey(k))}:</strong> ${escapeHtml(formatPlainValue(v))}
                    </div>
                `).join('')}
            </div>
        `;
    }

    return escapeHtml(String(value));
}

function serializeForEdit(value) {
    if (Array.isArray(value) || (value && typeof value === 'object')) {
        return JSON.stringify(value);
    }
    return String(value);
}

function escapeHtml(value) {
    return String(value)
        .replace(/&/g, '&amp;')
        .replace(/"/g, '&quot;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;');
}

initDocumentPage();

// =====================================================
// RAG Question Answering
// =====================================================

async function askDocumentQuestion() {

    const questionInput = document.getElementById("rag-question");
    const loading = document.getElementById("rag-loading");
    const answerContainer = document.getElementById("rag-answer-container");
    const answerText = document.getElementById("rag-answer-text");
    const answerMeta = document.getElementById("rag-answer-meta");
    const ambiguity = document.getElementById("rag-ambiguity");

    const question = questionInput.value.trim();
    const askButton = document.getElementById("ask-ai-btn");

    if (!question) {
        alert("Please enter a question.");
        return;
    }
    askButton.disabled = true;
    askButton.innerHTML = "⏳ Thinking...";
    loading.style.display = "block";
    answerContainer.style.display = "none";
    ambiguity.style.display = "none";

    try {

        const token = auth.getToken();

        const response = await fetch(
            `${API_BASE}/documents/${documentId}/ask`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({
                    question: question
                })
            }
        );

        if (!response.ok) {
            throw new Error("Unable to get answer.");
        }

        const result = await response.json();
        console.log(result);
        console.log(result.retrieval);
        console.log(result.retrieval.confidence);
        console.log(result.retrieval.matched_by);

        answerText.textContent = result.answer_text;

        const retrieval = result.retrieval || {};
        answerMeta.innerHTML = `
        <div class="rag-meta-grid">

            <div class="rag-meta-card">
                <div class="rag-meta-title">Matched By</div>
                <div class="rag-meta-value">
                    ${retrieval.matched_by || "RAG"}
                </div>
            </div>

            <div class="rag-meta-card">
                <div class="rag-meta-title">Confidence</div>
                <div class="rag-meta-value">
                    ${
                        retrieval.confidence != null
                            ? `${(retrieval.confidence * 100).toFixed(1)}%`
                            : "-"
                    }
                </div>
            </div>

            <div class="rag-meta-card">
                <div class="rag-meta-title">Embedding Model</div>
                <div class="rag-meta-value">
                    ${retrieval.source || "-"}
                </div>
            </div>

        </div>
        `;
        // =====================================================
        // Render Citations
        // =====================================================

        const citationsContainer = document.getElementById("rag-citations");

        citationsContainer.innerHTML = "";

        if (result.citations && result.citations.length > 0) {

            const heading = document.createElement("h4");
            heading.textContent = "Evidence";
            heading.style.marginBottom = "16px";

            citationsContainer.appendChild(heading);

            result.citations.forEach((citation, index) => {

                const card = document.createElement("div");

                card.className = "rag-evidence-card";

                card.innerHTML = `
                <div class="rag-evidence-header">

                    <div class="rag-evidence-title">
                        Chunk #${citation.chunk_index}
                    </div>

                    <div class="rag-evidence-score">
                        ${(Number(citation.score) * 100).toFixed(1)}% Match
                    </div>

                </div>

                <div class="rag-evidence-text">

                    ${citation.evidence}

                </div>
                `;

                citationsContainer.appendChild(card);

            });

        }
        else {

            citationsContainer.innerHTML = `
                <div style="
                    margin-top:16px;
                    color:#93a4c4;
                ">
                    No citations available.
                </div>
            `;

        }
        if (result.ambiguity_note) {

            ambiguity.style.display = "block";
            ambiguity.textContent = result.ambiguity_note;

        } else {

            ambiguity.style.display = "none";

        }

        answerContainer.style.display = "block";

    }
    catch (err) {

        alert(err.message);

    }
    finally {

        loading.style.display = "none";

        askButton.disabled = false;

        askButton.innerHTML = "✨ Ask AI";

    }

}

const ragQuestion = document.getElementById("rag-question");

if (ragQuestion) {

    ragQuestion.addEventListener("keydown", (e) => {

        if (e.key === "Enter" && !e.shiftKey) {

            e.preventDefault();

            askDocumentQuestion();

        }

    });

}