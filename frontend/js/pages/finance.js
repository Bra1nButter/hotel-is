import {
    PAYMENT_METHOD_LABELS,
    PAYMENT_TYPE_LABELS,
    closeModal,
    escapeHtml,
    formatDateTime,
    formatMoney,
    openModal,
    showToast,
} from "../ui.js";

const SERVICE_CAT_LABELS = {
    food: "Питание",
    spa: "SPA и отдых",
    transfer: "Трансфер",
    laundry: "Прачечная",
    other: "Прочее",
};

export async function renderFinancePage(container, ctx, initialTab = "payments") {
    let activeTab = initialTab;
    const isAdminOrMgr = ["admin", "manager"].includes(ctx.user.role);
    const [payments, services, summary] = await Promise.all([
        ctx.api.get("/api/payments?limit=100"),
        ctx.api.get("/api/services"),
        ctx.api.get("/api/dashboard/summary"),
    ]);

    function renderBody() {
        const body = document.getElementById("fin-tab-body");
        if (!body) return;

        if (activeTab === "payments") {
            body.innerHTML = `
                <div class="card">
                    <div class="toolbar" style="margin-bottom:0.9rem">
                        <h3 class="section-title">Кассовый журнал операций</h3>
                        <span class="muted small-text">Показано последних операций: ${payments.length}</span>
                    </div>
                    <div class="table-wrap">
                        <table>
                            <thead>
                                <tr>
                                    <th>Номер чека</th>
                                    <th>Дата и время</th>
                                    <th>Гость и бронь</th>
                                    <th>Тип / Способ</th>
                                    <th>Оформил</th>
                                    <th class="text-right">Сумма</th>
                                </tr>
                            </thead>
                            <tbody>
                                ${payments
                                    .map(
                                        (p) => `<tr>
                                        <td><strong>${escapeHtml(p.receipt_number)}</strong></td>
                                        <td class="small-text muted">${formatDateTime(p.paid_at)}</td>
                                        <td>${escapeHtml(p.guest_name)}<div class="muted small-text">${escapeHtml(p.booking_code)} • №${escapeHtml(p.room_number)}</div></td>
                                        <td>${PAYMENT_TYPE_LABELS[p.payment_type]}<div class="muted small-text">${PAYMENT_METHOD_LABELS[p.payment_method]}</div></td>
                                        <td class="small-text muted">${escapeHtml(p.processed_by_name)}</td>
                                        <td class="text-right"><strong style="color:${p.payment_type === "refund" ? "var(--danger)" : "var(--success)"}">${p.payment_type === "refund" ? "-" : "+"}${formatMoney(p.amount)}</strong></td>
                                    </tr>`
                                    )
                                    .join("")}
                            </tbody>
                        </table>
                    </div>
                </div>
            `;
        } else {
            body.innerHTML = `
                <div class="card">
                    <div class="toolbar" style="margin-bottom:0.9rem">
                        <h3 class="section-title">Справочник дополнительных услуг</h3>
                        ${isAdminOrMgr ? `<button id="svc-add-btn" class="btn btn-primary btn-sm">+ Новая услуга</button>` : ""}
                    </div>
                    <div class="table-wrap">
                        <table>
                            <thead>
                                <tr>
                                    <th>Наименование</th>
                                    <th>Категория</th>
                                    <th>Ед. измерения</th>
                                    <th class="text-right">Цена</th>
                                    <th>Статус</th>
                                    <th></th>
                                </tr>
                            </thead>
                            <tbody>
                                ${services
                                    .map(
                                        (s) => `<tr>
                                        <td><strong>${escapeHtml(s.name)}</strong></td>
                                        <td>${SERVICE_CAT_LABELS[s.category] || s.category}</td>
                                        <td class="muted">${escapeHtml(s.unit)}</td>
                                        <td class="text-right"><strong>${formatMoney(s.price)}</strong></td>
                                        <td><span class="badge ${s.is_active ? "badge-success" : "badge-standard"}">${s.is_active ? "Активна" : "Скрыта"}</span></td>
                                        <td class="text-right">
                                            ${isAdminOrMgr ? `<button class="btn btn-secondary btn-sm svc-edit-btn" data-id="${s.id}">Изменить</button>` : ""}
                                        </td>
                                    </tr>`
                                    )
                                    .join("")}
                            </tbody>
                        </table>
                    </div>
                </div>
            `;

            document.getElementById("svc-add-btn")?.addEventListener("click", () => {
                openServiceModal(ctx, null, () => renderFinancePage(container, ctx, "services"));
            });
            body.querySelectorAll(".svc-edit-btn").forEach((btn) => {
                const svc = services.find((s) => s.id === Number(btn.dataset.id));
                btn.addEventListener("click", () => openServiceModal(ctx, svc, () => renderFinancePage(container, ctx, "services")));
            });
        }
    }

    container.innerHTML = `
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">Выручка за месяц</div>
                <div class="kpi-value">${formatMoney(summary.kpi.month_revenue)}</div>
                <div class="kpi-sub">Подтвержденные поступления</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Средний тариф (ADR)</div>
                <div class="kpi-value">${formatMoney(summary.kpi.adr)}</div>
                <div class="kpi-sub">За проданный номер</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Доход на номер (RevPAR)</div>
                <div class="kpi-value">${formatMoney(summary.kpi.revpar)}</div>
                <div class="kpi-sub">По всему фонду</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-label">Ожидаемая доплата</div>
                <div class="kpi-value">${formatMoney(summary.revenue_breakdown.pending_balance)}</div>
                <div class="kpi-sub">По активным проживаниям</div>
            </div>
        </div>

        <div class="card">
            <div class="toolbar">
                <div class="tabs" style="border-bottom:none;padding-bottom:0">
                    <button type="button" class="tab-btn fin-tab-btn ${activeTab === "payments" ? "active" : ""}" data-tab="payments">
                        Кассовый журнал (${payments.length})
                    </button>
                    <button type="button" class="tab-btn fin-tab-btn ${activeTab === "services" ? "active" : ""}" data-tab="services">
                        Каталог доп. услуг (${services.length})
                    </button>
                </div>
                <div class="toolbar-group">
                    <button class="btn btn-secondary btn-sm export-btn" data-ds="guests">⬇ Гости CSV</button>
                    <button class="btn btn-secondary btn-sm export-btn" data-ds="bookings">⬇ Брони CSV</button>
                    <button class="btn btn-secondary btn-sm export-btn" data-ds="payments">⬇ Платежи CSV</button>
                </div>
            </div>
        </div>

        <div id="fin-tab-body"></div>
    `;

    container.querySelectorAll(".fin-tab-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
            activeTab = btn.dataset.tab;
            container.querySelectorAll(".fin-tab-btn").forEach((el) => el.classList.remove("active"));
            btn.classList.add("active");
            renderBody();
        });
    });

    container.querySelectorAll(".export-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
            try {
                const ds = btn.dataset.ds;
                await ctx.api.downloadFile(`/api/reports/export/${ds}`, `hotelflow_${ds}.csv`);
                showToast(`Файл hotelflow_${ds}.csv скачан.`, "success");
            } catch (err) {
                showToast(err.message, "error");
            }
        });
    });

    renderBody();
}

