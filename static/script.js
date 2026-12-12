document.addEventListener("DOMContentLoaded", () => {
    const generateBtn = document.getElementById("generateBtn");
    const btnLabel = document.getElementById("btnLabel");
    const copyBtn = document.getElementById("copyBtn");
    const copyLabel = document.getElementById("copyLabel");

    const quoteCard = document.getElementById("quoteCard");
    const quoteText = document.getElementById("quoteText");
    const quoteAuthor = document.getElementById("quoteAuthor");
    const quoteTime = document.getElementById("quoteTime");
    const quoteStatusPill = document.getElementById("quoteStatusPill");

    const errorBanner = document.getElementById("errorBanner");
    const errorMessage = document.getElementById("errorMessage");
    const dismissErrorBtn = document.getElementById("dismissErrorBtn");

    const historyList = document.getElementById("historyList");
    const historyBadge = document.getElementById("historyBadge");

    let hasActiveQuote = !copyBtn.disabled;

    function formatTimestamp(isoString) {
        if (!isoString) {
            return "";
        }
        const date = new Date(isoString);
        if (Number.isNaN(date.getTime())) {
            return isoString;
        }
        return new Intl.DateTimeFormat(undefined, {
            dateStyle: "medium",
            timeStyle: "short",
        }).format(date);
    }

    function hydrateTimestamps() {
        document.querySelectorAll("[data-timestamp]").forEach((element) => {
            const raw = element.getAttribute("data-timestamp");
            if (raw) {
                element.textContent = formatTimestamp(raw);
            }
        });
    }

    function showError(message) {
        errorMessage.textContent = message;
        errorBanner.hidden = false;
    }

    function hideError() {
        errorBanner.hidden = true;
        errorMessage.textContent = "";
    }

    function setLoading(isLoading) {
        generateBtn.disabled = isLoading;
        generateBtn.classList.toggle("is-loading", isLoading);
        quoteCard.classList.toggle("is-updating", isLoading);
        btnLabel.textContent = isLoading ? "Fetching Quote..." : "Generate New Quote";
    }

    function updateSpotlight(quote, isDuplicate) {
        quoteText.textContent = quote.quote_text;
        quoteAuthor.textContent = `\u2014 ${quote.author}`;
        quoteTime.setAttribute("data-timestamp", quote.fetched_at);
        quoteTime.textContent = formatTimestamp(quote.fetched_at);

        quoteStatusPill.classList.remove("is-new", "is-duplicate");
        if (isDuplicate) {
            quoteStatusPill.textContent = "Already in History";
            quoteStatusPill.classList.add("is-duplicate");
        } else {
            quoteStatusPill.textContent = "Saved to History";
            quoteStatusPill.classList.add("is-new");
        }

        hasActiveQuote = true;
        copyBtn.disabled = false;
    }

    function renderHistory(history, totalCount) {
        const count = Array.isArray(history) ? history.length : 0;
        const total = typeof totalCount === "number" ? totalCount : count;
        historyBadge.textContent = `${count} shown \u2022 ${total} total`;

        historyList.innerHTML = "";

        if (!count) {
            const emptyState = document.createElement("div");
            emptyState.className = "history-empty";
            emptyState.innerHTML =
                '<p>No quotes saved yet. Click <strong>Generate New Quote</strong> above to start your collection.</p>';
            historyList.appendChild(emptyState);
            return;
        }

        history.forEach((item) => {
            const article = document.createElement("article");
            article.className = "history-item";

            const quoteParagraph = document.createElement("p");
            quoteParagraph.className = "history-quote";
            quoteParagraph.textContent = `\u201C${item.quote_text}\u201D`;

            const footer = document.createElement("div");
            footer.className = "history-item-footer";

            const authorSpan = document.createElement("span");
            authorSpan.className = "history-author";
            authorSpan.textContent = `\u2014 ${item.author}`;

            const timeEl = document.createElement("time");
            timeEl.className = "history-time";
            timeEl.setAttribute("data-timestamp", item.fetched_at);
            timeEl.textContent = formatTimestamp(item.fetched_at);

            footer.append(authorSpan, timeEl);
            article.append(quoteParagraph, footer);
            historyList.appendChild(article);
        });
    }

    async function handleGenerateQuote() {
        hideError();
        setLoading(true);

        try {
            const response = await fetch("/api/quotes/generate", {
                method: "POST",
                headers: {
                    Accept: "application/json",
                },
            });

            const data = await response.json().catch(() => null);

            if (!response.ok || !data || !data.quote) {
                const message =
                    (data && data.error) ||
                    "Could not fetch a new quote right now. Your existing history is still available.";
                showError(message);

                if (data && Array.isArray(data.history)) {
                    renderHistory(data.history, data.total_count);
                }
                return;
            }

            updateSpotlight(data.quote, Boolean(data.duplicate));
            renderHistory(data.history, data.total_count);
        } catch (_networkError) {
            showError(
                "Unable to reach the server. Please make sure the application is running and try again."
            );
        } finally {
            setLoading(false);
        }
    }

    async function handleCopyQuote() {
        if (!hasActiveQuote) {
            return;
        }
        const textToCopy = `"${quoteText.textContent.trim()}" ${quoteAuthor.textContent.trim()}`;
        try {
            await navigator.clipboard.writeText(textToCopy);
            copyLabel.textContent = "Copied!";
            window.setTimeout(() => {
                copyLabel.textContent = "Copy";
            }, 1600);
        } catch (_err) {
            copyLabel.textContent = "Copy";
        }
    }

    generateBtn.addEventListener("click", handleGenerateQuote);
    copyBtn.addEventListener("click", handleCopyQuote);
    dismissErrorBtn.addEventListener("click", hideError);

    hydrateTimestamps();
});
