import {
    BOOKING_STATUS_LABELS,
    PAYMENT_METHOD_LABELS,
    PAYMENT_TYPE_LABELS,
    closeModal,
    escapeHtml,
    formatDate,
    formatDateTime,
    formatMoney,
    openModal,
    showToast,
} from "../ui.js";

export async function renderBookingsPage(container, ctx) {
    let currentStatus = "";
    let currentSearch = "";

    async function load() {
        const params = new URLSearchParams();
        if (currentStatus) params.set("status", currentStatus);
        if (currentSearch) params.set("search", currentSearch);
        const list = await ctx.api.get(`/api/bookings?${params.toString()}`);

        const tbody = list.length
            ? list
                  .map(
                      (b) => `
                <tr>
                    <td><strong>${escapeHtml(b.booking_code)}</strong></td>
                    <td>${escapeHtml(b.guest_name)}<br><span class="muted small-text">${escapeHtml(b.guest_phone)}</span></td>
                    <td>№${escapeHtml(b.room_number)} <span class="muted small-text">(${escapeHtml(b.category_name)})</span></td>
                    <td>${formatDate(b.check_in_date)} — ${formatDate(b.check_out_date)}<br><span class="muted small-text">${b.nights} ноч.</span></td>
                    <td><span class="badge badge-${b.status}">${BOOKING_STATUS_LABELS[b.status] || b.status}</span></td>
                    <td class="text-right">${formatMoney(b.total_charges)}</td>
                    <td class="text-right"><strong>${formatMoney(b.balance_due)}</strong></td>
                    <td class="text-right">
                        <button class="btn btn-secondary btn-sm open-booking-btn" data-id="${b.id}">Карточка</button>
                    </td>
                </tr>`
                  )
                  .join("")
            : `<tr><td colspan="8" class="text-center muted">Бронирования не найдены.</td></tr>`;

        const tableEl = container.querySelector("#bookings-tbody");
        if (tableEl) {
            tableEl.innerHTML = tbody;
            tableEl.querySelectorAll(".open-booking-btn").forEach((btn) => {
                btn.addEventListener("click", () => openBookingDetailModal(Number(btn.dataset.id), ctx, load));
            });
        }
    }

    container.innerHTML = `
        <div class="card">
            <div class="toolbar" style="margin-bottom:1rem">
                <div class="toolbar-group">
                    <input id="bookings-search-input" type="search" placeholder="Поиск: код, ФИО, номер..." />
                    <select id="bookings-status-filter">
                        <option value="">Все статусы</option>
                        <option value="reserved">Забронировано</option>
                        <option value="checked_in">Проживает</option>
                        <option value="checked_out">Выселен</option>
                        <option value="cancelled">Отменено</option>
                        <option value="no_show">Незаезд</option>
                    </select>
                </div>
                <button id="bookings-new-btn" class="btn btn-primary">+ Оформить бронь</button>
            </div>
            <div class="table-wrap">
                <table>
                    <thead>
                        <tr>
                            <th>Код</th>
                            <th>Гость</th>
                            <th>Номер</th>
                            <th>Проживание</th>
                            <th>Статус</th>
                            <th class="text-right">Начислено</th>
                            <th class="text-right">Долг</th>
                            <th></th>
                        </tr>
                    </thead>
                    <tbody id="bookings-tbody"><tr><td colspan="8" class="muted">Загрузка...</td></tr></tbody>
                </table>
            </div>
        </div>
    `;

    document.getElementById("bookings-search-input").addEventListener("input", (e) => {
        currentSearch = e.target.value;
        load();
    });
    document.getElementById("bookings-status-filter").addEventListener("change", (e) => {
        currentStatus = e.target.value;
        load();
    });
    document.getElementById("bookings-new-btn").addEventListener("click", () => {
        openCreateBookingModal(ctx, {}, load);
    });

    await load();
}

