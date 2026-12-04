document.addEventListener("DOMContentLoaded", () => {
  const { escapeHtml, fetchJson, renderDataSourceBadge } = window.CareerPathUI;
  const grid = document.getElementById("scholarship-grid");
  const countEl = document.getElementById("scholarship-count");
  const sourceEl = document.getElementById("scholarship-source");
  const errorEl = document.getElementById("scholarship-error");
  const searchInput = document.getElementById("scholarship-search");
  const providerBtns = document.querySelectorAll("[data-provider]");

  let activeProvider = "all";

  providerBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeProvider = btn.dataset.provider;
      providerBtns.forEach((b) => b.classList.toggle("active", b === btn));
      loadScholarships();
    });
  });

  let debounceTimer;
  searchInput.addEventListener("input", () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(loadScholarships, 220);
  });

  async function loadScholarships() {
    errorEl.classList.add("hidden");
    const q = searchInput.value.trim();
    const qs = new URLSearchParams({ provider_type: activeProvider, q });

    try {
      const data = await fetchJson(`/api/scholarships?${qs.toString()}`);
      sourceEl.innerHTML = renderDataSourceBadge(data.source);
      const items = data.items || [];
      countEl.textContent = `Showing ${items.length} verified scholarship${items.length === 1 ? "" : "s"}`;

      if (!items.length) {
        grid.innerHTML = '<div class="notice-box">No scholarships matched your search. Try clearing the search box.</div>';
        return;
      }

      grid.innerHTML = items
        .map(
          (item) => `
          <article class="card">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem; flex-wrap:wrap;">
              <span class="badge badge-purple">${escapeHtml(item.provider_type)}</span>
              <span class="badge badge-verified">Official Portal Listed</span>
            </div>
            <h3>${escapeHtml(item.name)}</h3>
            <p><strong>Provider:</strong> ${escapeHtml(item.provider_name)}</p>
            <ul class="card-meta-list">
              <li><strong>Education Level:</strong> ${escapeHtml(item.education_level)}</li>
              <li><strong>Eligibility:</strong> ${escapeHtml(item.eligibility_summary)}</li>
              <li><strong>Income Limit:</strong> ${escapeHtml(item.income_limit)}</li>
              <li><strong>Benefit:</strong> ${escapeHtml(item.benefit_summary)}</li>
              <li><strong>Deadlines &amp; Schedule:</strong> ${escapeHtml(item.application_window)}</li>
            </ul>
            <div class="card-footer">
              <a href="${escapeHtml(item.official_url)}" target="_blank" rel="noopener noreferrer" class="btn btn-primary btn-sm">
                Apply on ${escapeHtml(item.official_portal_name)} &#8599;
              </a>
            </div>
          </article>
        `
        )
        .join("");
    } catch (err) {
      errorEl.textContent = `Could not load scholarships: ${err.message}`;
      errorEl.classList.remove("hidden");
    }
  }

  loadScholarships();
});
