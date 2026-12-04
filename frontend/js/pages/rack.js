import { BOOKING_STATUS_LABELS, escapeHtml } from "../ui.js";

export async function renderRackPage(container, ctx, startDateParam = null) {
    container.innerHTML = `<div class="card muted">Загрузка шахматки номеров...</div>`;
    const query = startDateParam ? `?start_date=${encodeURIComponent(startDateParam)}&days=14` : "?days=14";
    const rack = await ctx.api.get(`/api/rooms/rack${query}`);

    const todayIso = new Date().toISOString().slice(0, 10);
    const startObj = new Date(rack.start_date);
    const prevStart = new Date(startObj.getTime() - 7 * 86400000).toISOString().slice(0, 10);
    const nextStart = new Date(startObj.getTime() + 7 * 86400000).toISOString().slice(0, 10);

    const dayHeaders = rack.dates
        .map((iso) => {
            const parts = iso.split("-");
            const isToday = iso === todayIso ? "rack-day-today" : "";
            return `<th class="${isToday}">${parts[2]}.${parts[1]}</th>`;
        })
        .join("");

    const rowsHtml = rack.rooms
        .map((room) => {
            const roomBookings = rack.bookings.filter((b) => b.room_id === room.id);
            let cells = "";
            let i = 0;
            while (i < rack.dates.length) {
                const dayIso = rack.dates[i];
                const match = roomBookings.find(
                    (b) => b.check_in_date <= dayIso && b.check_out_date > dayIso
                );
                if (match) {
                    let span = 1;
                    while (
                        i + span < rack.dates.length &&
                        match.check_in_date <= rack.dates[i + span] &&
                        match.check_out_date > rack.dates[i + span]
                    ) {
                        span += 1;
                    }
                    const title = `${match.guest_name} (${match.booking_code}) • ${BOOKING_STATUS_LABELS[match.status]}`;
                    cells += `
                        <td colspan="${span}" class="rack-cell">
                            <span class="rack-bar status-${match.status}" data-booking-id="${match.id}" title="${escapeHtml(title)}">
                                ${escapeHtml(match.guest_name.split(" ")[0])}
                            </span>
                        </td>
                    `;
                    i += span;
                } else {
                    cells += `<td class="rack-cell rack-empty-cell" data-room-id="${room.id}" data-date="${dayIso}" title="Нажмите для брони номера ${escapeHtml(room.room_number)} на ${dayIso}"></td>`;
                    i += 1;
                }
            }
            return `
                <tr>
                    <td class="rack-room-col">
                        <strong>№${escapeHtml(room.room_number)}</strong>
                        <div class="small-text muted">${escapeHtml(room.category_name)}</div>
                    </td>
                    ${cells}
                </tr>
            `;
        })
        .join("");

    container.innerHTML = `
        <div class="card">
            <div class="toolbar" style="margin-bottom:1rem">
                <div class="toolbar-group">
                    <button id="rack-prev-btn" class="btn btn-secondary btn-sm">← Назад 7 дн.</button>
                    <button id="rack-today-btn" class="btn btn-secondary btn-sm">Сегодня</button>
                    <button id="rack-next-btn" class="btn btn-secondary btn-sm">Вперед 7 дн. →</button>
                </div>
                <div class="toolbar-group small-text">
                    <span class="badge badge-checked_in">Проживает</span>
                    <span class="badge badge-reserved">Бронь</span>
                    <span class="badge badge-standard">Выехал</span>
                </div>
            </div>

            <div class="rack-wrap">
                <table class="rack-table">
                    <thead>
                        <tr>
                            <th class="rack-room-col">Номер / Категория</th>
                            ${dayHeaders}
                        </tr>
                    </thead>
                    <tbody>${rowsHtml}</tbody>
                </table>
            </div>
            <p class="muted small-text" style="margin-bottom:0">Подсказка: клик по свободной ячейке открывает оформление брони, клик по цветной полосе — карточку проживания.</p>
        </div>
    `;

    document.getElementById("rack-prev-btn").addEventListener("click", () => renderRackPage(container, ctx, prevStart));
    document.getElementById("rack-today-btn").addEventListener("click", () => renderRackPage(container, ctx, null));
    document.getElementById("rack-next-btn").addEventListener("click", () => renderRackPage(container, ctx, nextStart));

    container.querySelectorAll(".rack-bar").forEach((el) => {
        el.addEventListener("click", () => ctx.openBookingDetail(Number(el.dataset.bookingId)));
    });
    container.querySelectorAll(".rack-empty-cell").forEach((el) => {
        el.addEventListener("click", () => {
            ctx.openCreateBookingModal({
                room_id: Number(el.dataset.roomId),
                check_in_date: el.dataset.date,
            });
        });
    });
}