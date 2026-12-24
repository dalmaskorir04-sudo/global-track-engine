let fxData = null;
let catalogData = null;
let activeTab = "fx";
let selectedCurrency = "KES";
let searchQuery = "";

async function init() {
  const [fxRes, catRes] = await Promise.all([
    fetch("fx_rates.json"),
    fetch("engine_catalog.json")
  ]);
  fxData = await fxRes.json();
  catalogData = await catRes.json();

  document.getElementById("lastUpdated").textContent =
    `Live rates synced: ${new Date(fxData.updated_at).toUTCString()}`;

  const select = document.getElementById("displayCurrency");
  Object.keys(fxData.rates).forEach(code => {
    const opt = document.createElement("option");
    opt.value = code;
    opt.textContent = code;
    if (code === selectedCurrency) opt.selected = true;
    select.appendChild(opt);
  });

  select.addEventListener("change", e => {
    selectedCurrency = e.target.value;
    renderTab();
  });

  document.querySelectorAll(".tab").forEach(btn => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      activeTab = btn.dataset.tab;
      searchQuery = "";
      renderTab();
    });
  });

  renderTab();
}

function fmt(usdAmount) {
  const rate = fxData.rates[selectedCurrency] || 1;
  const val = usdAmount * rate;
  const zeroDec = ["NGN", "KES", "UGX", "TZS", "RWF", "IDR", "JPY", "PKR", "BDT"].includes(selectedCurrency);
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: selectedCurrency,
    maximumFractionDigits: zeroDec ? 0 : 2
  }).format(val);
}

