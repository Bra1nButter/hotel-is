import { escapeHtml, showToast } from "../ui.js";

const SAMPLE_QUESTIONS = [
    "Какие таблицы есть в базе данных и как они связаны?",
    "Как работает защита от овербукинга при бронировании?",
    "Как рассчитывается скидка по программе лояльности?",
    "Какие принципы SOLID и SRP применены в проекте?",
    "Какие роли сотрудников и права доступа существуют?",
];

export async function renderRagPage(container, ctx) {
    const stats = await ctx.api.get("/api/rag/stats");
    const canReindex = ["admin", "manager"].includes(ctx.user.role);

    container.innerHTML = `
        <div class="card">
            <div class="toolbar" style="margin-bottom:0.9rem">
                <div>
                    <h2 style="margin:0 0 0.25rem">RAG-помощник по проекту HotelFlow PMS</h2>
                    <span class="muted small-text">
                        Проиндексировано файлов: <strong>${stats.documents_count}</strong> •
                        Фрагментов (chunks): <strong>${stats.chunks_count}</strong> •
                        Режим генерации: <strong>${escapeHtml(stats.generator_mode)}</strong>
                    </span>
                </div>
                ${canReindex ? `<button id="rag-reindex-btn" class="btn btn-secondary btn-sm">↻ Переиндексировать корпус</button>` : ""}
            </div>

            <div class="rag-chips" style="margin-bottom:1rem">
                ${SAMPLE_QUESTIONS.map(
                    (q) => `<button type="button" class="btn btn-secondary btn-sm rag-sample-btn" data-q="${escapeHtml(q)}">${escapeHtml(q)}</button>`
                ).join("")}
            </div>

            <form id="rag-ask-form" class="toolbar" style="gap:0.75rem">
                <input id="rag-question-input" type="text" required placeholder="Задайте вопрос по архитектуре, БД, бизнес-правилам или API проекта..." style="flex:1;min-width:260px" />
                <button type="submit" class="btn btn-primary">Найти ответ</button>
            </form>
        </div>

        <div id="rag-result-area" class="hidden"></div>

        <div class="card">
            <h4 style="margin:0 0 0.5rem">Источники в индексе базы знаний</h4>
            <div class="rag-chips">
                ${stats.sources.map((s) => `<span class="badge badge-standard">${escapeHtml(s)}</span>`).join("")}
            </div>
        </div>
    `;

    const inputEl = document.getElementById("rag-question-input");
    const resultArea = document.getElementById("rag-result-area");

    async function askQuestion(q) {
        inputEl.value = q;
        resultArea.classList.remove("hidden");
        resultArea.innerHTML = `<div class="card muted">Поиск релевантных фрагментов и синтез ответа...</div>`;
        try {
            const res = await ctx.api.post("/api/rag/ask", { question: q, top_k: 4 });
            resultArea.innerHTML = `
                <div class="card" style="margin-bottom:1rem">
                    <div class="toolbar" style="margin-bottom:0.65rem">
                        <h3 style="margin:0">Ответ на основе базы знаний</h3>
                        <span class="badge badge-info">${escapeHtml(res.generator_mode)}</span>
                    </div>
                    <div class="rag-answer-box">${escapeHtml(res.answer)}</div>
                </div>
                <div class="card">
                    <h4 style="margin:0 0 0.75rem">Найденные фрагменты контекста (${res.sources.length})</h4>
                    <div class="form-stack">
                        ${
                            res.sources.length
                                ? res.sources
                                      .map(
                                          (s) => `
                                    <div class="rag-source-card">
                                        <div class="toolbar" style="margin-bottom:0.35rem">
                                            <strong>${escapeHtml(s.source)} — ${escapeHtml(s.section)}</strong>
                                            <span class="badge badge-primary">Score: ${s.score}</span>
                                        </div>
                                        <div class="small-text muted" style="white-space:pre-wrap">${escapeHtml(s.excerpt)}</div>
                                    </div>`
                                      )
                                      .join("")
                                : `<p class="muted">Подходящих фрагментов не найдено.</p>`
                        }
                    </div>
                </div>
            `;
        } catch (err) {
            resultArea.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
        }
    }

    document.getElementById("rag-ask-form").addEventListener("submit", (e) => {
        e.preventDefault();
        const q = inputEl.value.trim();
        if (q) askQuestion(q);
    });

    container.querySelectorAll(".rag-sample-btn").forEach((btn) => {
        btn.addEventListener("click", () => askQuestion(btn.dataset.q));
    });

    document.getElementById("rag-reindex-btn")?.addEventListener("click", async () => {
        try {
            const updated = await ctx.api.post("/api/rag/reindex", {});
            showToast(`Индекс обновлен: ${updated.chunks_count} фрагментов.`, "success");
            renderRagPage(container, ctx);
        } catch (err) {
            showToast(err.message, "error");
        }
    });
}