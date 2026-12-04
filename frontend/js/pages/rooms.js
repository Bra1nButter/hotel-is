import {
    HK_STATUS_LABELS,
    HK_TYPE_LABELS,
    ROOM_STATUS_LABELS,
    closeModal,
    escapeHtml,
    formatDateTime,
    formatMoney,
    openModal,
    showToast,
} from "../ui.js";

export async function renderRoomsPage(container, ctx, initialTab = "rooms") {
    let activeTab = initialTab;
    const isAdminOrMgr = ["admin", "manager"].includes(ctx.user.role);

    async function render() {
        container.innerHTML = `
            <div class="tabs">
                <button class="tab-btn ${activeTab === "rooms" ? "active" : ""}" data-tab="rooms">Номерной фонд</button>
                <button class="tab-btn ${activeTab === "housekeeping" ? "active" : ""}" data-tab="housekeeping">Служба уборки (Хаускипинг)</button>
                <button class="tab-btn ${activeTab === "categories" ? "active" : ""}" data-tab="categories">Категории и тарифы</button>
            </div>
            <div id="rooms-tab-body">Загрузка...</div>
        `;

        container.querySelectorAll(".tab-btn").forEach((btn) => {
            btn.addEventListener("click", () => {
                activeTab = btn.dataset.tab;
                render();
            });
        });

        const body = document.getElementById("rooms-tab-body");
        if (activeTab === "rooms") {
            await renderRoomsGrid(body, ctx, isAdminOrMgr, render);
        } else if (activeTab === "housekeeping") {
            await renderHousekeeping(body, ctx, render);
        } else {
            await renderCategories(body, ctx, isAdminOrMgr, render);
        }
    }

    await render();
}