export async function openCreateBookingModal(ctx, defaults = {}, onCreated = null) {
    const guests = await ctx.api.get("/api/guests");
    const today = defaults.check_in_date || new Date().toISOString().slice(0, 10);
    const tomorrowDate = new Date(new Date(today).getTime() + 86400000).toISOString().slice(0, 10);

    openModal(
        "Новое бронирование",
        `
        <form id="create-booking-form" class="form-stack">
            <div class="form-grid-2">
                <div class="field">
                    <label>Гость</label>
                    <select name="guest_id" id="cb-guest" required>
                        ${guests
                            .map(
                                (g) =>
                                    `<option value="${g.id}" data-tier="${g.loyalty_tier}">${escapeHtml(g.full_name)} (${escapeHtml(g.phone)}) [${g.loyalty_tier.toUpperCase()}]</option>`
                            )
                            .join("")}
                    </select>
                </div>
                <div class="field">
                    <label>Количество гостей</label>
                    <input type="number" name="guests_count" id="cb-guests-count" min="1" max="10" value="1" required />
                </div>
            </div>

            <div class="form-grid-2">
                <div class="field">
                    <label>Дата заезда</label>
                    <input type="date" name="check_in_date" id="cb-checkin" value="${today}" required />
                </div>
                <div class="field">
                    <label>Дата выезда</label>
                    <input type="date" name="check_out_date" id="cb-checkout" value="${tomorrowDate}" required />
                </div>
            </div>

            <div class="field">
                <label>Доступный номер на выбранные даты</label>
                <select name="room_id" id="cb-room" required></select>
            </div>

            <div class="form-grid-3">
                <div class="field">
                    <label>Предоплата (₽)</label>
                    <input type="number" name="prepayment_amount" id="cb-prepay" min="0" step="100" value="0" />
                </div>
                <div class="field">
                    <label>Способ оплаты</label>
                    <select name="payment_method" id="cb-pay-method">
                        <option value="card">Карта</option>
                        <option value="cash">Наличные</option>
                        <option value="transfer">Перевод / СБП</option>
                        <option value="corporate">Безнал (Юр. лицо)</option>
                    </select>
                </div>
                <div class="field">
                    <label>Расчетная стоимость</label>
                    <div id="cb-price-preview" class="alert alert-info" style="margin:0;padding:0.5rem 0.75rem;font-weight:700">—</div>
                </div>
            </div>

            <div class="field">
                <label>Примечание</label>
                <input type="text" name="notes" placeholder="Пожелания гостя, ранний заезд..." />
            </div>

            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" id="cb-cancel-btn">Отмена</button>
                <button type="submit" class="btn btn-primary">Создать бронирование</button>
            </div>
        </form>
        `
    );

    const checkinEl = document.getElementById("cb-checkin");
    const checkoutEl = document.getElementById("cb-checkout");
    const countEl = document.getElementById("cb-guests-count");
    const roomEl = document.getElementById("cb-room");
    const guestEl = document.getElementById("cb-guest");
    const previewEl = document.getElementById("cb-price-preview");

    const tierDiscount = { standard: 0, silver: 5, gold: 10, vip: 15 };

    function updatePricePreview() {
        const opt = roomEl.selectedOptions[0];
        if (!opt || !opt.dataset.price) {
            previewEl.textContent = "Выберите номер";
            return;
        }
        const d1 = new Date(checkinEl.value);
        const d2 = new Date(checkoutEl.value);
        const nights = Math.max(0, Math.round((d2 - d1) / 86400000));
        const price = Number(opt.dataset.price);
        const tier = guestEl.selectedOptions[0]?.dataset.tier || "standard";
        const disc = tierDiscount[tier] || 0;
        const total = nights * price * (1 - disc / 100);
        previewEl.textContent = nights > 0 ? `${nights} ноч. = ${formatMoney(total)} (скидка ${disc}%)` : "Неверные даты";
    }

    async function refreshAvailableRooms() {
        if (!checkinEl.value || !checkoutEl.value || checkoutEl.value <= checkinEl.value) {
            roomEl.innerHTML = `<option value="">Укажите корректный интервал дат</option>`;
            updatePricePreview();
            return;
        }
        try {
            const avail = await ctx.api.get(
                `/api/rooms/available?check_in=${checkinEl.value}&check_out=${checkoutEl.value}&guests_count=${countEl.value || 1}`
            );
            if (avail.length === 0) {
                roomEl.innerHTML = `<option value="">Нет свободных номеров</option>`;
            } else {
                roomEl.innerHTML = avail
                    .map(
                        (r) =>
                            `<option value="${r.id}" data-price="${r.base_price}" ${
                                defaults.room_id === r.id ? "selected" : ""
                            }>№${escapeHtml(r.room_number)} — ${escapeHtml(r.category_name)} (до ${r.capacity} чел., ${formatMoney(r.base_price)}/ночь)</option>`
                    )
                    .join("");
            }
            updatePricePreview();
        } catch (err) {
            roomEl.innerHTML = `<option value="">${escapeHtml(err.message)}</option>`;
        }
    }

    checkinEl.addEventListener("change", refreshAvailableRooms);
    checkoutEl.addEventListener("change", refreshAvailableRooms);
    countEl.addEventListener("change", refreshAvailableRooms);
    roomEl.addEventListener("change", updatePricePreview);
    guestEl.addEventListener("change", updatePricePreview);
    document.getElementById("cb-cancel-btn").addEventListener("click", closeModal);

    await refreshAvailableRooms();

    document.getElementById("create-booking-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        if (!fd.get("room_id")) {
            showToast("Нет доступного номера для бронирования.", "error");
            return;
        }
        try {
            await ctx.api.post("/api/bookings", {
                guest_id: Number(fd.get("guest_id")),
                room_id: Number(fd.get("room_id")),
                check_in_date: fd.get("check_in_date"),
                check_out_date: fd.get("check_out_date"),
                guests_count: Number(fd.get("guests_count")),
                prepayment_amount: Number(fd.get("prepayment_amount") || 0),
                payment_method: fd.get("payment_method"),
                notes: fd.get("notes") || "",
            });
            closeModal();
            showToast("Бронирование успешно создано!", "success");
            if (onCreated) onCreated();
            else ctx.refreshCurrentPage();
        } catch (err) {
            showToast(err.message, "error");
        }
    });
}

