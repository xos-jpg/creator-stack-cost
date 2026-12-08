(function () {
  // Mobile navigation drawer
  const navToggle = document.getElementById("nav-toggle");
  const primaryNav = document.getElementById("primary-nav");
  if (navToggle && primaryNav) {
    navToggle.addEventListener("click", () => {
      const open = primaryNav.classList.toggle("open");
      navToggle.setAttribute("aria-expanded", String(open));
    });
    primaryNav.querySelectorAll("a").forEach((link) => {
      link.addEventListener("click", () => {
        primaryNav.classList.remove("open");
        navToggle.setAttribute("aria-expanded", "false");
      });
    });
  }

  // Directory tabs + live search filter
  const dirTabs = document.querySelectorAll("[data-dir-tab]");
  const dirPanels = {
    tiers: document.getElementById("dir-panel-tiers"),
    comparisons: document.getElementById("dir-panel-comparisons"),
  };
  const dirFilter = document.getElementById("directory-filter");
  const dirEmpty = document.getElementById("dir-empty");
  let activeDirTab = "tiers";

  function applyDirFilter() {
    const panel = dirPanels[activeDirTab];
    if (!panel) return;
    const q = (dirFilter ? dirFilter.value : "").trim().toLowerCase();
    let visibleCount = 0;
    panel.querySelectorAll(".dir-item").forEach((item) => {
      const text = item.getAttribute("data-search") || item.textContent.toLowerCase();
      const match = !q || text.includes(q);
      item.hidden = !match;
      if (match) visibleCount += 1;
    });
    if (dirEmpty) dirEmpty.hidden = visibleCount > 0;
  }

  function setDirTab(tabName) {
    if (!dirPanels[tabName]) return;
    activeDirTab = tabName;
    dirTabs.forEach((btn) => {
      const isCurrent = btn.getAttribute("data-dir-tab") === tabName;
      btn.classList.toggle("active", isCurrent);
      btn.setAttribute("aria-selected", String(isCurrent));
    });
    Object.keys(dirPanels).forEach((key) => {
      if (dirPanels[key]) dirPanels[key].hidden = key !== tabName;
    });
    applyDirFilter();
  }

  if (dirTabs.length > 0) {
    dirTabs.forEach((btn) => {
      btn.addEventListener("click", () => setDirTab(btn.getAttribute("data-dir-tab")));
    });
    if (dirFilter) {
      dirFilter.addEventListener("input", applyDirFilter);
    }
    const syncHashTab = () => {
      if (window.location.hash === "#comparisons") setDirTab("comparisons");
      else if (window.location.hash === "#tiers") setDirTab("tiers");
    };
    window.addEventListener("hashchange", syncHashTab);
    syncHashTab();
  }

  const dataEl = document.getElementById("catalog-data");
  if (!dataEl) return;

  const catalog = JSON.parse(dataEl.textContent);
  let activeSlug = "10000-subscribers";

  const chipContainer = document.getElementById("tier-chips");
  const subsInput = document.getElementById("min-subs");
  const salesInput = document.getElementById("monthly-sales");
  const coursesInput = document.getElementById("min-courses");
  const catSelect = document.getElementById("provider-category");
  const billingSelect = document.getElementById("billing-cycle");
  const billingButtons = document.querySelectorAll("[data-billing-val]");
  const resetBtn = document.getElementById("reset-calc");

  const subsVal = document.getElementById("subs-val");
  const salesVal = document.getElementById("sales-val");
  const coursesVal = document.getElementById("courses-val");
  const savingsEl = document.getElementById("savings-banner");
  const verdictEl = document.getElementById("verdict-cards");
  const tbody = document.getElementById("results-body");

  const featuredPresets = catalog.tiers.slice(0, 8);

  function applyTier(slug) {
    const t = catalog.tiers.find((x) => x.slug === slug);
    if (!t) return;
    activeSlug = slug;
    subsInput.value = String(t.subscribers);
    salesInput.value = String(t.monthlySales);
    coursesInput.value = String(t.courses);
    catSelect.value = t.category || "All";
  }

  function renderChips() {
    chipContainer.innerHTML = "";
    featuredPresets.forEach((t) => {
      const isActive = activeSlug === t.slug;
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "app-chip" + (isActive ? " active" : "");
      btn.innerHTML = `<span>${t.shortLabel}</span>`;
      btn.addEventListener("click", () => {
        applyTier(t.slug);
        renderChips();
        renderResults();
      });
      chipContainer.appendChild(btn);
    });
  }

  function renderVerdictCard(labelText, match, featured) {
    if (!match) return "";
    const btnClass = featured ? "btn-primary" : "btn-secondary";
    const feeNote = match.txFee > 0 ? `incl. $${match.txFee.toFixed(0)} tx fee` : "0% platform sales fee";
    return `
      <div class="verdict-card${featured ? " featured" : ""}">
        <div>
          <span class="verdict-label">${labelText}</span>
          <div class="verdict-top">
            <div class="prov-cell">
              <span class="prov-badge" style="background:${match.provider.accent}">${match.provider.badge}</span>
              <div>
                <strong>${match.provider.name}</strong>
                <div class="prov-sub">${match.plan.name}</div>
              </div>
            </div>
            <div class="verdict-price">$${match.totalCost.toFixed(0)}<span>/mo</span></div>
          </div>
          <div class="verdict-specs">
            Base $${match.baseCost.toFixed(0)}/mo &middot; ${feeNote} &middot; ${match.provider.category}
          </div>
          <div class="verdict-perk">${match.provider.perk}</div>
        </div>
        <a class="${btnClass}" href="${match.aff.url}" target="_blank" rel="nofollow sponsored noopener noreferrer">${match.aff.ctaLabel}</a>
      </div>
    `;
  }

  function renderResults() {
    const subs = Number(subsInput.value);
    const sales = Number(salesInput.value);
    const courses = Number(coursesInput.value);
    const catFilter = catSelect.value;
    const billing = billingSelect.value;

    subsVal.textContent = `${subs.toLocaleString()} subs`;
    salesVal.textContent = `$${sales.toLocaleString()}/mo`;
    coursesVal.textContent = courses === 0 ? "None (Email only)" : `${courses} course${courses > 1 ? "s" : ""}`;

    const matches = [];
    catalog.providers.forEach((prov) => {
      if (catFilter !== "All" && prov.category !== catFilter) return;
      if (courses > 0 && !prov.includesCourses) return;
      const aff = catalog.affiliates[prov.id] || { url: "#", ctaLabel: "View Plan →" };

      const qualifying = prov.plans
        .filter((p) => p.maxSubs >= subs && p.maxCourses >= courses)
        .map((p) => {
          const baseCost = billing === "annual" ? p.priceAnnual : p.priceMonthly;
          const txFee = sales * (Number(prov.txFeePct) || 0);
          return { plan: p, baseCost, txFee, totalCost: baseCost + txFee };
        })
        .sort((a, b) => a.totalCost - b.totalCost);

      if (qualifying.length > 0) {
        const best = qualifying[0];
        matches.push({
          provider: prov,
          plan: best.plan,
          baseCost: best.baseCost,
          txFee: best.txFee,
          totalCost: best.totalCost,
          aff,
        });
      }
    });

    matches.sort((a, b) => a.totalCost - b.totalCost);

    const lowest = matches.length ? matches[0] : null;
    const highest = matches.length > 1 ? matches[matches.length - 1] : null;

    if (lowest && highest && highest.totalCost > lowest.totalCost) {
      const annualSavings = Math.round((highest.totalCost - lowest.totalCost) * 12);
      savingsEl.innerHTML = `
        <div>
          <div class="summary-main"><strong>${subs.toLocaleString()} Subscribers</strong>${sales > 0 ? ` + $${sales.toLocaleString()}/mo sales` : ""}${courses > 0 ? ` + ${courses} courses` : ""}</div>
          <div class="summary-sub">Switching from ${highest.provider.name} ($${highest.totalCost.toFixed(0)}/mo) to ${lowest.provider.name} ($${lowest.totalCost.toFixed(0)}/mo)</div>
        </div>
        <div class="savings-pill">Save ~$${annualSavings.toLocaleString()}/yr</div>
      `;
    } else {
      savingsEl.innerHTML = `
        <div>
          <div class="summary-main"><strong>${subs.toLocaleString()} Subscribers</strong> &rarr; All-in monthly cost including commerce fees</div>
          <div class="summary-sub">${matches.length} qualifying platforms ranked</div>
        </div>
      `;
    }

    if (matches.length > 0) {
      const cheapest = matches[0];
      const allInOne = matches.find((m) => m.provider.id === "systeme-io") || matches.find((m) => m.provider.category === "All-in-One");
      const newsletter = matches.find((m) => m.provider.id === "beehiiv") || matches.find((m) => m.provider.id === "kit");

      const seen = new Set();
      const picks = [];
      const addPick = (lbl, m, feat) => {
        if (!m || seen.has(m.provider.id)) return;
        seen.add(m.provider.id);
        picks.push(renderVerdictCard(lbl, m, feat));
      };
      addPick("Lowest All-In Cost", cheapest, true);
      addPick("Best 0%-Fee All-in-One", allInOne, false);
      addPick("Best Newsletter Growth", newsletter, false);
      verdictEl.innerHTML = picks.join("");
    } else {
      verdictEl.innerHTML = "";
    }

    if (matches.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:var(--muted);padding:24px;">No single platform matches those filters. Try setting Courses to 0 or Category to All.</td></tr>`;
      return;
    }

    tbody.innerHTML = matches
      .map((m, idx) => {
        const badge =
          idx === 0
            ? `<span class="tag tag-best">Lowest All-In</span>`
            : m.provider.id === "systeme-io"
            ? `<span class="tag tag-accent">0% Fee</span>`
            : m.provider.id === "beehiiv"
            ? `<span class="tag">Ad Network</span>`
            : "";
        const feeText = m.txFee > 0 ? `+$${m.txFee.toFixed(0)} (${(m.provider.txFeePct * 100).toFixed(1)}%)` : "0%";
        return `
          <tr>
            <td>
              <div class="prov-cell">
                <span class="prov-badge" style="background:${m.provider.accent}">${m.provider.badge}</span>
                <div>
                  <strong>${m.provider.name}</strong>${badge}
                  <div class="prov-sub">${m.provider.perk}</div>
                </div>
              </div>
            </td>
            <td class="mono">${m.plan.name}</td>
            <td class="num mono">${m.plan.maxSubs >= 200000 ? "Unlimited" : m.plan.maxSubs.toLocaleString()}</td>
            <td class="num mono">$${m.baseCost.toFixed(0)}/mo</td>
            <td class="num mono">${feeText}</td>
            <td class="price">$${m.totalCost.toFixed(0)}<span class="price-unit">/mo</span></td>
            <td><a class="btn-row" href="${m.aff.url}" target="_blank" rel="nofollow sponsored noopener noreferrer">${m.aff.ctaLabel}</a></td>
          </tr>
        `;
      })
      .join("");
  }

  billingButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      const val = btn.getAttribute("data-billing-val");
      billingSelect.value = val;
      billingButtons.forEach((b) => b.classList.toggle("active", b === btn));
      renderResults();
    });
  });

  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      billingSelect.value = "monthly";
      billingButtons.forEach((b) => b.classList.toggle("active", b.getAttribute("data-billing-val") === "monthly"));
      applyTier("10000-subscribers");
      renderChips();
      renderResults();
    });
  }

  [subsInput, salesInput, coursesInput, catSelect, billingSelect].forEach((el) => {
    el.addEventListener("input", () => {
      activeSlug = "";
      renderChips();
      renderResults();
    });
    el.addEventListener("change", () => {
      renderResults();
    });
  });

  applyTier(activeSlug);
  renderChips();
  renderResults();
})();
