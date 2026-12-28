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
  let latestMatches = [];

  const chipContainer = document.getElementById("tier-chips");
  const subsInput = document.getElementById("min-subs");
  const subsNumInput = document.getElementById("min-subs-num");
  const salesInput = document.getElementById("monthly-sales");
  const coursesInput = document.getElementById("min-courses");
  const catSelect = document.getElementById("provider-category");
  const billingSelect = document.getElementById("billing-cycle");
  const billingButtons = document.querySelectorAll("[data-billing-val]");
  const resetBtn = document.getElementById("reset-calc");
  const copyLinkBtn = document.getElementById("copy-calc-link");
  const copyMdBtn = document.getElementById("copy-md");
  const goHref = (m) => (window.location.protocol === "file:" ? m.aff.url : `/go/${m.provider.id}`);

  const subsVal = document.getElementById("subs-val");
  const salesVal = document.getElementById("sales-val");
  const coursesVal = document.getElementById("courses-val");
  const savingsEl = document.getElementById("savings-banner");
  const verdictEl = document.getElementById("verdict-cards");
  const curveCard = document.getElementById("curve-card");
  const curveLegend = document.getElementById("curve-legend");
  const curveSvgWrap = document.getElementById("curve-svg-wrap");
  const tbody = document.getElementById("results-body");

  const featuredPresets = catalog.tiers.slice(0, 8);

  function syncUrlState() {
    if (!window.history || !window.history.replaceState) return;
    const params = new URLSearchParams();
    params.set("subs", subsInput.value);
    params.set("sales", salesInput.value);
    params.set("courses", coursesInput.value);
    if (catSelect.value !== "All") params.set("cat", catSelect.value);
    if (billingSelect.value !== "monthly") params.set("billing", billingSelect.value);
    const nextUrl = `${window.location.pathname}?${params.toString()}${window.location.hash || ""}`;
    window.history.replaceState(null, "", nextUrl);
  }

  function applyUrlParams() {
    const params = new URLSearchParams(window.location.search);
    if (!params.toString()) return false;
    let applied = false;
    const clamp = (val, min, max) => Math.max(min, Math.min(max, val));
    if (params.has("subs")) {
      const n = Number(params.get("subs"));
      if (!Number.isNaN(n)) {
        subsInput.value = String(clamp(Math.round(n / 250) * 250, 250, 100000));
        applied = true;
      }
    }
    if (params.has("sales")) {
      const n = Number(params.get("sales"));
      if (!Number.isNaN(n)) {
        salesInput.value = String(clamp(Math.round(n / 250) * 250, 0, 10000));
        applied = true;
      }
    }
    if (params.has("courses")) {
      const n = Number(params.get("courses"));
      if (!Number.isNaN(n)) {
        coursesInput.value = String(clamp(Math.round(n), 0, 15));
        applied = true;
      }
    }
    if (params.has("cat")) {
      const c = params.get("cat");
      if ([...catSelect.options].some((o) => o.value === c)) {
        catSelect.value = c;
        applied = true;
      }
    }
    if (params.has("billing")) {
      const b = params.get("billing");
      if (b === "monthly" || b === "annual") {
        billingSelect.value = b;
        billingButtons.forEach((btn) => btn.classList.toggle("active", btn.getAttribute("data-billing-val") === b));
        applied = true;
      }
    }
    if (applied) activeSlug = "";
    return applied;
  }

  function renderCurveChart(matches, subs, sales, courses, billing) {
    if (!curveCard || !curveSvgWrap || !curveLegend) return;
    if (matches.length < 2) {
      curveCard.hidden = true;
      return;
    }
    curveCard.hidden = false;

    const milestones = [1000, 5000, 10000, 25000, 50000];
    const xLabels = ["1k", "5k", "10k", "25k", "50k"];

    // Pick up to 5 diverse platforms from qualifying matches (cheapest + highest + key contrasts)
    const selected = [];
    const seen = new Set();
    const pick = (m) => {
      if (!m || seen.has(m.provider.id) || selected.length >= 5) return;
      seen.add(m.provider.id);
      selected.push(m.provider);
    };
    pick(matches[0]);
    pick(matches.find((m) => m.provider.id === "beehiiv"));
    pick(matches.find((m) => m.provider.id === "kit"));
    pick(matches.find((m) => m.provider.id === "brevo"));
    pick(matches.find((m) => m.provider.id === "substack"));
    pick(matches[matches.length - 1]);
    matches.forEach((m) => pick(m));

    const series = selected.map((prov) => {
      const pts = milestones.map((ms) => {
        const qualifying = prov.plans
          .filter((p) => p.maxSubs >= ms && p.maxCourses >= courses)
          .map((p) => {
            const base = billing === "annual" ? p.priceAnnual : p.priceMonthly;
            const tx = sales * (Number(prov.txFeePct) || 0);
            return base + tx;
          })
          .sort((a, b) => a - b);
        return qualifying.length ? qualifying[0] : null;
      });
      return { prov, pts };
    });

    let maxVal = 100;
    series.forEach((s) => s.pts.forEach((v) => { if (v !== null && v > maxVal) maxVal = v; }));
    const yMax = Math.ceil(maxVal / 100) * 100;

    const W = 640;
    const H = 200;
    const padL = 52;
    const padR = 20;
    const padT = 16;
    const padB = 30;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;

    const xFor = (idx) => padL + (idx / (milestones.length - 1)) * plotW;
    const yFor = (val) => padT + plotH - (val / yMax) * plotH;

    let gridSvg = "";
    const yTicks = 4;
    for (let i = 0; i <= yTicks; i++) {
      const val = Math.round((yMax / yTicks) * i);
      const y = yFor(val);
      gridSvg += `<line x1="${padL}" y1="${y.toFixed(1)}" x2="${W - padR}" y2="${y.toFixed(1)}" stroke="#e7e5e4" stroke-width="1" />`;
      gridSvg += `<text x="${padL - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="11" fill="#71717a" font-family="ui-monospace,monospace">$${val}</text>`;
    }

    let xAxisSvg = "";
    milestones.forEach((ms, i) => {
      const x = xFor(i);
      xAxisSvg += `<text x="${x.toFixed(1)}" y="${H - 8}" text-anchor="middle" font-size="11" fill="#52525b" font-family="ui-monospace,monospace">${xLabels[i]}</text>`;
    });

    // Current subscriber marker line
    let markerSvg = "";
    if (subs >= 1000 && subs <= 50000) {
      let idxPos = 0;
      for (let i = 0; i < milestones.length - 1; i++) {
        if (subs >= milestones[i] && subs <= milestones[i + 1]) {
          idxPos = i + (subs - milestones[i]) / (milestones[i + 1] - milestones[i]);
          break;
        }
      }
      const mx = padL + (idxPos / (milestones.length - 1)) * plotW;
      markerSvg = `<line x1="${mx.toFixed(1)}" y1="${padT}" x2="${mx.toFixed(1)}" y2="${padT + plotH}" stroke="#c2410c" stroke-width="1.2" stroke-dasharray="4 3" opacity="0.65" />`;
    }

    let linesSvg = "";
    series.forEach(({ prov, pts }) => {
      const coords = [];
      pts.forEach((v, i) => {
        if (v !== null) coords.push(`${xFor(i).toFixed(1)},${yFor(v).toFixed(1)}`);
      });
      if (coords.length >= 2) {
        linesSvg += `<polyline fill="none" stroke="${prov.accent}" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round" points="${coords.join(" ")}" />`;
      }
      pts.forEach((v, i) => {
        if (v !== null) {
          linesSvg += `<circle cx="${xFor(i).toFixed(1)}" cy="${yFor(v).toFixed(1)}" r="3.2" fill="${prov.accent}" stroke="#ffffff" stroke-width="1.2"><title>${prov.name} at ${xLabels[i]}: $${v.toFixed(0)}/mo</title></circle>`;
        }
      });
    });

    curveSvgWrap.innerHTML = `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Monthly cost scaling from 1k to 50k subscribers">${gridSvg}${markerSvg}${linesSvg}${xAxisSvg}</svg>`;
    curveLegend.innerHTML = series
      .map(({ prov }) => `<span class="legend-item"><span class="legend-dot" style="background:${prov.accent}"></span>${prov.name}</span>`)
      .join("");
  }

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
        syncUrlState();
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
        <a class="${btnClass}" href="${goHref(match)}" target="_blank" rel="nofollow sponsored noopener noreferrer">${match.aff.ctaLabel}</a>
      </div>
    `;
  }

  function renderResults() {
    const subs = Number(subsInput.value);
    const sales = Number(salesInput.value);
    const courses = Number(coursesInput.value);
    const catFilter = catSelect.value;
    const billing = billingSelect.value;

    if (subsNumInput && document.activeElement !== subsNumInput) subsNumInput.value = String(subs);
    subsVal.textContent = `${subs.toLocaleString()} subs`;
    salesVal.textContent = `$${sales.toLocaleString()}/mo`;
    coursesVal.textContent = courses === 0 ? "None (Email only)" : `${courses} course${courses > 1 ? "s" : ""}`;
    subsInput.setAttribute("aria-valuetext", `${subs.toLocaleString()} subscribers`);
    salesInput.setAttribute("aria-valuetext", `$${sales.toLocaleString()} per month`);
    coursesInput.setAttribute("aria-valuetext", `${courses} courses`);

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
    latestMatches = matches;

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

    renderCurveChart(matches, subs, sales, courses, billing);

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
            <td class="col-prov">
              <div class="prov-cell">
                <span class="prov-badge" style="background:${m.provider.accent}">${m.provider.badge}</span>
                <div>
                  <strong>${m.provider.name}</strong>${badge}
                  <div class="prov-sub">${m.provider.perk}</div>
                  ${m.provider.billingTrap ? `<div class="prov-trap">Note: ${m.provider.billingTrap}</div>` : ""}
                </div>
              </div>
            </td>
            <td class="mono td-plan">${m.plan.name}</td>
            <td class="num mono">${m.plan.maxSubs >= 200000 ? "Unlimited" : m.plan.maxSubs.toLocaleString()}</td>
            <td class="num mono">$${m.baseCost.toFixed(0)}/mo</td>
            <td class="num mono">${feeText}</td>
            <td class="price">$${m.totalCost.toFixed(0)}<span class="price-unit">/mo</span></td>
            <td><a class="btn-row" href="${goHref(m)}" target="_blank" rel="nofollow sponsored noopener noreferrer">${m.aff.ctaLabel}</a></td>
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
      syncUrlState();
    });
  });

  if (copyLinkBtn) {
    copyLinkBtn.addEventListener("click", () => {
      syncUrlState();
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(window.location.href).then(() => {
          copyLinkBtn.textContent = "Copied";
          copyLinkBtn.classList.add("copy-feedback");
          setTimeout(() => {
            copyLinkBtn.textContent = "Copy Link";
            copyLinkBtn.classList.remove("copy-feedback");
          }, 1800);
        }).catch(() => {});
      }
    });
  }

  if (copyMdBtn) {
    copyMdBtn.addEventListener("click", () => {
      syncUrlState();
      const rows = latestMatches.slice(0, 5).map(
        (m) => `| ${m.provider.name} | ${m.plan.name} | $${m.baseCost.toFixed(0)}/mo | ${m.txFee > 0 ? `+$${m.txFee.toFixed(0)}` : "0%"} | $${m.totalCost.toFixed(0)}/mo |`
      );
      const md = [
        `### CreatorStackCost (${Number(subsInput.value).toLocaleString()} subs, $${Number(salesInput.value).toLocaleString()}/mo sales, ${coursesInput.value} courses, ${billingSelect.value})`,
        `| Platform | Plan | Base | Sales Fee | All-In |`,
        `| :--- | :--- | ---: | ---: | ---: |`,
        ...rows,
        ``,
        `Compare live: ${window.location.href}`,
      ].join("\n");
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(md).then(() => {
          copyMdBtn.textContent = "Copied MD";
          copyMdBtn.classList.add("copy-feedback");
          setTimeout(() => {
            copyMdBtn.textContent = "Copy MD";
            copyMdBtn.classList.remove("copy-feedback");
          }, 1800);
        }).catch(() => {});
      }
    });
  }

  if (resetBtn) {
    resetBtn.addEventListener("click", () => {
      billingSelect.value = "monthly";
      billingButtons.forEach((b) => b.classList.toggle("active", b.getAttribute("data-billing-val") === "monthly"));
      applyTier("10000-subscribers");
      renderChips();
      renderResults();
      syncUrlState();
    });
  }

  if (subsNumInput) {
    subsNumInput.addEventListener("input", () => {
      const n = Math.max(250, Math.min(100000, Number(subsNumInput.value) || 10000));
      subsInput.value = String(n);
      activeSlug = "";
      renderChips();
      renderResults();
      syncUrlState();
    });
  }

  [subsInput, salesInput, coursesInput, catSelect, billingSelect].forEach((el) => {
    el.addEventListener("input", () => {
      activeSlug = "";
      renderChips();
      renderResults();
      syncUrlState();
    });
    el.addEventListener("change", () => {
      renderResults();
      syncUrlState();
    });
  });

  if (!applyUrlParams()) {
    applyTier(activeSlug);
  }
  renderChips();
  renderResults();
})();
