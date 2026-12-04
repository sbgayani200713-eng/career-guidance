document.addEventListener("DOMContentLoaded", () => {
  const { escapeHtml, fetchJson, renderDataSourceBadge } = window.CareerPathUI;
  const grid = document.getElementById("pathway-grid");
  const countEl = document.getElementById("pathway-count");
  const sourceEl = document.getElementById("pathway-source");
  const errorEl = document.getElementById("pathway-error");
  const searchInput = document.getElementById("pathway-search");
  const categoryBtns = document.querySelectorAll("[data-category]");

  const params = new URLSearchParams(window.location.search);
  let activeCategory = params.get("category") || "all";

  categoryBtns.forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.category === activeCategory);
    btn.addEventListener("click", () => {
      activeCategory = btn.dataset.category;
      categoryBtns.forEach((b) => b.classList.toggle("active", b === btn));
      loadPathways();
    });
  });

  let debounceTimer;
  searchInput.addEventListener("input", () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(loadPathways, 220);
  });

  async function loadPathways() {
    errorEl.classList.add("hidden");
    const q = searchInput.value.trim();
    const qs = new URLSearchParams({ category: activeCategory, q });

    try {
      const data = await fetchJson(`/api/pathways?${qs.toString()}`);
      sourceEl.innerHTML = renderDataSourceBadge(data.source);
      const items = data.items || [];
      countEl.textContent = `Showing ${items.length} education pathway${items.length === 1 ? "" : "s"}`;

      if (!items.length) {
        grid.innerHTML = '<div class="notice-box">No pathways matched your filter. Try clearing the search box.</div>';
        return;
      }

      grid.innerHTML = items
        .map(
          (item) => `
          <article class="card">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem; flex-wrap:wrap;">
              <span class="badge badge-blue">${escapeHtml(item.category)} • ${escapeHtml(item.code)}</span>
              <span class="badge badge-verified">Verified Official Info</span>
            </div>
            <h3>${escapeHtml(item.name)}</h3>
            <ul class="card-meta-list">
              <li><strong>Duration:</strong> ${escapeHtml(item.duration)}</li>
              <li><strong>Eligibility:</strong> ${escapeHtml(item.eligibility)}</li>
              <li><strong>Core Subjects:</strong> ${escapeHtml(item.core_subjects)}</li>
              <li><strong>Further Study Options:</strong> ${escapeHtml(item.further_study_options)}</li>
              <li><strong>Key Entrance / Admissions:</strong> ${escapeHtml(item.entrance_exams)}</li>
              <li><strong>Telangana Note:</strong> ${escapeHtml(item.telangana_notes)}</li>
            </ul>
            <div class="card-footer">
              <a href="${escapeHtml(item.official_portal_url)}" target="_blank" rel="noopener noreferrer" class="btn btn-secondary btn-sm">
                ${escapeHtml(item.official_portal_name)} &#8599;
              </a>
              <a href="/assessment" class="btn btn-soft-purple btn-sm">Check If This Fits Me</a>
            </div>
          </article>
        `
        )
        .join("");
    } catch (err) {
      errorEl.textContent = `Could not load pathways: ${err.message}`;
      errorEl.classList.remove("hidden");
    }
  }

  loadPathways();
});
