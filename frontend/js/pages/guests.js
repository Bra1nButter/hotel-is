import {
    BOOKING_STATUS_LABELS,
    LOYALTY_LABELS,
    closeModal,
    escapeHtml,
    formatDate,
    formatMoney,
    openModal,
    showToast,
} from "../ui.js";

export async function renderGuestsPage(container, ctx) {
    let search = "";
    let tier = "";

    async function load() {
        const params = new URLSearchParams();
        if (search) params.set("search", search);
        if (tier) params.set("loyalty_tier", tier);
        const list = await ctx.api.get(`/api/guests?${params.toString()}`);

        const tbody = container.querySelector("#guests-tbody");
        if (!tbody) return;

        tbody.innerHTML = list.length
            ? list
                  .map(
                      (g) => `
                <tr>
                    <td><strong>${escapeHtml(g.full_name)}</strong><br><span class="muted small-text">${escapeHtml(g.citizenship)}</span></td>
                    <td>${escapeHtml(g.passport_data)}</td>
                    <td>${escapeHtml(g.phone)}<br><span class="muted small-text">${escapeHtml(g.email || "—")}</span></td>
                    <td><span class="badge badge-${g.loyalty_tier}">${LOYALTY_LABELS[g.loyalty_tier]}</span></td>
                    <td>${g.stays_count}</td>
                    <td class="text-right"><strong>${formatMoney(g.total_spent)}</strong></td>
                    <td class="text-right">
                        <button class="btn btn-secondary btn-sm guest-profile-btn" data-id="${g.id}">Профиль</button>
                        <button class="btn btn-ghost btn-sm guest-edit-btn" data-id="${g.id}">Ред.</button>
                    </td>
                </tr>`
                  )
                  .join("")
            : `<tr><td colspan="7" class="text-center muted">Гости не найдены.</td></tr>`;

        tbody.querySelectorAll(".guest-profile-btn").forEach((b) => {
            b.addEventListener("click", () => openGuestProfileModal(Number(b.dataset.id), ctx));
        });
        tbody.querySelectorAll(".guest-edit-btn").forEach((b) => {
            const gObj = list.find((item) => item.id === Number(b.dataset.id));
            b.addEventListener("click", () => openGuestFormModal(ctx, gObj, load));
        });
    }

    container.innerHTML = `
        <div class="card">
            <div class="toolbar" style="margin-bottom:1rem">
                <div class="toolbar-group">
                    <input id="guests-search-input" type="search" placeholder="ФИО, телефон, паспорт..." />
                    <select id="guests-tier-filter">
                        <option value="">Все уровни</option>
                        <option value="standard">Standard</option>
                        <option value="silver">Silver</option>
                        <option value="gold">Gold</option>
                        <option value="vip">VIP</option>
                    </select>
                </div>
                <button id="guests-new-btn" class="btn btn-primary">+ Добавить гостя</button>
            </div>
            <div class="table-wrap">
                <table>
                    <thead>
                        <tr>
                            <th>ФИО / Гражданство</th>
                            <th>Паспорт</th>
                            <th>Контакты</th>
                            <th>Лояльность</th>
                            <th>Визитов</th>
                            <th class="text-right">Сумма оплат</th>
                            <th></th>
                        </tr>
                    </thead>
                    <tbody id="guests-tbody"><tr><td colspan="7" class="muted">Загрузка...</td></tr></tbody>
                </table>
            </div>
        </div>
    `;

    document.getElementById("guests-search-input").addEventListener("input", (e) => {
        search = e.target.value;
        load();
    });
    document.getElementById("guests-tier-filter").addEventListener("change", (e) => {
        tier = e.target.value;
        load();
    });
    document.getElementById("guests-new-btn").addEventListener("click", () => {
        openGuestFormModal(ctx, null, load);
    });

    await load();
}