async function renderRoomsGrid(target, ctx, isAdminOrMgr, reloadParent) {
    const [rooms, categories] = await Promise.all([
        ctx.api.get("/api/rooms"),
        ctx.api.get("/api/categories"),
    ]);

    target.innerHTML = `
        <div class="card">
            <div class="toolbar" style="margin-bottom:1rem">
                <div class="toolbar-group">
                    <select id="rm-status-filter">
                        <option value="">Все статусы</option>
                        <option value="available">Свободен</option>
                        <option value="occupied">Занят</option>
                        <option value="cleaning">На уборке</option>
                        <option value="maintenance">Ремонт</option>
                    </select>
                </div>
                ${isAdminOrMgr ? `<button id="rm-add-btn" class="btn btn-primary btn-sm">+ Добавить номер</button>` : ""}
            </div>
            <div id="rooms-cards-grid" class="rooms-grid"></div>
        </div>
    `;

    function drawCards(statusFilter = "") {
        const filtered = statusFilter ? rooms.filter((r) => r.status === statusFilter) : rooms;
        const grid = document.getElementById("rooms-cards-grid");
        grid.innerHTML = filtered
            .map(
                (r) => `
            <div class="room-card status-${r.status}">
                <div class="toolbar">
                    <strong style="font-size:1.15rem">№${escapeHtml(r.room_number)}</strong>
                    <span class="badge badge-${r.status}">${ROOM_STATUS_LABELS[r.status]}</span>
                </div>
                <div><strong>${escapeHtml(r.category_name)}</strong> • ${r.floor} этаж</div>
                <div class="small-text muted">До ${r.capacity} гостей • ${formatMoney(r.base_price)}/ночь</div>
                <div class="small-text muted">${escapeHtml(r.notes || "Без примечаний")}</div>
                ${
                    r.status !== "occupied"
                        ? `<div class="toolbar" style="margin-top:auto;padding-top:0.5rem">
                            <select class="rm-status-select" data-id="${r.id}">
                                <option value="available" ${r.status === "available" ? "selected" : ""}>Свободен</option>
                                <option value="cleaning" ${r.status === "cleaning" ? "selected" : ""}>Уборка</option>
                                <option value="maintenance" ${r.status === "maintenance" ? "selected" : ""}>Ремонт</option>
                            </select>
                        </div>`
                        : `<div class="small-text" style="margin-top:auto;color:var(--primary);font-weight:600">Занят гостем</div>`
                }
            </div>`
            )
            .join("");

        grid.querySelectorAll(".rm-status-select").forEach((sel) => {
            sel.addEventListener("change", async () => {
                try {
                    await ctx.api.patch(`/api/rooms/${sel.dataset.id}/status`, { status: sel.value });
                    showToast("Статус номера обновлен.", "success");
                    reloadParent();
                } catch (err) {
                    showToast(err.message, "error");
                    reloadParent();
                }
            });
        });
    }

    drawCards();
    document.getElementById("rm-status-filter").addEventListener("change", (e) => drawCards(e.target.value));

    document.getElementById("rm-add-btn")?.addEventListener("click", () => {
        openModal(
            "Добавить номер в фонд",
            `
            <form id="rm-create-form" class="form-stack">
                <div class="form-grid-2">
                    <div class="field"><label>Номер комнаты</label><input name="room_number" required placeholder="402" /></div>
                    <div class="field"><label>Этаж</label><input type="number" name="floor" required value="4" /></div>
                </div>
                <div class="field">
                    <label>Категория</label>
                    <select name="category_id">${categories.map((c) => `<option value="${c.id}">${escapeHtml(c.name)} (${formatMoney(c.base_price)})</option>`).join("")}</select>
                </div>
                <div class="field"><label>Примечание</label><input name="notes" placeholder="Вид на город..." /></div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" id="rm-cancel-btn">Отмена</button>
                    <button type="submit" class="btn btn-primary">Создать номер</button>
                </div>
            </form>
            `
        );
        document.getElementById("rm-cancel-btn").addEventListener("click", closeModal);
        document.getElementById("rm-create-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            const fd = new FormData(e.target);
            try {
                await ctx.api.post("/api/rooms", {
                    room_number: fd.get("room_number"),
                    floor: Number(fd.get("floor")),
                    category_id: Number(fd.get("category_id")),
                    notes: fd.get("notes") || "",
                });
                closeModal();
                showToast("Новый номер добавлен!", "success");
                reloadParent();
            } catch (err) {
                showToast(err.message, "error");
            }
        });
    });
}

