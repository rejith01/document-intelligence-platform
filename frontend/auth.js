const API_BASE = 'http://127.0.0.1:8000';

const auth = {
    setToken(token) {
        localStorage.setItem('docintel_token', token);
    },
    getToken() {
        return localStorage.getItem('docintel_token');
    },
    logout() {
        localStorage.removeItem('docintel_token');
        window.location.href = 'login.html';
    },
    async register(username, password, fullName) {
        const response = await fetch(`${API_BASE}/auth/register`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password, full_name: fullName })
        });
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || 'Registration failed');
        }
        const data = await response.json();
        this.setToken(data.access_token);
        return data;
    },
    async login(username, password) {
        const formData = new URLSearchParams();
        formData.append('username', username);
        formData.append('password', password);

        const response = await fetch(`${API_BASE}/auth/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: formData
        });
        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || 'Login failed');
        }
        const data = await response.json();
        this.setToken(data.access_token);
        return data;
    },
    checkAuth() {
        if (!this.getToken()) {
            window.location.href = 'login.html';
        }
    }
};
