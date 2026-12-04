export const ROLE_LABELS = {
    admin: "Администратор",
    manager: "Управляющий",
    reception: "Ресепшен",
    housekeeping: "Горничная",
};

export const ROOM_STATUS_LABELS = {
    available: "Свободен",
    occupied: "Занят",
    cleaning: "Уборка",
    maintenance: "Ремонт",
};

export const BOOKING_STATUS_LABELS = {
    reserved: "Забронировано",
    checked_in: "Проживает",
    checked_out: "Выселен",
    cancelled: "Отменено",
    no_show: "Незаезд",
};

export const LOYALTY_LABELS = {
    standard: "Standard (0%)",
    silver: "Silver (5%)",
    gold: "Gold (10%)",
    vip: "VIP (15%)",
};

export const PAYMENT_METHOD_LABELS = {
    cash: "Наличные",
    card: "Банковская карта",
    transfer: "Перевод / СБП",
    corporate: "Безнал (Юр. лицо)",
};

export const PAYMENT_TYPE_LABELS = {
    prepayment: "Предоплата",
    final: "Оплата",
    refund: "Возврат",
};

export const HK_STATUS_LABELS = {
    pending: "Ожидает",
    in_progress: "В работе",
    done: "Выполнено",
};

export const HK_TYPE_LABELS = {
    checkout_cleaning: "Уборка после выезда",
    daily_cleaning: "Текущая уборка",
    maintenance: "Техобслуживание",
};

export function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

export function formatMoney(amount) {
    const num = Number(amount || 0);
    return new Intl.NumberFormat("ru-RU", {
        style: "currency",
        currency: "RUB",
        minimumFractionDigits: 0,
        maximumFractionDigits: 2,
    }).format(num);
}

export function formatDate(isoDate) {
    if (!isoDate) return "—";
    const d = new Date(isoDate);
    if (Number.isNaN(d.getTime())) return escapeHtml(isoDate);
    return d.toLocaleDateString("ru-RU");
}

export function formatDateTime(isoDateTime) {
    if (!isoDateTime) return "—";
    const d = new Date(isoDateTime);
    if (Number.isNaN(d.getTime())) return escapeHtml(isoDateTime);
    return d.toLocaleString("ru-RU", { dateStyle: "short", timeStyle: "short" });
}

export function showToast(message, type = "info") {
    const container = document.getElementById("toast-container");
    const el = document.createElement("div");
    el.className = `toast ${type}`;
    el.textContent = message;
    container.appendChild(el);
    setTimeout(() => {
        el.remove();
    }, 3600);
}

export function openModal(title, bodyHtml) {
    const root = document.getElementById("modal-root");
    root.innerHTML = `
        <div class="modal-backdrop" id="active-modal-backdrop">
            <div class="modal-dialog" role="dialog" aria-modal="true">
                <div class="modal-header">
                    <h2>${escapeHtml(title)}</h2>
                    <button type="button" class="btn btn-ghost btn-sm" id="modal-close-btn">✕ Закрыть</button>
                </div>
                <div id="modal-body-content">${bodyHtml}</div>
            </div>
        </div>
    `;
    const closeBtn = document.getElementById("modal-close-btn");
    const backdrop = document.getElementById("active-modal-backdrop");
    closeBtn.addEventListener("click", closeModal);
    backdrop.addEventListener("click", (e) => {
        if (e.target === backdrop) closeModal();
    });
}

export function closeModal() {
    document.getElementById("modal-root").innerHTML = "";
}