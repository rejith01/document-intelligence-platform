// API_BASE is inherited from auth.js

// State
let documents = [];
let currentDocId = null;

// DOM Elements
const docList = document.getElementById('document-list');
const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const uploadBtn = document.getElementById('upload-btn');
const statTotal = document.getElementById('stat-total');
const statProcessed = document.getElementById('stat-processed');
const statPending = document.getElementById('stat-pending');
const factModal = document.getElementById('fact-modal');
const factContainer = document.getElementById('fact-container');
const closeBtn = document.querySelector('.close');
const logoutLink = document.getElementById('logout-link');
const userDisplayName = document.getElementById('user-display-name');
const welcomeMessage = document.getElementById('welcome-message');
const userAvatar = document.querySelector('.user-profile .avatar');
const toast = document.getElementById('toast');

// Initialize
async function init() {
    // Basic decode of JWT to show username (not for security)
    const token = auth.getToken();
    if (token) {
        try {
            const payload = JSON.parse(atob(token.split('.')[1]));
            const name = payload.sub || 'User';
            if (userDisplayName) userDisplayName.textContent = name;
            if (welcomeMessage) welcomeMessage.textContent = `Welcome back, ${name}!`;
            if (userAvatar) userAvatar.textContent = name.substring(0, 2).toUpperCase();
        } catch (e) {
            console.error('Token parse error:', e);
        }
    }

    await fetchDocuments();
    setupEventListeners();
    
    // Poll for updates if any are pending
    setInterval(() => {
        const hasPending = documents.some(d => d.status === 'pending' || d.status === 'running' || d.status === 'UNKNOWN');
        if (hasPending) {
            fetchDocuments();
        }
    }, 3000);
}

// Fetch Documents
async function fetchDocuments() {
    try {
        const response = await fetch(`${API_BASE}/documents/`, {
            headers: { 
                'Authorization': `Bearer ${auth.getToken()}`
            }
        });
        
        if (response.status === 401) {
            auth.logout();
            return;
        }
        
        if (!response.ok) throw new Error('Failed to fetch');
        
        documents = await response.json();
        renderDocuments();
        updateStats();
    } catch (err) {
        console.error('Fetch error:', err);
    }
}

function formatDocumentTimestamp(value) {
    if (!value) return '-';

    return new Date(value.replace(' ', 'T') + 'Z').toLocaleString('en-IN', {
        dateStyle: 'medium',
        timeStyle: 'short'
    });
}

function addRunLabels(sortedDocuments) {
    const totalPerName = {};
    const seenPerName = {};

    // Count total uploads per filename
    for (const doc of sortedDocuments) {
        totalPerName[doc.name] = (totalPerName[doc.name] || 0) + 1;
    }

    // Assign display label in latest-first order
    return sortedDocuments.map(doc => {
        const name = doc.name || 'Document';
        seenPerName[name] = (seenPerName[name] || 0) + 1;

        const totalRuns = totalPerName[name];
        const currentPosition = seenPerName[name];

        let displayName = name;

        // Only show Run label if same file exists more than once
        if (totalRuns > 1) {
            const runNumber = totalRuns - currentPosition + 1;
            displayName = `${name} (Run ${runNumber})`;
        }

        return {
            ...doc,
            display_name: displayName
        };
    });
}
// Render Document Table
function renderDocuments() {
    if (!docList) return;

    const sortedDocuments = [...documents].sort(
        (a, b) => new Date(b.created_at) - new Date(a.created_at)
    );

    const documentsWithRunLabels = addRunLabels(sortedDocuments);

    docList.innerHTML = documentsWithRunLabels.map(doc => `
        <tr>
            <td>
                <div class="doc-name">
                    <span class="file-icon">📄</span>
                    <a href="document.html?id=${doc.id}" style="color: inherit; text-decoration: none; font-weight: 600;">
                        ${doc.display_name}
                    </a>
                </div>
            </td>
            <td>
                <span class="status-badge status-${(doc.status || 'unknown').toLowerCase()}">
                    ${doc.status || 'UNKNOWN'}
                </span>
            </td>
            <td>${formatDocumentTimestamp(doc.created_at)}</td>
            <td>
                <button class="action-btn" onclick="openDocumentDetail('${doc.id}')">
                    Open
                </button>
            </td>
        </tr>
    `).join('');
}

// Update Stats
function updateStats() {
    if (!statTotal) return;
    statTotal.textContent = documents.length;
    statProcessed.textContent = documents.filter(d => d.status === 'completed').length;
    statPending.textContent = documents.filter(d => d.status === 'pending' || d.status === 'running').length;
}
function openDocumentDetail(docId) {
    window.location.href = `document.html?id=${docId}`;
}

