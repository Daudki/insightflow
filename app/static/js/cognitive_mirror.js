const form = document.getElementById("mirror-form");
const thought = document.getElementById("thought");
const output = document.getElementById("mirror-output");
const emptyState = document.getElementById("mirror-empty");

function capitalize(text) {
    return typeof text === "string" && text.length > 0
        ? text.charAt(0).toUpperCase() + text.slice(1)
        : "";
}

function renderEmpty() {
    output.innerHTML = `
        <div id="mirror-empty" class="space-y-3 text-center text-slate-700">
            <div class="text-4xl">✨</div>
            <p class="text-xl font-semibold text-gray-900 dark:text-white">Ready when you are</p>
            <p class="text-sm leading-6 text-slate-600">Submit a short text sample and see MindLens reflect emotion, sentiment, and a concise mind-state summary.</p>
        </div>
    `;
}

function renderError(message = "Something went wrong. Please try again.") {
    output.innerHTML = `
        <div class="space-y-4 text-center text-slate-700">
            <div class="text-4xl">⚠️</div>
            <p class="text-xl font-semibold text-slate-900">Unable to analyze</p>
            <p class="text-sm leading-6 text-slate-600">${message}</p>
        </div>
    `;
}

function renderResult(result) {
    const confidencePct = typeof result.confidence === "number"
        ? Math.round(result.confidence * 100)
        : result.confidence;

    output.innerHTML = `
        <div class="space-y-6 text-slate-700">
            <div class="rounded-3xl bg-white p-6 shadow-sm border border-slate-200">
                <h2 class="text-2xl font-semibold text-slate-900">Analysis Results</h2>
                <div class="mt-6 grid gap-4 sm:grid-cols-3">
                    <div class="rounded-3xl border border-slate-200 bg-slate-50 p-5">
                        <p class="text-xs uppercase tracking-[0.2em] text-slate-500">Emotion</p>
                        <p class="mt-4 text-2xl font-semibold text-slate-900">${capitalize(result.emotion)}</p>
                    </div>
                    <div class="rounded-3xl border border-slate-200 bg-slate-50 p-5">
                        <p class="text-xs uppercase tracking-[0.2em] text-slate-500">Sentiment</p>
                        <p class="mt-4 text-2xl font-semibold text-slate-900">${capitalize(result.sentiment)}</p>
                    </div>
                    <div class="rounded-3xl border border-slate-200 bg-slate-50 p-5">
                        <p class="text-xs uppercase tracking-[0.2em] text-slate-500">Confidence</p>
                        <p class="mt-4 text-2xl font-semibold text-slate-900">${confidencePct}%</p>
                    </div>
                </div>
            </div>

            <div class="rounded-3xl border border-slate-200 bg-slate-50 p-6 shadow-sm">
                <p class="text-xs uppercase tracking-[0.2em] text-slate-500">Mind State</p>
                <p class="mt-4 text-lg leading-8 text-slate-900">${result.mind_state}</p>
            </div>

            ${result.top_emotions && result.top_emotions.length ? `
                <div class="rounded-3xl border border-slate-200 bg-slate-50 p-6 shadow-sm">
                    <p class="text-xs uppercase tracking-[0.2em] text-slate-500">Top Emotions</p>
                    <ul class="mt-4 space-y-3 text-slate-700">
                        ${result.top_emotions.map(e => `
                            <li class="rounded-2xl border border-slate-200 bg-white p-4">
                                <p class="font-semibold text-slate-900">${capitalize(e.emotion)}</p>
                                <p class="text-sm text-slate-600">${Math.round((e.probability || 0) * 100)}%</p>
                            </li>
                        `).join("")}
                    </ul>
                </div>
            ` : ""}
        </div>
    `;
}

function setLoading(isLoading) {
    const button = form.querySelector("button[type=submit]");
    if (!button) return;
    button.disabled = isLoading;
    button.textContent = isLoading ? "Analyzing..." : "Reflect with MindLens";
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const text = thought.value.trim();
    if (!text) {
        renderError("Please enter something to analyze.");
        return;
    }

    setLoading(true);
    renderEmpty();

    try {
        const response = await fetch("/api/mindlens/predict", {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({ text }),
        });

        if (!response.ok) {
            const payload = await response.json().catch(() => null);
            renderError(payload?.detail || "Unable to analyze your text.");
            return;
        }

        const result = await response.json();
        renderResult(result);
    } catch (error) {
        console.error(error);
        renderError("Unable to connect to MindLens service.");
    } finally {
        setLoading(false);
    }
});

renderEmpty();
