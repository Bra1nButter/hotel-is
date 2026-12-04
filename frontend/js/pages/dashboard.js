import { escapeHtml, formatDate, formatMoney, showToast } from "../ui.js";

export async function renderDashboardPage(container, ctx) {
    container.innerHTML = `<div class="card muted">Загрузка сводки отеля...</div>`;
    const data = await ctx.api.get("/api/dashboard/summary");
    const { kpi, arrivals, departures, category_occupancy, revenue_breakdown, daily_revenue } = data;

    const maxDaily = Math.max(...daily_revenue.map((d) => d.amount), 1000);
    const barsSvg = daily_revenue
        .map((item, idx) => {
            const barHeight = Math.max(4, Math.round((item.amount / maxDaily) * 110));
            const x = 18 + idx * 62;
            const y = 125 - barHeight;
            const label = item.date.slice(5).split("-").reverse().join(".");
            return `
                <g>
                    <rect x="${x}" y="${y}" width="38" height="${barHeight}" rx="6" fill="var(--primary)"></rect>
                    <text x="${x + 19}" y="144" text-anchor="middle" font-size="11" fill="var(--text-muted)">${label}</text>
                    <title>${label}: ${formatMoney(item.amount)}</title>
                </g>
            `;
        })
        .join("");

    const canManageBookings = ["admin", "manager", "reception"].includes(ctx.user.role);

    container.innerHTML = `
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">Загрузка номерного фонда</div>
                <div class="kpi-value">${kpi.occupancy_rate}%</div>
                <div class="kpi-sub">Занято ${kpi.occupied_rooms} из ${kpi.total_rooms} номеров</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Свободно сейчас</div>
                <div class="kpi-value">${kpi.available_rooms}</div>
                <div class="kpi-sub">Уборка: ${kpi.cleaning_rooms} | Ремонт: ${kpi.maintenance_rooms}</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Заезды / Выезды сегодня</div>
                <div class="kpi-value">${kpi.arrivals_today} / ${kpi.departures_today}</div>
                <div class="kpi-sub">Требуют внимания ресепшена</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Выручка за месяц</div>
                <div class="kpi-value">${formatMoney(kpi.month_revenue)}</div>
                <div class="kpi-sub">ADR: ${formatMoney(kpi.adr)} | RevPAR: ${formatMoney(kpi.revpar)}</div>
            </div>
        </div>

        <div class="grid-2">
            <div class="card">
                <div class="toolbar" style="margin-bottom:0.8rem">
                    <h3 style="margin:0">Ожидаемые заезды (${arrivals.length})</h3>
                    <span class="badge badge-reserved">Check-in</span>
                </div>
                ${
                    arrivals.length === 0
                        ? `<p class="muted">На сегодня не осталось незаселенных броней.</p>`
                        : `<div class="table-wrap"><table>
                            <thead><tr><th>Код</th><th>Гость</th><th>Номер</th><th>Даты</th><th></th></tr></thead>
                            <tbody>
                                ${arrivals
                                    .map(
                                        (b) => `<tr>
                                        <td><strong>${escapeHtml(b.booking_code)}</strong></td>
                                        <td>${escapeHtml(b.guest_name)}<br><span class="muted small-text">${escapeHtml(b.guest_phone)}</span></td>
                                        <td>№${escapeHtml(b.room_number)} (${escapeHtml(b.category_name)})</td>
                                        <td>${formatDate(b.check_in_date)} — ${formatDate(b.check_out_date)}</td>
                                        <td class="text-right">
                                            ${
                                                canManageBookings
                                                    ? `<button class="btn btn-success btn-sm dash-checkin-btn" data-id="${b.id}">Заселить</button>`
                                                    : ""
                                            }
                                        </td>
                                    </tr>`
                                    )
                                    .join("")}
                            </tbody>
                        </table></div>`
                }
            </div>

            <div class="card">
                <div class="toolbar" style="margin-bottom:0.8rem">
                    <h3 style="margin:0">Ожидаемые выезды (${departures.length})</h3>
                    <span class="badge badge-occupied">Check-out</span>
                </div>
                ${
                    departures.length === 0
                        ? `<p class="muted">На сегодня выездов больше нет.</p>`
                        : `<div class="table-wrap"><table>
                            <thead><tr><th>Код</th><th>Гость</th><th>Номер</th><th>Выезд</th><th></th></tr></thead>
                            <tbody>
                                ${departures
                                    .map(
                                        (b) => `<tr>
                                        <td><strong>${escapeHtml(b.booking_code)}</strong></td>
                                        <td>${escapeHtml(b.guest_name)}<br><span class="muted small-text">${escapeHtml(b.guest_phone)}</span></td>
                                        <td>№${escapeHtml(b.room_number)} (${escapeHtml(b.category_name)})</td>
                                        <td>${formatDate(b.check_out_date)}</td>
                                        <td class="text-right">
                                            ${
                                                canManageBookings
                                                    ? `<button class="btn btn-warning btn-sm dash-checkout-btn" data-id="${b.id}">Выселить</button>`
                                                    : ""
                                            }
                                        </td>
                                    </tr>`
                                    )
                                    .join("")}
                            </tbody>
                        </table></div>`
                }
            </div>
        </div>

        <div class="grid-2">
            <div class="card">
                <h3 style="margin-top:0">Загрузка по категориям номеров</h3>
                ${category_occupancy
                    .map(
                        (cat) => `
                        <div class="bar-row">
                            <div class="bar-row-head">
                                <span>${escapeHtml(cat.category_name)}</span>
                                <span>${cat.occupied_rooms}/${cat.total_rooms} (${cat.occupancy_pct}%)</span>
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
                    <h3 style="margin:0">Поступления за 7 дней</h3>
                    <span class="small-text muted">Номерной фонд: ${formatMoney(revenue_breakdown.room_revenue)} | Услуги: ${formatMoney(revenue_breakdown.services_revenue)}</span>
                </div>
                <svg viewBox="0 0 460 155" style="width:100%;height:175px">
                    <line x1="10" y1="125" x2="450" y2="125" stroke="var(--border)" stroke-width="1"></line>
                    ${barsSvg}
                </svg>
            </div>
        </div>
    `;

    container.querySelectorAll(".dash-checkin-btn").forEach((btn) => {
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

    container.querySelectorAll(".dash-checkout-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
            try {
                await ctx.api.post(`/api/bookings/${btn.dataset.id}/check-out`, {});
                showToast("Гость выселен, создана заявка на уборку номера.", "success");
                renderDashboardPage(container, ctx);
            } catch (err) {
                showToast(err.message, "error");
            }
        });
    });
}