function renderTab() {
  const box = document.getElementById("engineWorkspace");

  if (activeTab === "fx") {
    box.innerHTML = `
      <div class="calc-bar">
        <div class="field">
          <label>Amount to Send (USD)</label>
          <input type="number" id="sendUsd" value="500" min="1" />
        </div>
      </div>
      <div id="fxResults"></div>
    `;
    const input = document.getElementById("sendUsd");
    const updateFx = () => {
      const usd = parseFloat(input.value) || 0;
      const rows = fxData.providers.map(p => {
        const fixed = p.fixed_fee_usd || 0;
        const pctFee = usd * (p.fee_percent / 100);
        const netUsd = Math.max(0, usd - fixed - pctFee);
        const effectiveRate = (fxData.rates[selectedCurrency] || 1) * (1 - p.fx_markup_percent / 100);
        const received = netUsd * effectiveRate;
        return `<tr>
          <td><strong>${p.name}</strong><br><small style="color:var(--muted)">${p.best_for || ""}</small></td>
          <td>$${fixed.toFixed(2)} + ${p.fee_percent}% + ${p.fx_markup_percent}% FX</td>
          <td><span class="badge">${p.speed}</span></td>
          <td><strong>${received.toLocaleString(undefined, { maximumFractionDigits: 2 })} ${selectedCurrency}</strong></td>
          <td><a class="btn" href="${p.url}" target="_blank" rel="nofollow sponsored">Compare Live →</a></td>
        </tr>`;
      }).join("");
      document.getElementById("fxResults").innerHTML = `
        <table>
          <thead><tr><th>Provider</th><th>Fee + FX Markup</th><th>Speed</th><th>Recipient Gets</th><th>Action</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>`;
    };
    input.addEventListener("input", updateFx);
    updateFx();
  }

  if (activeTab === "duty") {
    box.innerHTML = `
      <div class="calc-bar">
        <div class="field">
          <label>Item + Shipping Value (USD)</label>
          <input type="number" id="itemUsd" value="650" min="1" />
        </div>
        <div class="field">
          <label>Filter Country or Category</label>
          <input type="text" id="filterInput" placeholder="e.g. Kenya, Laptops, UK..." value="${searchQuery}" />
        </div>
      </div>
      <div id="dutyResults"></div>
    `;
    const input = document.getElementById("itemUsd");
    const filter = document.getElementById("filterInput");
    const updateDuty = () => {
      const usd = parseFloat(input.value) || 0;
      const q = filter.value.toLowerCase();
      const filtered = catalogData.import_duty.filter(r =>
        r.country.toLowerCase().includes(q) || r.category.toLowerCase().includes(q)
      );
      const rows = filtered.map(r => {
        const duty = usd * (r.duty_pct / 100);
        const extras = usd * (r.extra_fees_pct / 100);
        const vat = (usd + duty + extras) * (r.vat_pct / 100);
        const totalUsd = usd + duty + extras + vat;
        return `<tr>
          <td><strong>${r.country}</strong><br><small style="color:var(--muted)">${r.category}</small></td>
          <td>${r.duty_pct}% Duty + ${r.vat_pct}% VAT</td>
          <td><strong>${fmt(totalUsd)}</strong></td>
          <td><a class="btn" href="${r.partner_url}" target="_blank" rel="nofollow sponsored">Ship Forwarder →</a></td>
        </tr>`;
      }).join("");
      document.getElementById("dutyResults").innerHTML = `
        <table>
          <thead><tr><th>Destination & Category</th><th>Tax Rules</th><th>Est. Landed Cost</th><th>Action</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>`;
    };
    input.addEventListener("input", updateDuty);
    filter.addEventListener("input", updateDuty);
    updateDuty();
  }

  if (activeTab === "tech") {
    box.innerHTML = `
      <div class="calc-bar">
        <div class="field">
          <label>Search Gear or Category</label>
          <input type="text" id="filterInput" placeholder="e.g. MacBook, Sony, Cameras..." value="${searchQuery}" />
        </div>
      </div>
      <div id="techResults"></div>
    `;
    const filter = document.getElementById("filterInput");
    const updateTech = () => {
      const q = filter.value.toLowerCase();
      const rows = catalogData.tech_resale
        .filter(t => t.item.toLowerCase().includes(q) || t.category.toLowerCase().includes(q))
        .map(t => `<tr>
          <td><strong>${t.item}</strong><br><small style="color:var(--muted)">${t.category}</small></td>
          <td>${fmt(t.avg_sold_usd)}</td>
          <td><span class="badge">${fmt(t.good_buy_usd)}</span></td>
          <td>${t.trend}</td>
          <td><a class="btn" href="${t.url}" target="_blank" rel="nofollow sponsored">Check eBay →</a></td>
        </tr>`).join("");
      document.getElementById("techResults").innerHTML = `
        <table>
          <thead><tr><th>Gear / Model</th><th>Avg Resale</th><th>Target Buy</th><th>30d Trend</th><th>Live Listings</th></tr></thead>
          <tbody>${rows}</tbody>
        </table>`;
    };
    filter.addEventListener("input", updateTech);
    updateTech();
  }

  if (activeTab === "nomad") {
    const rows = catalogData.nomad_esim.map(n => `<tr>
      <td><strong>${n.city}</strong></td>
      <td>${fmt(n.monthly_usd)}/mo</td>
      <td>${n.visa_days}</td>
      <td>${fmt(n.esim_10gb_usd)}</td>
      <td><a class="btn" href="${n.url}" target="_blank" rel="nofollow sponsored">Get eSIM →</a></td>
    </tr>`).join("");
    box.innerHTML = `
      <table>
        <thead><tr><th>Hub City</th><th>Monthly Budget</th><th>Visa Stay</th><th>10GB eSIM</th><th>Action</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>`;
  }

  if (activeTab === "ai") {
    const rows = catalogData.ai_models.map(m => `<tr>
      <td><strong>${m.model}</strong><br><small style="color:var(--muted)">${m.provider}</small></td>
      <td>${fmt(m.input_1m_usd)}</td>
      <td>${fmt(m.output_1m_usd)}</td>
      <td><span class="badge">${m.context}</span></td>
      <td><a class="btn" href="${m.url}" target="_blank" rel="nofollow">Docs →</a></td>
    </tr>`).join("");
    box.innerHTML = `
      <table>
        <thead><tr><th>AI Model</th><th>Input / 1M</th><th>Output / 1M</th><th>Context</th><th>Provider</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>`;
  }
}

init();