async function renderHousekeeping(target, ctx, reloadParent) {
    const [tasks, rooms, staff] = await Promise.all([
        ctx.api.get("/api/housekeeping"),
        ctx.api.get("/api/rooms"),
        ctx.api.get("/api/auth/staff"),
    ]);

    target.innerHTML = `
        <div class="card">
            <div class="toolbar" style="margin-bottom:1rem">
                <h3 style="margin:0">Задачи на уборку и обслуживание</h3>
                <button id="hk-new-btn" class="btn btn-primary btn-sm">+ Новая заявка</button>
            </div>
            <div class="table-wrap">
                <table>
                    <thead><tr><th>Номер</th><th>Тип</th><th>Приоритет</th><th>Исполнитель</th><th>Статус</th><th>Создана</th><th></th></tr></thead>
                    <tbody>
                        ${tasks
                            .map(
                                (t) => `
                            <tr>
                                <td><strong>№${escapeHtml(t.room_number)}</strong> (${t.floor} эт.)<br><span class="muted small-text">${escapeHtml(t.notes || "")}</span></td>
                                <td>${HK_TYPE_LABELS[t.task_type]}</td>
                                <td><span class="badge ${t.priority === "urgent" ? "badge-urgent" : "badge-standard"}">${t.priority === "urgent" ? "Срочно" : "Обычный"}</span></td>
                                <td>${escapeHtml(t.assigned_to_name)}</td>
                                <td><span class="badge badge-${t.status}">${HK_STATUS_LABELS[t.status]}</span></td>
                                <td class="small-text">${formatDateTime(t.created_at)}</td>
                                <td class="text-right">
                                    ${t.status === "pending" ? `<button class="btn btn-secondary btn-sm hk-act-btn" data-id="${t.id}" data-status="in_progress">В работу</button>` : ""}
                                    ${t.status !== "done" ? `<button class="btn btn-success btn-sm hk-act-btn" data-id="${t.id}" data-status="done">Готово</button>` : `<span class="small-text muted">Завершено</span>`}
                                </td>
                            </tr>`
                            )
                            .join("")}
                    </tbody>
                </table>
            </div>
        </div>
    `;

    target.querySelectorAll(".hk-act-btn").forEach((btn) => {
        btn.addEventListener("click", async () => {
            try {
                await ctx.api.patch(`/api/housekeeping/${btn.dataset.id}`, { status: btn.dataset.status });
                showToast(
                    btn.dataset.status === "done"
                        ? "Задача выполнена! Если номер убирался, он переведен в «Свободен»."
                        : "Задача взята в работу.",
                    "success"
                );
                reloadParent();
            } catch (err) {
                showToast(err.message, "error");
            }
        });
    });

    document.getElementById("hk-new-btn").addEventListener("click", () => {
        openModal(
            "Создать заявку на уборку / ремонт",
            `
            <form id="hk-form" class="form-stack">
                <div class="form-grid-2">
                    <div class="field">
                        <label>Номер</label>
                        <select name="room_id">${rooms.map((r) => `<option value="${r.id}">№${escapeHtml(r.room_number)} (${ROOM_STATUS_LABELS[r.status]})</option>`).join("")}</select>
                    </div>
                    <div class="field">
                        <label>Тип задачи</label>
                        <select name="task_type">
                            <option value="daily_cleaning">Текущая уборка</option>
                            <option value="checkout_cleaning">Генеральная уборка</option>
                            <option value="maintenance">Техобслуживание / Ремонт</option>
                        </select>
                    </div>
                </div>
                <div class="form-grid-2">
                    <div class="field">
                        <label>Приоритет</label>
                        <select name="priority"><option value="normal">Обычный</option><option value="urgent">Срочный</option></select>
                    </div>
                    <div class="field">
                        <label>Исполнитель</label>
                        <select name="assigned_to">
                            <option value="">Не назначен</option>
                            ${staff.map((s) => `<option value="${s.id}">${escapeHtml(s.full_name)}</option>`).join("")}
                        </select>
                    </div>
                </div>
                <div class="field"><label>Комментарий</label><input name="notes" placeholder="Например: заменить лампу в ванной" /></div>
                <div class="modal-footer">
                    <button type="button" class="btn btn-secondary" id="hk-cancel-btn">Отмена</button>
                    <button type="submit" class="btn btn-primary">Создать заявку</button>
                </div>
            </form>
            `
        );
        document.getElementById("hk-cancel-btn").addEventListener("click", closeModal);
        document.getElementById("hk-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            const fd = new FormData(e.target);
            try {
                await ctx.api.post("/api/housekeeping", {
                    room_id: Number(fd.get("room_id")),
                    task_type: fd.get("task_type"),
                    priority: fd.get("priority"),
                    assigned_to: fd.get("assigned_to") ? Number(fd.get("assigned_to")) : null,
                    notes: fd.get("notes") || "",
                });
                closeModal();
                showToast("Заявка создана.", "success");
                reloadParent();
            } catch (err) {
                showToast(err.message, "error");
            }
        });
    });
}

