document.addEventListener("DOMContentLoaded", () => {
  const { escapeHtml, fetchJson, renderDataSourceBadge } = window.CareerPathUI;
  const grid = document.getElementById("career-grid");
  const countEl = document.getElementById("career-count");
  const sourceEl = document.getElementById("career-source");
  const errorEl = document.getElementById("career-error");
  const searchInput = document.getElementById("career-search");
  const domainBtns = document.querySelectorAll("[data-domain]");

  let activeDomain = "all";

  domainBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      activeDomain = btn.dataset.domain;
      domainBtns.forEach((b) => b.classList.toggle("active", b === btn));
      loadCareers();
    });
  });

  let debounceTimer;
  searchInput.addEventListener("input", () => {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(loadCareers, 220);
  });

  async function loadCareers() {
    errorEl.classList.add("hidden");
    const q = searchInput.value.trim();
    const qs = new URLSearchParams({ domain: activeDomain, q });

    try {
      const data = await fetchJson(`/api/careers?${qs.toString()}`);
      sourceEl.innerHTML = renderDataSourceBadge(data.source);
      const items = data.items || [];
      countEl.textContent = `Showing ${items.length} career track${items.length === 1 ? "" : "s"}`;

      if (!items.length) {
        grid.innerHTML = '<div class="notice-box">No career tracks matched your search. Try another keyword.</div>';
        return;
      }

      grid.innerHTML = items
        .map(
          (item) => `
          <article class="card">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:0.5rem; flex-wrap:wrap;">
              <span class="badge badge-purple">${escapeHtml(item.domain)}</span>
              <span class="badge badge-verified">Verified Official Info</span>
            </div>
            <h3>${escapeHtml(item.title)}</h3>
            <ul class="card-meta-list">
              <li><strong>Best After 10th:</strong> ${escapeHtml(item.recommended_10th_pathway)}</li>
              <li><strong>Qualifications:</strong> ${escapeHtml(item.qualifications)}</li>
              <li><strong>Key Skills Needed:</strong> ${escapeHtml(item.key_skills)}</li>
              <li><strong>Entrance Exams:</strong> ${escapeHtml(item.entrance_exams)}</li>
              <li><strong>Career Opportunities:</strong> ${escapeHtml(item.career_opportunities)}</li>
              <li><strong>Telangana Pathway:</strong> ${escapeHtml(item.telangana_pathway_note)}</li>
            </ul>
            <div class="card-footer">
              <a href="${escapeHtml(item.official_source_url)}" target="_blank" rel="noopener noreferrer" class="btn btn-secondary btn-sm">
                ${escapeHtml(item.official_source_name)} &#8599;
              </a>
              <a href="/colleges" class="btn btn-soft-purple btn-sm">Find Colleges</a>
            </div>
          </article>
        `
        )
        .join("");
    } catch (err) {
      errorEl.textContent = `Could not load careers: ${err.message}`;
      errorEl.classList.remove("hidden");
    }
  }

  loadCareers();
});
