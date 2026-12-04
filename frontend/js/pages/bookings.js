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

const STATUS_PILLS = [
    { value: "", label: "Все" },
    { value: "reserved", label: "Забронировано" },
    { value: "checked_in", label: "Проживают" },
    { value: "checked_out", label: "Выселены" },
    { value: "cancelled", label: "Отменены" },
];

export async function renderBookingsPage(container, ctx) {
    let currentStatus = "";
    let currentSearch = "";
    const canEdit = ["admin", "manager", "reception"].includes(ctx.user.role);

    async function load() {
        const params = new URLSearchParams();
        if (currentStatus) params.set("status", currentStatus);
        if (currentSearch) params.set("search", currentSearch);
        const list = await ctx.api.get(`/api/bookings?${params.toString()}`);

        const tableEl = container.querySelector("#bookings-tbody");
        if (!tableEl) return;

        tableEl.innerHTML = list.length
            ? list
                  .map((b) => {
                      let quickAction = "";
                      if (canEdit && b.status === "reserved") {
                          quickAction = `<button class="btn btn-success btn-sm row-checkin-btn" data-id="${b.id}">Заселить</button>`;
                      } else if (canEdit && b.status === "checked_in") {
                          quickAction = `<button class="btn btn-warning btn-sm row-checkout-btn" data-id="${b.id}">Выселить</button>`;
                      }
                      return `
                        <tr>
                            <td>
                                <strong>${escapeHtml(b.booking_code)}</strong>
                                <div class="muted small-text">${formatDate(b.check_in_date)} — ${formatDate(b.check_out_date)} (${b.nights} ноч.)</div>
                            </td>
                            <td>
                                <strong>${escapeHtml(b.guest_name)}</strong>
                                <div class="muted small-text">${escapeHtml(b.guest_phone)}</div>
                            </td>
                            <td>
                                <strong>№${escapeHtml(b.room_number)}</strong>
                                <div class="muted small-text">${escapeHtml(b.category_name)}</div>
                            </td>
                            <td><span class="badge badge-${b.status}">${BOOKING_STATUS_LABELS[b.status] || b.status}</span></td>
                            <td class="text-right">
                                <strong>${formatMoney(b.total_charges)}</strong>
                                <div class="small-text" style="color:${b.balance_due > 0 ? "var(--danger)" : "var(--success)"}">
                                    ${b.balance_due > 0 ? `Долг: ${formatMoney(b.balance_due)}` : "Оплачено"}
                                </div>
                            </td>
                            <td class="text-right">
                                <div style="display:inline-flex;gap:0.4rem">
                                    ${quickAction}
                                    <button class="btn btn-secondary btn-sm open-booking-btn" data-id="${b.id}">Подробнее</button>
                                </div>
                            </td>
                        </tr>`;
                  })
                  .join("")
            : `<tr><td colspan="6" class="text-center muted">Бронирования не найдены.</td></tr>`;

        tableEl.querySelectorAll(".open-booking-btn").forEach((btn) => {
            btn.addEventListener("click", () => openBookingDetailModal(Number(btn.dataset.id), ctx, load));
        });
        tableEl.querySelectorAll(".row-checkin-btn").forEach((btn) => {
            btn.addEventListener("click", async () => {
                try {
                    await ctx.api.post(`/api/bookings/${btn.dataset.id}/check-in`, {});
                    showToast("Гость успешно заселен!", "success");
                    load();
                } catch (err) {
                    showToast(err.message, "error");
                }
            });
        });
        tableEl.querySelectorAll(".row-checkout-btn").forEach((btn) => {
            btn.addEventListener("click", async () => {
                try {
                    await ctx.api.post(`/api/bookings/${btn.dataset.id}/check-out`, {});
                    showToast("Гость выселен, номер передан в уборку.", "success");
                    load();
                } catch (err) {
                    showToast(err.message, "error");
                }
            });
        });
    }

    container.innerHTML = `
        <div class="card">
            <div class="toolbar" style="margin-bottom:1rem">
                <div class="pill-group" id="bookings-status-pills">
                    ${STATUS_PILLS.map(
                        (p) =>
                            `<button type="button" class="pill-btn ${p.value === currentStatus ? "active" : ""}" data-status="${p.value}">${p.label}</button>`
                    ).join("")}
                </div>
                <div class="toolbar-group">
                    <input id="bookings-search-input" type="search" placeholder="Поиск: код, ФИО, номер..." />
                    ${canEdit ? `<button id="bookings-new-btn" class="btn btn-primary">+ Оформить бронь</button>` : ""}
                </div>
            </div>
            <div class="table-wrap">
                <table>
                    <thead>
                        <tr>
                            <th>Бронь и даты</th>
                            <th>Гость</th>
                            <th>Номер</th>
                            <th>Статус</th>
                            <th class="text-right">Итого / Баланс</th>
                            <th class="text-right">Действия</th>
                        </tr>
                    </thead>
                    <tbody id="bookings-tbody"><tr><td colspan="6" class="muted">Загрузка...</td></tr></tbody>
                </table>
            </div>
        </div>
    `;

    document.getElementById("bookings-search-input").addEventListener("input", (e) => {
        currentSearch = e.target.value;
        load();
    });

    container.querySelectorAll("#bookings-status-pills .pill-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            currentStatus = btn.dataset.status;
            container.querySelectorAll("#bookings-status-pills .pill-btn").forEach((el) => el.classList.remove("active"));
            btn.classList.add("active");
            load();
        });
    });

    document.getElementById("bookings-new-btn")?.addEventListener("click", () => {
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
                    <div id="cb-price-preview" class="alert alert-info" style="margin:0;padding:0.55rem 0.75rem;font-weight:700">—</div>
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

export async function openBookingDetailModal(bookingId, ctx, onUpdated = null, activeTab = "overview") {
    const [detail, catalog] = await Promise.all([
        ctx.api.get(`/api/bookings/${bookingId}`),
        ctx.api.get("/api/services?active_only=true"),
    ]);

    const canEdit = ["admin", "manager", "reception"].includes(ctx.user.role);
    const activeStatus = detail.status === "reserved" || detail.status === "checked_in";

    const overviewHtml = `
        <div class="grid-2">
            <div class="card-subtle">
                <div class="small-text muted" style="margin-bottom:0.4rem">Информация о проживании</div>
                <div class="summary-kv"><span>Гость</span><strong>${escapeHtml(detail.guest.full_name)}</strong></div>
                <div class="summary-kv"><span>Телефон</span><span>${escapeHtml(detail.guest.phone)}</span></div>
                <div class="summary-kv"><span>Паспорт</span><span>${escapeHtml(detail.guest.passport_data)}</span></div>
                <div class="summary-kv"><span>Номер</span><strong>№${escapeHtml(detail.room.room_number)} (${escapeHtml(detail.room.category_name)})</strong></div>
                <div class="summary-kv"><span>Даты</span><span>${formatDate(detail.check_in_date)} — ${formatDate(detail.check_out_date)} (${detail.nights} ноч.)</span></div>
                <div class="summary-kv"><span>Статус</span><span class="badge badge-${detail.status}">${BOOKING_STATUS_LABELS[detail.status]}</span></div>
            </div>

            <div class="card-subtle">
                <div class="small-text muted" style="margin-bottom:0.4rem">Финансовый расчет</div>
                <div class="summary-kv"><span>Тариф за ночь</span><span>${formatMoney(detail.nightly_rate)}</span></div>
                <div class="summary-kv"><span>Проживание (скидка ${detail.discount_percent}%)</span><strong>${formatMoney(detail.room_total)}</strong></div>
                <div class="summary-kv"><span>Доп. услуги</span><strong>${formatMoney(detail.services_total)}</strong></div>
                <div class="summary-kv"><span>Всего начислено</span><strong>${formatMoney(detail.total_charges)}</strong></div>
                <div class="summary-kv"><span>Оплачено</span><strong>${formatMoney(detail.total_paid)}</strong></div>
                <div class="summary-kv">
                    <span>Остаток к оплате</span>
                    <strong style="font-size:1.05rem;color:${detail.balance_due > 0 ? "var(--danger)" : "var(--success)"}">${formatMoney(detail.balance_due)}</strong>
                </div>
            </div>
        </div>

        <div class="toolbar" style="margin-top:1.1rem">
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

        <div id="bd-extend-box" class="card-subtle hidden" style="margin-top:0.9rem">
            <form id="bd-extend-form" class="toolbar">
                <label class="small-text"><strong>Новая дата выезда:</strong></label>
                <div class="toolbar-group">
                    <input type="date" name="new_check_out_date" value="${detail.check_out_date}" required style="width:auto" />
                    <button type="submit" class="btn btn-primary btn-sm">Сохранить продление</button>
                </div>
            </form>
        </div>
    `;

    const servicesHtml = `
        ${
            detail.services.length === 0
                ? `<p class="muted">Дополнительные услуги по этому проживанию еще не начислялись.</p>`
                : `<div class="table-wrap" style="margin-bottom:1rem"><table>
                    <thead><tr><th>Услуга</th><th>Кол-во</th><th>Цена</th><th class="text-right">Сумма</th><th></th></tr></thead>
                    <tbody>
                        ${detail.services
                            .map(
                                (s) => `<tr>
                                <td><strong>${escapeHtml(s.service_name)}</strong><div class="muted small-text">${formatDateTime(s.ordered_at)}</div></td>
                                <td>${s.quantity} ${escapeHtml(s.unit)}</td>
                                <td>${formatMoney(s.price_at_order)}</td>
                                <td class="text-right"><strong>${formatMoney(s.line_total)}</strong></td>
                                <td class="text-right">${canEdit && detail.status !== "checked_out" ? `<button class="btn btn-ghost btn-sm bd-del-svc" data-item-id="${s.id}">Удалить</button>` : ""}</td>
                            </tr>`
                            )
                            .join("")}
                    </tbody>
                </table></div>`
        }
        ${
            canEdit && activeStatus
                ? `<div class="card-subtle">
                    <h4 style="margin:0 0 0.7rem">Начислить услугу гостю</h4>
                    <form id="bd-add-svc-form" class="form-grid-3" style="align-items:end">
                        <div class="field" style="grid-column:span 2">
                            <label>Услуга из каталога</label>
                            <select name="service_id" required>
                                ${catalog.map((c) => `<option value="${c.id}">${escapeHtml(c.name)} — ${formatMoney(c.price)} / ${escapeHtml(c.unit)}</option>`).join("")}
                            </select>
                        </div>
                        <div class="field">
                            <label>Количество</label>
                            <input type="number" name="quantity" min="1" value="1" required />
                        </div>
                        <div style="grid-column:1 / -1;display:flex;justify-content:flex-end">
                            <button type="submit" class="btn btn-primary btn-sm">+ Добавить к счету</button>
                        </div>
                    </form>
                </div>`
                : ""
        }
    `;

    const paymentsHtml = `
        ${
            detail.payments.length === 0
                ? `<p class="muted">Платежей по этому бронированию пока нет.</p>`
                : `<div class="table-wrap" style="margin-bottom:1rem"><table>
                    <thead><tr><th>Чек</th><th>Дата</th><th>Операция</th><th>Способ</th><th class="text-right">Сумма</th></tr></thead>
                    <tbody>
                        ${detail.payments
                            .map(
                                (p) => `<tr>
                                <td><strong>${escapeHtml(p.receipt_number)}</strong></td>
                                <td class="small-text">${formatDateTime(p.paid_at)}</td>
                                <td>${PAYMENT_TYPE_LABELS[p.payment_type]}</td>
                                <td>${PAYMENT_METHOD_LABELS[p.payment_method]}</td>
                                <td class="text-right"><strong style="color:${p.payment_type === "refund" ? "var(--danger)" : "var(--success)"}">${p.payment_type === "refund" ? "-" : "+"}${formatMoney(p.amount)}</strong></td>
                            </tr>`
                            )
                            .join("")}
                    </tbody>
                </table></div>`
        }
        ${
            canEdit && detail.status !== "cancelled" && detail.status !== "no_show"
                ? `<div class="card-subtle">
                    <h4 style="margin:0 0 0.7rem">Провести платеж или возврат (остаток: ${formatMoney(detail.balance_due)})</h4>
                    <form id="bd-add-pay-form" class="form-grid-3" style="align-items:end">
                        <div class="field">
                            <label>Сумма (₽)</label>
                            <input type="number" name="amount" min="1" step="0.01" value="${Math.max(0, detail.balance_due) || 1000}" required />
                        </div>
                        <div class="field">
                            <label>Способ оплаты</label>
                            <select name="payment_method">
                                <option value="card">Карта</option>
                                <option value="cash">Наличные</option>
                                <option value="transfer">Перевод / СБП</option>
                                <option value="corporate">Безнал</option>
                            </select>
                        </div>
                        <div class="field">
                            <label>Тип операции</label>
                            <select name="payment_type">
                                <option value="final">Оплата</option>
                                <option value="prepayment">Предоплата</option>
                                <option value="refund">Возврат</option>
                            </select>
                        </div>
                        <div style="grid-column:1 / -1;display:flex;justify-content:flex-end">
                            <button type="submit" class="btn btn-primary btn-sm">+ Зарегистрировать платеж</button>
                        </div>
                    </form>
                </div>`
                : ""
        }
    `;

    openModal(
        `Бронь ${detail.booking_code} — №${detail.room.room_number}`,
        `
        <div class="tabs" style="margin-bottom:1.1rem">
            <button type="button" class="tab-btn bd-tab-btn ${activeTab === "overview" ? "active" : ""}" data-tab="overview">Обзор и баланс</button>
            <button type="button" class="tab-btn bd-tab-btn ${activeTab === "services" ? "active" : ""}" data-tab="services">Доп. услуги (${detail.services.length})</button>
            <button type="button" class="tab-btn bd-tab-btn ${activeTab === "payments" ? "active" : ""}" data-tab="payments">Платежи (${detail.payments.length})</button>
        </div>
        <div id="bd-tab-panel">
            ${activeTab === "services" ? servicesHtml : activeTab === "payments" ? paymentsHtml : overviewHtml}
        </div>
        `
    );

    document.querySelectorAll(".bd-tab-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            openBookingDetailModal(bookingId, ctx, onUpdated, btn.dataset.tab);
        });
    });

    async function reloadDetail(tabToKeep = activeTab) {
        if (onUpdated) onUpdated();
        else ctx.refreshCurrentPage();
        await openBookingDetailModal(bookingId, ctx, onUpdated, tabToKeep);
    }

    document.getElementById("bd-checkin-btn")?.addEventListener("click", async () => {
        try {
            await ctx.api.post(`/api/bookings/${bookingId}/check-in`, {});
            showToast("Гость заселен в номер!", "success");
            await reloadDetail("overview");
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("bd-checkout-btn")?.addEventListener("click", async () => {
        try {
            await ctx.api.post(`/api/bookings/${bookingId}/check-out`, {});
            showToast("Выселение оформлено, номер передан в уборку.", "success");
            await reloadDetail("overview");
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
            await reloadDetail("overview");
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.getElementById("bd-cancel-btn")?.addEventListener("click", async () => {
        try {
            await ctx.api.post(`/api/bookings/${bookingId}/cancel`, { status: "cancelled" });
            showToast("Бронирование отменено.", "info");
            await reloadDetail("overview");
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
            await reloadDetail("services");
        } catch (err) {
            showToast(err.message, "error");
        }
    });

    document.querySelectorAll(".bd-del-svc").forEach((btn) => {
        btn.addEventListener("click", async () => {
            try {
                await ctx.api.del(`/api/bookings/${bookingId}/services/${btn.dataset.itemId}`);
                showToast("Позиция услуги удалена.", "info");
                await reloadDetail("services");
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
            await reloadDetail("payments");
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