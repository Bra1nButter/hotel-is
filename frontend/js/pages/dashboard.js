import { escapeHtml, formatDate, formatMoney, showToast } from "../ui.js";

export async function renderDashboardPage(container, ctx) {
    container.innerHTML = `<div class="card muted">Загрузка сводки отеля...</div>`;
    const data = await ctx.api.get("/api/dashboard/summary");
    const { kpi, arrivals, departures, category_occupancy, revenue_breakdown, daily_revenue } = data;
    const canManageBookings = ["admin", "manager", "reception"].includes(ctx.user.role);

    let activeOpsTab = arrivals.length > 0 || departures.length === 0 ? "arrivals" : "departures";

    const maxDaily = Math.max(...daily_revenue.map((d) => d.amount), 1000);
    const barsSvg = daily_revenue
        .map((item, idx) => {
            const barHeight = Math.max(6, Math.round((item.amount / maxDaily) * 105));
            const x = 18 + idx * 63;
            const y = 130 - barHeight;
            const label = item.date.slice(5).split("-").reverse().join(".");
            const shortAmt = item.amount >= 1000 ? `${Math.round(item.amount / 1000)}к` : `${Math.round(item.amount)}`;
            return `
                <g>
                    <text x="${x + 19}" y="${y - 6}" text-anchor="middle" font-size="10" fill="var(--text-muted)">${item.amount > 0 ? shortAmt : ""}</text>
                    <rect x="${x}" y="${y}" width="38" height="${barHeight}" rx="6" fill="var(--primary)"></rect>
                    <text x="${x + 19}" y="148" text-anchor="middle" font-size="11" fill="var(--text-muted)">${label}</text>
                    <title>${label}: ${formatMoney(item.amount)}</title>
                </g>
            `;
        })
        .join("");

    function renderOpsTable() {
        const isArrivals = activeOpsTab === "arrivals";
        const rows = isArrivals ? arrivals : departures;
        const body = document.getElementById("dash-ops-body");
        if (!body) return;

        if (rows.length === 0) {
            body.innerHTML = `<p class="muted" style="margin:0.5rem 0">${
                isArrivals ? "На сегодня все запланированные гости уже заселены." : "На сегодня выездов больше нет."
            }</p>`;
            return;
        }

        body.innerHTML = `
            <div class="table-wrap">
                <table>
                    <thead>
                        <tr>
                            <th>Код брони</th>
                            <th>Гость</th>
                            <th>Телефон</th>
                            <th>Номер</th>
                            <th>Период проживания</th>
                            <th class="text-right">Действие</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${rows
                            .map(
                                (b) => `
                            <tr>
                                <td><strong>${escapeHtml(b.booking_code)}</strong></td>
                                <td>${escapeHtml(b.guest_name)}</td>
                                <td class="muted">${escapeHtml(b.guest_phone)}</td>
                                <td><strong>№${escapeHtml(b.room_number)}</strong> <span class="muted small-text">(${escapeHtml(b.category_name)})</span></td>
                                <td>${formatDate(b.check_in_date)} — ${formatDate(b.check_out_date)}</td>
                                <td class="text-right">
                                    ${
                                        canManageBookings
                                            ? isArrivals
                                                ? `<button class="btn btn-success btn-sm dash-checkin-btn" data-id="${b.id}">Заселить</button>`
                                                : `<button class="btn btn-warning btn-sm dash-checkout-btn" data-id="${b.id}">Выселить</button>`
                                            : `<span class="muted small-text">Только просмотр</span>`
                                    }
                                </td>
                            </tr>`
                            )
                            .join("")}
                    </tbody>
                </table>
            </div>
        `;

        body.querySelectorAll(".dash-checkin-btn").forEach((btn) => {
            btn.addEventListener("click", async () => {
                try {
                    await ctx.api.post(`/api/bookings/${btn.dataset.id}/check-in`, {});
                    showToast("Гость успешно заселен!", "success");
                    renderDashboardPage(container, ctx);
                } catch (err) {
                    showToast(err.message, "error");
                }
            });
        });

        body.querySelectorAll(".dash-checkout-btn").forEach((btn) => {
            btn.addEventListener("click", async () => {
                try {
                    await ctx.api.post(`/api/bookings/${btn.dataset.id}/check-out`, {});
                    showToast("Гость выселен, создана заявка на уборку.", "success");
                    renderDashboardPage(container, ctx);
                } catch (err) {
                    showToast(err.message, "error");
                }
            });
        });
    }

    container.innerHTML = `
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">Загрузка отеля</div>
                <div class="kpi-value">${kpi.occupancy_rate}%</div>
                <div class="kpi-sub">Занято ${kpi.occupied_rooms} из ${kpi.total_rooms} номеров</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Готово к заселению</div>
                <div class="kpi-value">${kpi.available_rooms}</div>
                <div class="kpi-sub">Уборка: ${kpi.cleaning_rooms} • Ремонт: ${kpi.maintenance_rooms}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Заезды / Выезды сегодня</div>
                <div class="kpi-value">${kpi.arrivals_today} / ${kpi.departures_today}</div>
                <div class="kpi-sub">Операции на текущую смену</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Выручка за месяц</div>
                <div class="kpi-value">${formatMoney(kpi.month_revenue)}</div>
                <div class="kpi-sub">Средний чек ADR: ${formatMoney(kpi.adr)}</div>
            </div>
        </div>

        <div class="card">
            <div class="toolbar" style="margin-bottom:1rem">
                <h3 class="section-title">Операции на сегодня</h3>
                <div class="pill-group">
                    <button id="dash-tab-arrivals" class="pill-btn ${activeOpsTab === "arrivals" ? "active" : ""}">
                        Заезды (${arrivals.length})
                    </button>
                    <button id="dash-tab-departures" class="pill-btn ${activeOpsTab === "departures" ? "active" : ""}">
                        Выезды (${departures.length})
                    </button>
                </div>
            </div>
            <div id="dash-ops-body"></div>
        </div>

        <div class="grid-2">
            <div class="card">
                <h3 class="section-title" style="margin-bottom:1rem">Загрузка по категориям номеров</h3>
                ${category_occupancy
                    .map(
                        (cat) => `
                        <div class="bar-row">
                            <div class="bar-row-head">
                                <span>${escapeHtml(cat.category_name)}</span>
                                <span>${cat.occupied_rooms} / ${cat.total_rooms} (${cat.occupancy_pct}%)</span>
                            </div>
                            <div class="progress-track">
                                <div class="progress-fill" style="width:${cat.occupancy_pct}%"></div>
                            </div>
                        </div>`
                    )
                    .join("")}
            </div>

            <div class="card">
                <div class="toolbar" style="margin-bottom:0.6rem">
                    <h3 class="section-title">Поступления за 7 дней</h3>
                    <span class="small-text muted">RevPAR: ${formatMoney(kpi.revpar)}</span>
                </div>
                <svg viewBox="0 0 465 160" style="width:100%;height:175px">
                    <line x1="10" y1="130" x2="455" y2="130" stroke="var(--border)" stroke-width="1"></line>
                    ${barsSvg}
                </svg>
                <div class="small-text muted" style="display:flex;justify-content:space-between;padding-top:0.4rem;border-top:1px solid var(--border)">
                    <span>Проживание: <strong>${formatMoney(revenue_breakdown.room_revenue)}</strong></span>
                    <span>Доп. услуги: <strong>${formatMoney(revenue_breakdown.services_revenue)}</strong></span>
                </div>
            </div>
        </div>
    `;

    document.getElementById("dash-tab-arrivals").addEventListener("click", () => {
        activeOpsTab = "arrivals";
        document.getElementById("dash-tab-arrivals").classList.add("active");
        document.getElementById("dash-tab-departures").classList.remove("active");
        renderOpsTable();
    });
    document.getElementById("dash-tab-departures").addEventListener("click", () => {
        activeOpsTab = "departures";
        document.getElementById("dash-tab-departures").classList.add("active");
        document.getElementById("dash-tab-arrivals").classList.remove("active");
        renderOpsTable();
    });

    renderOpsTable();
}