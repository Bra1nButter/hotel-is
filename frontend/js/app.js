import { ApiClient } from "./api.js";
import { openBookingDetailModal, openCreateBookingModal, renderBookingsPage } from "./pages/bookings.js";
import { renderDashboardPage } from "./pages/dashboard.js";
import { renderFinancePage } from "./pages/finance.js";
import { renderGuestsPage } from "./pages/guests.js";
import { renderRackPage } from "./pages/rack.js";
import { renderRoomsPage } from "./pages/rooms.js";
import { ROLE_LABELS, escapeHtml, showToast } from "./ui.js";

const NAV_ITEMS = [
    { id: "dashboard", label: "Дашборд", icon: "📊", roles: ["admin", "manager", "reception", "housekeeping"] },
    { id: "rack", label: "Шахматка", icon: "🗓", roles: ["admin", "manager", "reception"] },
    { id: "bookings", label: "Бронирования", icon: "🛎", roles: ["admin", "manager", "reception"] },
    { id: "guests", label: "Гости (CRM)", icon: "👥", roles: ["admin", "manager", "reception"] },
    { id: "rooms", label: "Номера и уборка", icon: "🧹", roles: ["admin", "manager", "reception", "housekeeping"] },
    { id: "finance", label: "Услуги и финансы", icon: "💳", roles: ["admin", "manager", "reception"] },
];

class HotelFlowApp {
    constructor() {
        this.api = new ApiClient(() => this.showLogin());
        this.user = null;
        this.currentPage = "dashboard";
        this.initTheme();
        this.bindGlobalEvents();
    }

    initTheme() {
        const saved = localStorage.getItem("hotelflow_theme") || "light";
        document.documentElement.setAttribute("data-theme", saved);
    }

    toggleTheme() {
        const cur = document.documentElement.getAttribute("data-theme");
        const next = cur === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-theme", next);
        localStorage.setItem("hotelflow_theme", next);
    }