export async function openBookingDetailModal(bookingId, ctx, onUpdated = null) {
    const [detail, catalog] = await Promise.all([
        ctx.api.get(`/api/bookings/${bookingId}`),
        ctx.api.get("/api/services?active_only=true"),
    ]);

    const canEdit = ["admin", "manager", "reception"].includes(ctx.user.role);
    const activeStatus = detail.status === "reserved" || detail.status === "checked_in";

    openModal(
        `Бронирование ${detail.booking_code}`,
        `
        <div class="grid-2" style="margin-bottom:1rem">
            <div class="card" style="box-shadow:none;background:var(--surface-alt)">
                <div class="small-text muted">Гость</div>
                <strong>${escapeHtml(detail.guest.full_name)}</strong>
                <div class="small-text">Тел: ${escapeHtml(detail.guest.phone)} | Паспорт: ${escapeHtml(detail.guest.passport_data)}</div>
                <div class="small-text">Номер: <strong>№${escapeHtml(detail.room.room_number)}</strong> (${escapeHtml(detail.room.category_name)})</div>
                <div class="small-text">Период: ${formatDate(detail.check_in_date)} — ${formatDate(detail.check_out_date)} (${detail.nights} ноч.)</div>
                <div style="margin-top:0.4rem"><span class="badge badge-${detail.status}">${BOOKING_STATUS_LABELS[detail.status]}</span></div>
            </div>

            <div class="card" style="box-shadow:none;background:var(--surface-alt)">
                <div class="small-text muted">Финансовый баланс</div>
                <div>Проживание (скидка ${detail.discount_percent}%): <strong>${formatMoney(detail.room_total)}</strong></div>
                <div>Доп. услуги: <strong>${formatMoney(detail.services_total)}</strong></div>
                <div>Оплачено: <strong>${formatMoney(detail.total_paid)}</strong></div>
                <div style="margin-top:0.35rem;font-size:1.05rem">
                    Остаток к оплате: <strong style="color:${detail.balance_due > 0 ? "var(--danger)" : "var(--success)"}">${formatMoney(detail.balance_due)}</strong>
                </div>
            </div>
        </div>

        <div class="toolbar" style="margin-bottom:1rem">
            <div class="toolbar-group">
                ${canEdit && detail.status === "reserved" ? `<button id="bd-checkin-btn" class="btn btn-success btn-sm">Заселить (Check-in)</button>` : ""}
                ${canEdit && detail.status === "checked_in" ? `<button id="bd-checkout-btn" class="btn btn-warning btn-sm">Выселить (Check-out)</button>` : ""}
                ${canEdit && activeStatus ? `<button id="bd-extend-toggle" class="btn btn-secondary btn-sm">Продлить выезд</button>` : ""}
                ${canEdit && detail.status === "reserved" ? `<button id="bd-cancel-btn" class="btn btn-danger btn-sm">Отменить бронь</button>` : ""}
            </div>
            <div class="toolbar-group">
                <button id="bd-print-bill-btn" class="btn btn-secondary btn-sm">🖨 Печать счета</button>
                <button id="bd-print-reg-btn" class="btn btn-secondary btn-sm">🪪 Рег. карта</button>
            </div>
        </div>

        <div id="bd-extend-box" class="card hidden" style="margin-bottom:1rem;background:var(--surface-alt)">
            <form id="bd-extend-form" class="toolbar">
                <label class="small-text">Новая дата выезда:</label>
                <input type="date" name="new_check_out_date" value="${detail.check_out_date}" required style="width:auto" />
                <button type="submit" class="btn btn-primary btn-sm">Сохранить продление</button>
            </form>
        </div>

        <div class="grid-2">
            <div>
                <h4 style="margin:0 0 0.5rem">Дополнительные услуги</h4>
                ${
                    detail.services.length === 0
                        ? `<p class="muted small-text">Услуги не начислялись.</p>`
                        : `<div class="table-wrap"><table>
                            <thead><tr><th>Услуга</th><th>Кол-во</th><th class="text-right">Сумма</th><th></th></tr></thead>
                            <tbody>
                                ${detail.services
                                    .map(
                                        (s) => `<tr>
                                        <td>${escapeHtml(s.service_name)}</td>
                                        <td>${s.quantity}</td>
                                        <td class="text-right">${formatMoney(s.line_total)}</td>
                                        <td>${canEdit && detail.status !== "checked_out" ? `<button class="btn btn-ghost btn-sm bd-del-svc" data-item-id="${s.id}">✕</button>` : ""}</td>
                                    </tr>`
                                    )
                                    .join("")}
                            </tbody>
                        </table></div>`
                }
                ${
                    canEdit && activeStatus
                        ? `<form id="bd-add-svc-form" class="form-stack" style="margin-top:0.65rem">
                            <div class="form-grid-2">
                                <select name="service_id" required>
                                    ${catalog.map((c) => `<option value="${c.id}">${escapeHtml(c.name)} (${formatMoney(c.price)})</option>`).join("")}
                                </select>
                                <input type="number" name="quantity" min="1" value="1" required />
                            </div>
                            <button type="submit" class="btn btn-secondary btn-sm">+ Начислить услугу</button>
                        </form>`
                        : ""
                }
            </div>

            <div>
                <h4 style="margin:0 0 0.5rem">Платежи по брони</h4>
                ${
                    detail.payments.length === 0
                        ? `<p class="muted small-text">Платежей пока нет.</p>`
                        : `<div class="table-wrap"><table>
                            <thead><tr><th>Чек</th><th>Тип / Способ</th><th class="text-right">Сумма</th></tr></thead>
                            <tbody>
                                ${detail.payments
                                    .map(
                                        (p) => `<tr>
                                        <td>${escapeHtml(p.receipt_number)}<br><span class="muted small-text">${formatDateTime(p.paid_at)}</span></td>
                                        <td>${PAYMENT_TYPE_LABELS[p.payment_type]}<br><span class="muted small-text">${PAYMENT_METHOD_LABELS[p.payment_method]}</span></td>
                                        <td class="text-right"><strong>${p.payment_type === "refund" ? "-" : ""}${formatMoney(p.amount)}</strong></td>
                                    </tr>`
                                    )
                                    .join("")}
                            </tbody>
                        </table></div>`
                }
                ${
                    canEdit && detail.status !== "cancelled" && detail.status !== "no_show"
                        ? `<form id="bd-add-pay-form" class="form-stack" style="margin-top:0.65rem">
                            <div class="form-grid-3">
                                <input type="number" name="amount" min="1" step="0.01" value="${Math.max(0, detail.balance_due) || 1000}" required />
                                <select name="payment_method">
                                    <option value="card">Карта</option>
                                    <option value="cash">Наличные</option>
                                    <option value="transfer">Перевод</option>
                                    <option value="corporate">Безнал</option>
                                </select>
                                <select name="payment_type">
                                    <option value="final">Оплата</option>
                                    <option value="prepayment">Предоплата</option>
                                    <option value="refund">Возврат</option>
                                </select>
                            </div>
                            <button type="submit" class="btn btn-primary btn-sm">+ Провести платеж</button>
                        </form>`
                        : ""
                }
            </div>
        </div>
        `
    );

    async function reloadDetail() {
        if (onUpdated) onUpdated();
        else ctx.refreshCurrentPage();
        await openBookingDetailModal(bookingId, ctx, onUpdated);
    }

    document.getElementById("bd-checkin-btn")?.addEventListener("click", async () => {
        try {
            await ctx.api.post(`/api/bookings/${bookingId}/check-in`, {});
            showToast("Гость заселен в номер!", "success");
            await reloadDetail();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("bd-checkout-btn")?.addEventListener("click", async () => {
        try {
            await ctx.api.post(`/api/bookings/${bookingId}/check-out`, {});
            showToast("Выселение оформлено, номер передан в уборку.", "success");
            await reloadDetail();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("bd-extend-toggle")?.addEventListener("click", () => {
        document.getElementById("bd-extend-box").classList.toggle("hidden");
    });

    document.getElementById("bd-extend-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
            await ctx.api.post(`/api/bookings/${bookingId}/extend`, {
                new_check_out_date: fd.get("new_check_out_date"),
            });
            showToast("Срок проживания успешно продлен.", "success");
            await reloadDetail();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("bd-cancel-btn")?.addEventListener("click", async () => {
        try {
            await ctx.api.post(`/api/bookings/${bookingId}/cancel`, { status: "cancelled" });
            showToast("Бронирование отменено.", "info");
            await reloadDetail();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("bd-add-svc-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
            await ctx.api.post(`/api/bookings/${bookingId}/services`, {
                service_id: Number(fd.get("service_id")),
                quantity: Number(fd.get("quantity")),
                comment: "",
            });
            showToast("Услуга добавлена к счету.", "success");
            await reloadDetail();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.querySelectorAll(".bd-del-svc").forEach((btn) => {
        btn.addEventListener("click", async () => {
            try {
                await ctx.api.del(`/api/bookings/${bookingId}/services/${btn.dataset.itemId}`);
                showToast("Позиция услуги удалена.", "info");
                await reloadDetail();
            } catch (err) {
                showToast(err.message, "error");
            }
        });
    });

    document.getElementById("bd-add-pay-form")?.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        try {
            await ctx.api.post("/api/payments", {
                booking_id: bookingId,
                amount: Number(fd.get("amount")),
                payment_method: fd.get("payment_method"),
                payment_type: fd.get("payment_type"),
                notes: "",
            });
            showToast("Платеж успешно зарегистрирован!", "success");
            await reloadDetail();
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("bd-print-bill-btn")?.addEventListener("click", () => printBookingDocument(bookingId, "bill", ctx));
    document.getElementById("bd-print-reg-btn")?.addEventListener("click", () => printBookingDocument(bookingId, "regcard", ctx));
}

async function printBookingDocument(bookingId, mode, ctx) {
    try {
        const data = await ctx.api.get(`/api/bookings/${bookingId}/receipt`);
        const { hotel, booking } = data;
        const printArea = document.getElementById("print-area");

        if (mode === "regcard") {
            printArea.innerHTML = `
                <div class="print-doc-header">
                    <div>
                        <h2 style="margin:0">${escapeHtml(hotel.name)}</h2>
                        <div>${escapeHtml(hotel.legal_name)} • ИНН ${escapeHtml(hotel.inn)}</div>
                        <div>${escapeHtml(hotel.address)}</div>
                    </div>
                    <div style="text-align:right">
                        <strong>РЕГИСТРАЦИОННАЯ КАРТА ГОСТЯ</strong>
                        <div>Бронь № ${escapeHtml(booking.booking_code)}</div>
                    </div>
                </div>
                <table class="print-table">
                    <tr><th>ФИО гостя</th><td>${escapeHtml(booking.guest.full_name)}</td></tr>
                    <tr><th>Документ (паспорт)</th><td>${escapeHtml(booking.guest.passport_data)}</td></tr>
                    <tr><th>Гражданство</th><td>${escapeHtml(booking.guest.citizenship)}</td></tr>
                    <tr><th>Телефон / Email</th><td>${escapeHtml(booking.guest.phone)} / ${escapeHtml(booking.guest.email || "—")}</td></tr>
                    <tr><th>Номер и категория</th><td>№${escapeHtml(booking.room.room_number)} (${escapeHtml(booking.room.category_name)})</td></tr>
                    <tr><th>Даты заезда / выезда</th><td>${formatDate(booking.check_in_date)} — ${formatDate(booking.check_out_date)} (${booking.nights} ноч.)</td></tr>
                    <tr><th>Количество гостей</th><td>${booking.guests_count}</td></tr>
                </table>
                <p style="margin-top:16px">С правилами проживания и пожарной безопасности в отеле ознакомлен(а) и согласен(а).</p>
                <div class="print-signatures">
                    <div>Подпись гостя: ___________________</div>
                    <div>Администратор: ___________________</div>
                </div>
            `;
        } else {
            const svcRows = booking.services
                .map(
                    (s) => `<tr>
                    <td>${escapeHtml(s.service_name)}</td>
                    <td>${s.quantity} ${escapeHtml(s.unit)}</td>
                    <td>${formatMoney(s.price_at_order)}</td>
                    <td>${formatMoney(s.line_total)}</td>
                </tr>`
                )
                .join("");

            printArea.innerHTML = `
                <div class="print-doc-header">
                    <div>
                        <h2 style="margin:0">${escapeHtml(hotel.name)}</h2>
                        <div>${escapeHtml(hotel.legal_name)} • ИНН ${escapeHtml(hotel.inn)}</div>
                        <div>${escapeHtml(hotel.address)} • ${escapeHtml(hotel.phone)}</div>
                    </div>
                    <div style="text-align:right">
                        <strong>СЧЕТ-КВИТАНЦИЯ</strong>
                        <div>По брони № ${escapeHtml(booking.booking_code)}</div>
                        <div>Дата: ${formatDateTime(data.generated_at)}</div>
                    </div>
                </div>
                <p><strong>Плательщик (гость):</strong> ${escapeHtml(booking.guest.full_name)} (${escapeHtml(booking.guest.phone)})</p>
                <table class="print-table">
                    <thead>
                        <tr><th>Наименование позиции</th><th>Кол-во</th><th>Цена</th><th>Итого</th></tr>
                    </thead>
                    <tbody>
                        <tr>
                            <td>Проживание в номере №${escapeHtml(booking.room.room_number)} (${escapeHtml(booking.room.category_name)}), скидка ${booking.discount_percent}%</td>
                            <td>${booking.nights} ноч.</td>
                            <td>${formatMoney(booking.nightly_rate)}</td>
                            <td>${formatMoney(booking.room_total)}</td>
                        </tr>
                        ${svcRows}
                    </tbody>
                </table>
                <div class="print-totals">
                    <div>Итого начислено: <strong>${formatMoney(booking.total_charges)}</strong></div>
                    <div>Внесено оплат: <strong>${formatMoney(booking.total_paid)}</strong></div>
                    <div>Остаток к оплате: <strong>${formatMoney(booking.balance_due)}</strong></div>
                </div>
                <div class="print-signatures">
                    <div>Принял (кассир): ___________________</div>
                    <div>Гость: ___________________</div>
                </div>
            `;
        }
        window.print();
    } catch (err) {
        showToast(err.message, "error");
    }
}