function openServiceModal(ctx, existing, onSaved) {
    openModal(
        existing ? "Редактировать услугу" : "Новая дополнительная услуга",
        `
        <form id="svc-form" class="form-stack">
            <div class="field"><label>Название</label><input name="name" required value="${escapeHtml(existing?.name || "")}" /></div>
            <div class="form-grid-3">
                <div class="field">
                    <label>Категория</label>
                    <select name="category">
                        <option value="food" ${existing?.category === "food" ? "selected" : ""}>Питание</option>
                        <option value="spa" ${existing?.category === "spa" ? "selected" : ""}>SPA</option>
                        <option value="transfer" ${existing?.category === "transfer" ? "selected" : ""}>Трансфер</option>
                        <option value="laundry" ${existing?.category === "laundry" ? "selected" : ""}>Прачечная</option>
                        <option value="other" ${existing?.category === "other" ? "selected" : ""}>Прочее</option>
                    </select>
                </div>
                <div class="field"><label>Цена (₽)</label><input type="number" name="price" min="0" step="10" required value="${existing?.price ?? 500}" /></div>
                <div class="field"><label>Единица измерения</label><input name="unit" required value="${escapeHtml(existing?.unit || "шт.")}" /></div>
            </div>
            <div class="field">
                <label>Доступна для начисления</label>
                <select name="is_active">
                    <option value="true" ${existing?.is_active !== false ? "selected" : ""}>Да</option>
                    <option value="false" ${existing?.is_active === false ? "selected" : ""}>Нет (скрыть)</option>
                </select>
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" id="svc-cancel">Отмена</button>
                <button type="submit" class="btn btn-primary">Сохранить</button>
            </div>
        </form>
        `
    );
    document.getElementById("svc-cancel").addEventListener("click", closeModal);
    document.getElementById("svc-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const payload = {
            name: fd.get("name"),
            category: fd.get("category"),
            price: Number(fd.get("price")),
            unit: fd.get("unit"),
            is_active: fd.get("is_active") === "true",
        };
        try {
            if (existing) {
                await ctx.api.put(`/api/services/${existing.id}`, payload);
                showToast("Услуга обновлена.", "success");
            } else {
                await ctx.api.post("/api/services", payload);
                showToast("Услуга добавлена в каталог.", "success");
            }
            closeModal();
            onSaved();
        } catch (err) {
            showToast(err.message, "error");
        }
    });
}