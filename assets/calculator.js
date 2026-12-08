(function () {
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
      btn.innerHTML = `${isActive ? '<span class="chip-check">✓</span>' : ""}<span>${t.shortLabel}</span>`;
      btn.addEventListener("click", () => {
        applyTier(t.slug);
        renderChips();
        renderResults();
      });
      chipContainer.appendChild(btn);
    });
  }

  function renderVerdictCard(labelClass, labelText, match, featured) {
    if (!match) return "";
    const btnClass = featured ? "cta-btn cta-full" : "cta-btn cta-full cta-emerald";
    const feeNote = match.txFee > 0 ? `incl. $${match.txFee.toFixed(0)} tx fee` : "0% platform sales fee";
    return `
      <div class="verdict-card${featured ? " featured" : ""}">
        <div>
          <span class="verdict-label ${labelClass}">${labelText}</span>
          <div class="verdict-top" style="margin-top:10px;">
            <div class="prov-cell">
              <span class="prov-badge" style="background:${match.provider.accent}">${match.provider.badge}</span>
              <div>
                <strong>${match.provider.name}</strong>
                <div style="font-size:0.78rem;color:var(--muted)">${match.plan.name}</div>
              </div>
            </div>
            <div class="verdict-price">$${match.totalCost.toFixed(0)}<span>/mo</span></div>
          </div>
          <div class="verdict-specs" style="margin-top:10px;">
            Base $${match.baseCost.toFixed(0)}/mo &middot; ${feeNote} &middot; ${match.provider.category}
          </div>
          <div class="verdict-perk" style="margin-top:6px;">${match.provider.perk}</div>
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
          <strong>${subs.toLocaleString()} Subscribers</strong>${sales > 0 ? ` + $${sales.toLocaleString()}/mo sales` : ""}${courses > 0 ? ` + ${courses} courses` : ""}<br />
          <span style="font-size:0.84rem;color:var(--muted);">Switching from ${highest.provider.name} ($${highest.totalCost.toFixed(0)}/mo) to ${lowest.provider.name} ($${lowest.totalCost.toFixed(0)}/mo)</span>
        </div>
        <div class="savings-amount">Save ~$${annualSavings.toLocaleString()}/year</div>
      `;
    } else {
      savingsEl.innerHTML = `
        <div>
          <strong>${subs.toLocaleString()} Subscribers</strong> &rarr; All-in monthly cost including commerce fees
        </div>
        <div style="font-size:0.88rem;color:#6ee7b7;"><strong>${matches.length}</strong> qualifying platforms ranked</div>
      `;
    }

    if (matches.length > 0) {
      const cheapest = matches[0];
      const allInOne = matches.find((m) => m.provider.id === "systeme-io") || matches.find((m) => m.provider.category === "All-in-One");
      const newsletter = matches.find((m) => m.provider.id === "beehiiv") || matches.find((m) => m.provider.id === "kit");

      const seen = new Set();
      const picks = [];
      const addPick = (cls, lbl, m, feat) => {
        if (!m || seen.has(m.provider.id)) return;
        seen.add(m.provider.id);
        picks.push(renderVerdictCard(cls, lbl, m, feat));
      };
      addPick("v-cheapest", "Lowest All-In Cost", cheapest, false);
      addPick("v-beginner", "Best 0%-Fee All-in-One", allInOne, true);
      addPick("v-paas", "Best Newsletter Growth", newsletter, false);
      verdictEl.innerHTML = picks.join("");
    } else {
      verdictEl.innerHTML = "";
    }

    if (matches.length === 0) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;color:var(--muted);padding:26px;">No single platform matches those filters. Try setting Courses to 0 or Category to All.</td></tr>`;
      return;
    }

    tbody.innerHTML = matches
      .map((m, idx) => {
        const badge =
          idx === 0
            ? `<span class="tag tag-best">Lowest All-In</span>`
            : m.provider.id === "systeme-io"
            ? `<span class="tag tag-easy">0% Fee All-in-One</span>`
            : m.provider.id === "beehiiv"
            ? `<span class="tag tag-paas">Ad Network</span>`
            : "";
        const feeText = m.txFee > 0 ? `+$${m.txFee.toFixed(0)} (${(m.provider.txFeePct * 100).toFixed(1)}%)` : "0%";
        return `
          <tr>
            <td>
              <div class="prov-cell">
                <span class="prov-badge" style="background:${m.provider.accent}">${m.provider.badge}</span>
                <div>
                  <strong>${m.provider.name}</strong>${badge}
                  <div style="font-size:0.78rem;color:var(--muted)">${m.provider.perk}</div>
                </div>
              </div>
            </td>
            <td class="mono">${m.plan.name}</td>
            <td class="mono">${m.plan.maxSubs >= 200000 ? "Unlimited" : m.plan.maxSubs.toLocaleString()}</td>
            <td class="mono">$${m.baseCost.toFixed(0)}/mo</td>
            <td class="mono">${feeText}</td>
            <td class="price">$${m.totalCost.toFixed(0)}/mo</td>
            <td><a class="cta-btn" href="${m.aff.url}" target="_blank" rel="nofollow sponsored noopener noreferrer">${m.aff.ctaLabel}</a></td>
          </tr>
        `;
      })
      .join("");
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