function openGuestFormModal(ctx, existing = null, onSaved = null) {
    openModal(
        existing ? "Редактировать данные гостя" : "Регистрация нового гостя",
        `
        <form id="guest-form" class="form-stack">
            <div class="field">
                <label>ФИО полностью</label>
                <input name="full_name" required value="${escapeHtml(existing?.full_name || "")}" placeholder="Иванов Иван Иванович" />
            </div>
            <div class="form-grid-2">
                <div class="field">
                    <label>Паспорт (серия и номер)</label>
                    <input name="passport_data" required value="${escapeHtml(existing?.passport_data || "")}" placeholder="4510 123456" />
                </div>
                <div class="field">
                    <label>Дата рождения</label>
                    <input type="date" name="birth_date" value="${existing?.birth_date || ""}" />
                </div>
            </div>
            <div class="form-grid-2">
                <div class="field">
                    <label>Телефон</label>
                    <input name="phone" required value="${escapeHtml(existing?.phone || "")}" placeholder="+7 (900) 123-45-67" />
                </div>
                <div class="field">
                    <label>Email</label>
                    <input type="email" name="email" value="${escapeHtml(existing?.email || "")}" placeholder="guest@example.ru" />
                </div>
            </div>
            <div class="form-grid-2">
                <div class="field">
                    <label>Гражданство</label>
                    <input name="citizenship" required value="${escapeHtml(existing?.citizenship || "Россия")}" />
                </div>
                <div class="field">
                    <label>Уровень лояльности</label>
                    <select name="loyalty_tier">
                        <option value="standard" ${existing?.loyalty_tier === "standard" ? "selected" : ""}>Standard (0%)</option>
                        <option value="silver" ${existing?.loyalty_tier === "silver" ? "selected" : ""}>Silver (5%)</option>
                        <option value="gold" ${existing?.loyalty_tier === "gold" ? "selected" : ""}>Gold (10%)</option>
                        <option value="vip" ${existing?.loyalty_tier === "vip" ? "selected" : ""}>VIP (15%)</option>
                    </select>
                </div>
            </div>
            <div class="field">
                <label>Предпочтения и заметки</label>
                <textarea name="notes" rows="2">${escapeHtml(existing?.notes || "")}</textarea>
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" id="gf-cancel-btn">Отмена</button>
                <button type="submit" class="btn btn-primary">${existing ? "Сохранить изменения" : "Создать профиль"}</button>
            </div>
        </form>
        `
    );

    document.getElementById("gf-cancel-btn").addEventListener("click", closeModal);
    document.getElementById("guest-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const payload = {
            full_name: fd.get("full_name"),
            passport_data: fd.get("passport_data"),
            birth_date: fd.get("birth_date") || null,
            citizenship: fd.get("citizenship"),
            phone: fd.get("phone"),
            email: fd.get("email") || "",
            loyalty_tier: fd.get("loyalty_tier"),
            notes: fd.get("notes") || "",
        };
        try {
            if (existing) {
                await ctx.api.put(`/api/guests/${existing.id}`, payload);
                showToast("Профиль гостя обновлен.", "success");
            } else {
                await ctx.api.post("/api/guests", payload);
                showToast("Гость добавлен в базу CRM.", "success");
            }
            closeModal();
            if (onSaved) onSaved();
        } catch (err) {
            showToast(err.message, "error");
        }
    });
}

async function openGuestProfileModal(guestId, ctx) {
    const profile = await ctx.api.get(`/api/guests/${guestId}`);
    openModal(
        `Карточка гостя: ${profile.full_name}`,
        `
        <div class="card" style="background:var(--surface-alt);box-shadow:none;margin-bottom:1rem">
            <div class="toolbar">
                <div>
                    <div><strong>Паспорт:</strong> ${escapeHtml(profile.passport_data)} • <strong>Гражданство:</strong> ${escapeHtml(profile.citizenship)}</div>
                    <div><strong>Контакты:</strong> ${escapeHtml(profile.phone)} | ${escapeHtml(profile.email || "—")}</div>
                    <div class="small-text muted">Заметки: ${escapeHtml(profile.notes || "нет")}</div>
                </div>
                <div style="text-align:right">
                    <span class="badge badge-${profile.loyalty_tier}">${LOYALTY_LABELS[profile.loyalty_tier]}</span>
                    <div style="margin-top:0.35rem">Всего оплачено: <strong>${formatMoney(profile.total_spent)}</strong></div>
                </div>
            </div>
        </div>
        <h4 style="margin:0 0 0.5rem">История проживаний (${profile.bookings.length})</h4>
        <div class="table-wrap">
            <table>
                <thead><tr><th>Код</th><th>Номер</th><th>Период</th><th>Тариф</th><th>Статус</th></tr></thead>
                <tbody>
                    ${
                        profile.bookings.length
                            ? profile.bookings
                                  .map(
                                      (b) => `<tr>
                                        <td><strong>${escapeHtml(b.booking_code)}</strong></td>
                                        <td>№${escapeHtml(b.room_number)} (${escapeHtml(b.category_name)})</td>
                                        <td>${formatDate(b.check_in_date)} — ${formatDate(b.check_out_date)}</td>
                                        <td>${formatMoney(b.nightly_rate)}/ночь</td>
                                        <td><span class="badge badge-${b.status}">${BOOKING_STATUS_LABELS[b.status]}</span></td>
                                    </tr>`
                                  )
                                  .join("")
                            : `<tr><td colspan="5" class="muted">Проживаний пока не было.</td></tr>`
                    }
                </tbody>
            </table>
        </div>
        `
    );
}