    bindGlobalEvents() {
        document.getElementById("theme-toggle-btn").addEventListener("click", () => this.toggleTheme());
        document.getElementById("logout-btn").addEventListener("click", () => {
            this.api.setToken(null);
            this.user = null;
            this.showLogin();
        });
        document.getElementById("mobile-menu-btn").addEventListener("click", () => {
            document.getElementById("sidebar").classList.toggle("open");
        });
        document.getElementById("quick-booking-btn").addEventListener("click", () => {
            openCreateBookingModal(this.buildContext());
        });

        document.getElementById("login-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            const errBox = document.getElementById("login-error");
            errBox.classList.add("hidden");
            const username = document.getElementById("login-username").value.trim();
            const password = document.getElementById("login-password").value;
            try {
                const res = await this.api.post("/api/auth/login", { username, password });
                this.api.setToken(res.access_token);
                this.user = res.user;
                this.showApp();
            } catch (err) {
                errBox.textContent = err.message;
                errBox.classList.remove("hidden");
            }
        });
    }

    async start() {
        await this.loadDemoHints();
        const token = this.api.getToken();
        if (token) {
            try {
                this.user = await this.api.get("/api/auth/me");
                this.showApp();
                return;
            } catch {
                this.api.setToken(null);
            }
        }
        this.showLogin();
    }

    async loadDemoHints(attempt = 1) {
        const grid = document.getElementById("demo-accounts-grid");
        try {
            const hints = await this.api.get("/api/auth/demo-hints");
            if (!hints.enabled || !hints.accounts.length) {
                grid.innerHTML = `<p class="muted">Подсказки отключены политикой безопасности.</p>`;
                return;
            }
            grid.innerHTML = hints.accounts
                .map(
                    (acc) => `
                <button type="button" class="demo-card" data-user="${escapeHtml(acc.username)}" data-pass="${escapeHtml(acc.password)}">
                    <div class="demo-card-top">
                        <strong>${escapeHtml(acc.role_label)}</strong>
                        <span class="badge badge-primary">${escapeHtml(acc.role)}</span>
                    </div>
                    <div class="small-text">${escapeHtml(acc.full_name)}</div>
                    <div class="small-text muted" style="margin-top:0.25rem">${escapeHtml(acc.description)}</div>
                    <div class="demo-creds">Логин: <strong>${escapeHtml(acc.username)}</strong> | Пароль: <strong>${escapeHtml(acc.password)}</strong></div>
                </button>`
                )
                .join("");

            grid.querySelectorAll(".demo-card").forEach((card) => {
                card.addEventListener("click", () => {
                    document.getElementById("login-username").value = card.dataset.user;
                    document.getElementById("login-password").value = card.dataset.pass;
                    showToast(`Подставлены данные: ${card.dataset.user}`, "info");
                });
            });
        } catch {
            if (attempt < 6) {
                grid.innerHTML = `<p class="muted">Ожидание запуска API-сервера (${attempt}/6)...</p>`;
                setTimeout(() => this.loadDemoHints(attempt + 1), 1500);
            } else {
                grid.innerHTML = `<p class="muted">Сервер API еще не отвечает. Проверьте контейнер backend.</p>`;
            }
        }
    }

    showLogin() {
        document.getElementById("login-view").classList.remove("hidden");
        document.getElementById("app-shell").classList.add("hidden");
    }

    showApp() {
        document.getElementById("login-view").classList.add("hidden");
        document.getElementById("app-shell").classList.remove("hidden");

        document.getElementById("user-badge-name").textContent = this.user.full_name;
        document.getElementById("user-badge-role").textContent = ROLE_LABELS[this.user.role] || this.user.role;
        const parts = this.user.full_name.split(" ");
        document.getElementById("user-avatar-initials").textContent = (
            (parts[0]?.[0] || "") + (parts[1]?.[0] || "")
        ).toUpperCase();

        document.getElementById("today-badge").textContent =
            "Сегодня: " + new Date().toLocaleDateString("ru-RU", { weekday: "long", day: "numeric", month: "long", year: "numeric" });

        const canQuickBook = ["admin", "manager", "reception"].includes(this.user.role);
        document.getElementById("quick-booking-btn").classList.toggle("hidden", !canQuickBook);

        this.renderNavigation();
        const defaultPage = this.user.role === "housekeeping" ? "rooms" : "dashboard";
        this.navigate(defaultPage);
    }

    renderNavigation() {
        const nav = document.getElementById("nav-menu");
        const allowed = NAV_ITEMS.filter((item) => item.roles.includes(this.user.role));
        nav.innerHTML = allowed
            .map(
                (item) => `
            <button type="button" class="nav-item ${this.currentPage === item.id ? "active" : ""}" data-page="${item.id}">
                <span>${item.icon}</span>
                <span>${escapeHtml(item.label)}</span>
            </button>`
            )
            .join("");

        nav.querySelectorAll(".nav-item").forEach((btn) => {
            btn.addEventListener("click", () => {
                document.getElementById("sidebar").classList.remove("open");
                this.navigate(btn.dataset.page);
            });
        });
    }

    buildContext() {
        return {
            api: this.api,
            user: this.user,
            refreshCurrentPage: () => this.navigate(this.currentPage),
            openCreateBookingModal: (defaults) => openCreateBookingModal(this.buildContext(), defaults),
            openBookingDetail: (id) => openBookingDetailModal(id, this.buildContext()),
        };
    }

    async navigate(pageId) {
        this.currentPage = pageId;
        this.renderNavigation();
        const meta = NAV_ITEMS.find((i) => i.id === pageId);
        document.getElementById("page-title").textContent = meta ? meta.label : "HotelFlow PMS";

        const container = document.getElementById("page-content");
        const ctx = this.buildContext();

        try {
            if (pageId === "dashboard") await renderDashboardPage(container, ctx);
            else if (pageId === "rack") await renderRackPage(container, ctx);
            else if (pageId === "bookings") await renderBookingsPage(container, ctx);
            else if (pageId === "guests") await renderGuestsPage(container, ctx);
            else if (pageId === "rooms") await renderRoomsPage(container, ctx, this.user.role === "housekeeping" ? "housekeeping" : "rooms");
            else if (pageId === "finance") await renderFinancePage(container, ctx);
        } catch (err) {
            container.innerHTML = `<div class="alert alert-danger">Ошибка загрузки раздела: ${escapeHtml(err.message)}</div>`;
        }
    }
}

const app = new HotelFlowApp();
app.start();