// View Facts
async function viewFacts(docId) {
    try {
        const response = await fetch(`${API_BASE}/documents/${docId}/facts`, {
            headers: { 
                'Authorization': `Bearer ${auth.getToken()}`
            }
        });
        
        if (response.status === 401) {
            auth.logout();
            return;
        }

        const facts = await response.json();
        
        if (facts.length > 0) {
            currentDocId = docId;
            const data = facts[0].facts; 
            factContainer.innerHTML = Object.entries(data).map(([key, value]) => `
                <div class="fact-item">
                    <span class="fact-key">${key.replace(/_/g, ' ')}</span>
                    <span class="fact-value" contenteditable="true" data-key="${key}">${typeof value === 'string' ? value : JSON.stringify(value)}</span>
                </div>
            `).join('');
            factModal.style.display = 'block';
        } else {
            alert('No facts extracted yet.');
        }
    } catch (err) {
        console.error('Fact fetch error:', err);
    }
}

// Upload Handling
async function handleUpload(file) {
    if (!file.name.toLowerCase().endsWith('.pdf')) {
        alert('Only PDF files are supported.');
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    try {
        // Show immediate feedback
        const tempId = 'temp-' + Date.now();
        documents.unshift({
            id: tempId,
            name: file.name,
            status: 'pending',
            created_at: new Date().toISOString()
        });
        renderDocuments();
        updateStats();

        const response = await fetch(`${API_BASE}/documents/upload`, {
            method: 'POST',
            headers: { 
                'Authorization': `Bearer ${auth.getToken()}`
            },
            body: formData
        });

        if (response.status === 401) {
            auth.logout();
            return;
        }

        if (!response.ok) throw new Error('Upload failed');
        
        await fetchDocuments();
    } catch (err) {
        console.error('Upload Error:', err);
        alert('Upload failed. Please check the backend connection.');
    }
}

// Event Listeners
function setupEventListeners() {
    if (uploadBtn) uploadBtn.onclick = () => fileInput.click();
    if (fileInput) fileInput.onchange = (e) => {
        if (e.target.files.length > 0) handleUpload(e.target.files[0]);
    };

    if (dropZone) {
        dropZone.ondragover = (e) => {
            e.preventDefault();
            dropZone.classList.add('drag-over');
        };
        dropZone.ondragleave = () => dropZone.classList.remove('drag-over');
        dropZone.ondrop = (e) => {
            e.preventDefault();
            dropZone.classList.remove('drag-over');
            if (e.dataTransfer.files.length > 0) handleUpload(e.dataTransfer.files[0]);
        };
    }

    if (closeBtn) closeBtn.onclick = () => factModal.style.display = 'none';
    if (logoutLink) logoutLink.onclick = (e) => {
        e.preventDefault();
        auth.logout();
    };

    const saveBtn = document.getElementById('save-facts-btn');
    if (saveBtn) {
        saveBtn.onclick = async () => {
            await saveFacts();
        };
    }

    window.onclick = (e) => {
        if (e.target === factModal) factModal.style.display = 'none';
    };
    
    document.querySelectorAll('.nav-item').forEach(item => {
        item.onclick = (e) => {
            e.preventDefault();
            const view = item.getAttribute('data-view');
            
            if (view !== 'overview') {
                showToast(`${item.querySelector('.label').textContent} feature is coming soon!`);
                return;
            }

            const active = document.querySelector('.nav-item.active');
            if (active) active.classList.remove('active');
            item.classList.add('active');
        };
    });
}

async function saveFacts() {
    if (!currentDocId) return;

    const data = {};
    const items = factContainer.querySelectorAll('.fact-value');
    items.forEach(item => {
        const key = item.getAttribute('data-key');
        let val = item.innerText.trim();
        
        // Try to parse as number if it looks like one, or JSON
        if (!isNaN(val) && val !== '') {
            data[key] = parseFloat(val);
        } else {
            try {
                data[key] = JSON.parse(val);
            } catch (e) {
                data[key] = val;
            }
        }
    });

    try {
        const response = await fetch(`${API_BASE}/documents/${currentDocId}/facts`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${auth.getToken()}`,
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(data)
        });

        if (!response.ok) throw new Error('Save failed');

        showToast('Changes saved successfully!');
        factModal.style.display = 'none';
        await fetchDocuments();
    } catch (err) {
        console.error('Save error:', err);
        showToast('Failed to save changes.');
    }
}

function showToast(message) {
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add('show');
    setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

init();
