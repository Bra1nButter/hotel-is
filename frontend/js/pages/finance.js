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

export async function renderFinancePage(container, ctx) {
    const isAdminOrMgr = ["admin", "manager"].includes(ctx.user.role);
    const [payments, services, summary] = await Promise.all([
        ctx.api.get("/api/payments?limit=100"),
        ctx.api.get("/api/services"),
        ctx.api.get("/api/dashboard/summary"),
    ]);

    container.innerHTML = `
        <div class="card">
            <div class="toolbar">
                <div>
                    <h3 style="margin:0">Экспорт отчетности в Excel (CSV)</h3>
                    <span class="small-text muted">Показатели: ADR ${formatMoney(summary.kpi.adr)} • RevPAR ${formatMoney(summary.kpi.revpar)} • Выручка за месяц ${formatMoney(summary.kpi.month_revenue)}</span>
                </div>
                <div class="toolbar-group">
                    <button class="btn btn-secondary btn-sm export-btn" data-ds="guests">⬇ Гости CSV</button>
                    <button class="btn btn-secondary btn-sm export-btn" data-ds="bookings">⬇ Бронирования CSV</button>
                    <button class="btn btn-secondary btn-sm export-btn" data-ds="payments">⬇ Платежи CSV</button>
                </div>
            </div>
        </div>

        <div class="grid-2">
            <div class="card">
                <div class="toolbar" style="margin-bottom:0.85rem">
                    <h3 style="margin:0">Каталог доп. услуг</h3>
                    ${isAdminOrMgr ? `<button id="svc-add-btn" class="btn btn-primary btn-sm">+ Новая услуга</button>` : ""}
                </div>
                <div class="table-wrap">
                    <table>
                        <thead><tr><th>Услуга</th><th>Категория</th><th class="text-right">Цена</th><th>Статус</th><th></th></tr></thead>
                        <tbody>
                            ${services
                                .map(
                                    (s) => `<tr>
                                    <td><strong>${escapeHtml(s.name)}</strong><br><span class="muted small-text">за ${escapeHtml(s.unit)}</span></td>
                                    <td>${SERVICE_CAT_LABELS[s.category] || s.category}</td>
                                    <td class="text-right"><strong>${formatMoney(s.price)}</strong></td>
                                    <td><span class="badge ${s.is_active ? "badge-success" : "badge-standard"}">${s.is_active ? "Активна" : "Скрыта"}</span></td>
                                    <td class="text-right">
                                        ${isAdminOrMgr ? `<button class="btn btn-ghost btn-sm svc-edit-btn" data-id="${s.id}">Ред.</button>` : ""}
                                    </td>
                                </tr>`
                                )
                                .join("")}
                        </tbody>
                    </table>
                </div>
            </div>

            <div class="card">
                <h3 style="margin-top:0">Кассовый журнал (последние операции)</h3>
                <div class="table-wrap">
                    <table>
                        <thead><tr><th>Чек / Дата</th><th>Гость / Бронь</th><th>Способ</th><th class="text-right">Сумма</th></tr></thead>
                        <tbody>
                            ${payments
                                .map(
                                    (p) => `<tr>
                                    <td><strong>${escapeHtml(p.receipt_number)}</strong><br><span class="muted small-text">${formatDateTime(p.paid_at)}</span></td>
                                    <td>${escapeHtml(p.guest_name)}<br><span class="muted small-text">${escapeHtml(p.booking_code)} • №${escapeHtml(p.room_number)}</span></td>
                                    <td>${PAYMENT_TYPE_LABELS[p.payment_type]}<br><span class="muted small-text">${PAYMENT_METHOD_LABELS[p.payment_method]}</span></td>
                                    <td class="text-right"><strong style="color:${p.payment_type === "refund" ? "var(--danger)" : "var(--success)"}">${p.payment_type === "refund" ? "-" : "+"}${formatMoney(p.amount)}</strong></td>
                                </tr>`
                                )
                                .join("")}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    `;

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

    document.getElementById("svc-add-btn")?.addEventListener("click", () => {
        openServiceModal(ctx, null, () => renderFinancePage(container, ctx));
    });
    container.querySelectorAll(".svc-edit-btn").forEach((btn) => {
        const svc = services.find((s) => s.id === Number(btn.dataset.id));
        btn.addEventListener("click", () => openServiceModal(ctx, svc, () => renderFinancePage(container, ctx)));
    });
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