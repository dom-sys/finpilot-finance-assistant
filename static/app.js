// ---------- Filters: update the page as soon as one changes ----------
const filters = document.getElementById("filters");
const dates = document.getElementById("dates");
document.getElementById("apply").hidden = true;

filters.addEventListener("change", (event) => {
    const isCustom = filters.elements.period.value === "custom";

    if (event.target.name === "period") {
        dates.hidden = !isCustom;
        dates.querySelectorAll("input").forEach((input) => {
            input.disabled = !isCustom;
        });
    }

    // Typing a date fires a change for each part, so wait for the Apply button
    if (isCustom && ["period", "start", "end"].includes(event.target.name)) {
        document.getElementById("apply").hidden = false;
        return;
    }
    filters.requestSubmit();
});

// ---------- Select a bar to filter by that category ----------
const categoryChart = document.getElementById("category-chart");
if (categoryChart) {
    categoryChart.on("plotly_click", (event) => {
        filters.elements.category.value = event.points[0].y;
        filters.requestSubmit();
    });
}

// ---------- Search the transaction table ----------
const rows = [...document.querySelectorAll("#transactions tbody tr")];

document.getElementById("search").addEventListener("input", (event) => {
    const text = event.target.value.trim().toLowerCase();
    let shown = 0;

    rows.forEach((row) => {
        const matches = row.textContent.toLowerCase().includes(text);
        row.hidden = !matches;
        if (matches) shown += 1;
    });

    document.getElementById("result-count").textContent = `${shown} shown`;
    document.getElementById("no-results").hidden = shown > 0;
});

// ---------- Upload window ----------
const dialog = document.getElementById("upload-dialog");
document.getElementById("open-upload").addEventListener("click", () => dialog.showModal());
document.getElementById("close-upload").addEventListener("click", () => dialog.close());
