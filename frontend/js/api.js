const TOKEN_KEY = "hotelflow_token";

export class ApiClient {
    constructor(onUnauthorized) {
        this.onUnauthorized = onUnauthorized;
    }

    getToken() {
        return localStorage.getItem(TOKEN_KEY);
    }

    setToken(token) {
        if (token) {
            localStorage.setItem(TOKEN_KEY, token);
        } else {
            localStorage.removeItem(TOKEN_KEY);
        }
    }

    async request(path, options = {}) {
        const headers = { ...(options.headers || {}) };
        const token = this.getToken();
        if (token) {
            headers["Authorization"] = `Bearer ${token}`;
        }
        if (options.body && !(options.body instanceof FormData)) {
            headers["Content-Type"] = "application/json";
        }

        const resp = await fetch(path, { ...options, headers });
        if (resp.status === 401 && path !== "/api/auth/login") {
            this.setToken(null);
            if (this.onUnauthorized) this.onUnauthorized();
            throw new Error("Сессия истекла. Выполните вход повторно.");
        }
        if (resp.status === 204) {
            return null;
        }
        const data = await resp.json().catch(() => ({}));
        if (!resp.ok) {
            throw new Error(data.detail || `Ошибка сервера (${resp.status})`);
        }
        return data;
    }

    get(path) {
        return this.request(path, { method: "GET" });
    }

    post(path, body) {
        return this.request(path, { method: "POST", body: JSON.stringify(body) });
    }

    put(path, body) {
        return this.request(path, { method: "PUT", body: JSON.stringify(body) });
    }

    patch(path, body) {
        return this.request(path, { method: "PATCH", body: JSON.stringify(body) });
    }

    del(path) {
        return this.request(path, { method: "DELETE" });
    }

    async downloadFile(path, fallbackFilename) {
        const token = this.getToken();
        const resp = await fetch(path, {
            headers: token ? { Authorization: `Bearer ${token}` } : {},
        });
        if (!resp.ok) {
            throw new Error("Не удалось скачать отчет.");
        }
        const blob = await resp.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url;
        a.download = fallbackFilename;
        document.body.appendChild(a);
        a.click();
        a.remove();
        URL.revokeObjectURL(url);
    }
}