async function renderCategories(target, ctx, isAdminOrMgr, reloadParent) {
    const categories = await ctx.api.get("/api/categories");
    target.innerHTML = `
        <div class="card">
            <div class="toolbar" style="margin-bottom:1rem">
                <h3 style="margin:0">Тарифная сетка и категории номеров</h3>
                ${isAdminOrMgr ? `<button id="cat-add-btn" class="btn btn-primary btn-sm">+ Новая категория</button>` : ""}
            </div>
            <div class="table-wrap">
                <table>
                    <thead><tr><th>Категория</th><th>Мест</th><th>Площадь</th><th>Номеров</th><th>Тариф / ночь</th><th>Удобства</th><th></th></tr></thead>
                    <tbody>
                        ${categories
                            .map(
                                (c) => `
                            <tr>
                                <td><strong>${escapeHtml(c.name)}</strong><br><span class="muted small-text">${escapeHtml(c.description)}</span></td>
                                <td>${c.capacity}</td>
                                <td>${c.area_sqm} м²</td>
                                <td>${c.rooms_count}</td>
                                <td><strong>${formatMoney(c.base_price)}</strong></td>
                                <td class="small-text">${escapeHtml(c.amenities)}</td>
                                <td class="text-right">
                                    ${isAdminOrMgr ? `<button class="btn btn-secondary btn-sm cat-edit-btn" data-id="${c.id}">Изменить</button>` : ""}
                                </td>
                            </tr>`
                            )
                            .join("")}
                    </tbody>
                </table>
            </div>
        </div>
    `;

    document.getElementById("cat-add-btn")?.addEventListener("click", () => openCategoryModal(ctx, null, reloadParent));
    target.querySelectorAll(".cat-edit-btn").forEach((btn) => {
        const cat = categories.find((c) => c.id === Number(btn.dataset.id));
        btn.addEventListener("click", () => openCategoryModal(ctx, cat, reloadParent));
    });
}

function openCategoryModal(ctx, existing, reloadParent) {
    openModal(
        existing ? `Редактировать категорию «${existing.name}»` : "Новая категория номера",
        `
        <form id="cat-form" class="form-stack">
            <div class="form-grid-2">
                <div class="field"><label>Название</label><input name="name" required value="${escapeHtml(existing?.name || "")}" /></div>
                <div class="field"><label>Базовая цена (₽/ночь)</label><input type="number" name="base_price" min="100" step="100" required value="${existing?.base_price || 4500}" /></div>
            </div>
            <div class="form-grid-2">
                <div class="field"><label>Макс. гостей</label><input type="number" name="capacity" min="1" max="12" required value="${existing?.capacity || 2}" /></div>
                <div class="field"><label>Площадь (м²)</label><input type="number" name="area_sqm" min="5" step="0.5" required value="${existing?.area_sqm || 24}" /></div>
            </div>
            <div class="field"><label>Удобства</label><input name="amenities" value="${escapeHtml(existing?.amenities || "")}" placeholder="Wi-Fi, Кондиционер, ТВ" /></div>
            <div class="field"><label>Описание</label><textarea name="description" rows="2">${escapeHtml(existing?.description || "")}</textarea></div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary" id="cat-cancel">Отмена</button>
                <button type="submit" class="btn btn-primary">Сохранить</button>
            </div>
        </form>
        `
    );
    document.getElementById("cat-cancel").addEventListener("click", closeModal);
    document.getElementById("cat-form").addEventListener("submit", async (e) => {
        e.preventDefault();
        const fd = new FormData(e.target);
        const payload = {
            name: fd.get("name"),
            base_price: Number(fd.get("base_price")),
            capacity: Number(fd.get("capacity")),
            area_sqm: Number(fd.get("area_sqm")),
            amenities: fd.get("amenities") || "",
            description: fd.get("description") || "",
        };
        try {
            if (existing) {
                await ctx.api.put(`/api/categories/${existing.id}`, payload);
                showToast("Тариф категории обновлен (существующие брони не затронуты).", "success");
            } else {
                await ctx.api.post("/api/categories", payload);
                showToast("Категория создана.", "success");
            }
            closeModal();
            reloadParent();
        } catch (err) {
            showToast(err.message, "error");
        }
    });
}