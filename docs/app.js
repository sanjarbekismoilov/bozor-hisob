(function () {
  "use strict";

  const Core = window.BozorHisobCore;
  const STORAGE_KEY = "bozor_hisob_state_v1";

  const I18N = {
    uz: {
      subtitle: "Kunlik qoldiq va bezzaud (nolga chiqish) hisobi",
      setupBtn: "Partiya",
      invested: "Xarajat (so'm)",
      revenue: "Tushum (so'm)",
      netProfit: "Foyda / Kamomad",
      spoilageLoss: "Chirish zarari",
      voiceTitle: "Ovozli kiritish (O'zbekcha)",
      voiceHint: "Masalan: «1.5 kilo uzum 45 mingga sotdim» yoki «2 kilo uzum chiridi»",
      phrasePlaceholder: "Ovoz bilan ayting yoki iborani yozing...",
      parseBtn: "Tahlil qilish",
      micStart: "Gapirish (O'zbekcha uz-UZ)",
      micStop: "Tinglanmoqda... To'xtatish",
      micUnsupported: "Brauzerda uz-UZ ovozli kiritish mavjud emas. Iborani yozing yoki qo'lda kiriting.",
      micReady: "Mikrofon tayyor (Chrome uz-UZ). Bir bosishda gapiring.",
      micListening: "Eshitilmoqda... O'zbek tilida aniq ayting.",
      confirmTitle: "Tasdiqlash (1 bosishda saqlash)",
      rawLabel: "Eshitilgan matn:",
      actionLabel: "Amal",
      productLabel: "Mahsulot",
      qtyLabel: "Vazn (kg)",
      amountLabel: "Summa (so'm)",
      confirmBtn: "Tasdiqlash va saqlash",
      cancelBtn: "Bekor qilish",
      actionSale: "Sotuv",
      actionSpoilage: "Chirish / isrof",
      actionRestock: "Kirim / partiya",
      actionInvalid: "Aniqlanmadi",
      productsTitle: "Mahsulotlar va nolga chiqish narxi",
      remaining: "Qoldiq",
      sold: "Sotildi",
      spoiled: "Chiridi",
      statusProfitable: "Foyda (xarajat qoplandi)",
      statusSafe: "Xarajat qoplanmoqda",
      statusWarning: "Xavf: bozor narxidan yuqori",
      profitableMsg: "Xarajat to'liq qoplandi! Qolgan {kg} kg mahsulot sof foyda — kun oxirida arzonroq sotish mumkin.",
      safeMsg: "Nolga chiqish uchun qolgan {kg} kg ni kamida {price} so'm/kg dan sotish kerak (kamomad: {deficit} so'm).",
      warningMsg: "Diqqat! Nolga chiqish narxi ({price} so'm/kg) bozor chegarasidan ({ceiling} so'm/kg) oshib ketdi.",
      unrecoverableMsg: "Qoldiq 0 kg, lekin {deficit} so'm kamomad qoldi.",
      naiveNote: "Chirish hisobga olinmasa: {naive} so'm/kg ko'rinardi (+{gap} so'm/kg farq).",
      tabManual: "Qo'lda kiritish",
      tabSetup: "Ertalabki partiya (3–5 tovar)",
      tabLedger: "Tarix va eksport",
      manualSave: "Qo'lda saqlash",
      setupNote: "Bugun sotiladigan 3–5 mahsulotni tanlang, vazn va xarid narxini kiriting.",
      setupColProd: "Tovar",
      setupColKg: "Kg",
      setupColBuy: "Xarid (so'm/kg)",
      setupColCeil: "Maks. narx",
      applySetup: "Partiyani yangilash",
      exportCsv: "CSV yuklash",
      exportJson: "JSON yuklash",
      undoBtn: "Oxirgisini bekor qilish",
      resetDayBtn: "Kunni yangidan boshlash",
      colTime: "Vaqt",
      colAction: "Amal",
      colProd: "Mahsulot",
      colQty: "Kg",
      colAmount: "So'm",
      colSource: "Manba / ibora",
      emptyLedger: "Hali yozuv yo'q. Ovozli yoki qo'lda birinchi amalni kiriting.",
      toastSaved: "Yozuv saqlandi!",
      toastStockErr: "Xatolik: kiritilgan vazn qoldiqdan katta.",
      toastMissingErr: "Iltimos, barcha kerakli maydonlarni to'ldiring.",
      toastUndone: "Oxirgi yozuv bekor qilindi.",
      toastSetupSaved: "Ertalabki partiya yangilandi.",
      switchLabel: "maks. chirish chegarasi",
      footerTests: "Brauzer testlarini ochish (tests.html)"
    },
    en: {
      subtitle: "Daily Perishable Stock & Live Break-Even Tracker",
      setupBtn: "Batches",
      invested: "Batch Cost (UZS)",
      revenue: "Revenue (UZS)",
      netProfit: "Net Profit / Deficit",
      spoilageLoss: "Spoilage Loss",
      voiceTitle: "Uzbek Voice Input",
      voiceHint: "Example: \"1.5 kilo uzum 45 mingga sotdim\" or \"2 kilo uzum chiridi\"",
      phrasePlaceholder: "Speak in Uzbek or type a market phrase...",
      parseBtn: "Parse",
      micStart: "Speak Uzbek (uz-UZ)",
      micStop: "Listening... Tap to stop",
      micUnsupported: "Browser uz-UZ speech recognition unavailable here. Type an Uzbek phrase or use Manual Entry.",
      micReady: "Microphone ready (Chrome uz-UZ). Tap the button and speak.",
      micListening: "Listening... Speak your Uzbek transaction phrase.",
      confirmTitle: "One-Tap Confirmation",
      rawLabel: "Recognized phrase:",
      actionLabel: "Action",
      productLabel: "Product",
      qtyLabel: "Weight (kg)",
      amountLabel: "Total (UZS)",
      confirmBtn: "Confirm & Save",
      cancelBtn: "Cancel",
      actionSale: "Sale",
      actionSpoilage: "Spoilage",
      actionRestock: "Restock",
      actionInvalid: "Unrecognized",
      productsTitle: "Active Products & Live Break-Even Price",
      remaining: "Left",
      sold: "Sold",
      spoiled: "Spoiled",
      statusProfitable: "Profitable",
      statusSafe: "Recovering Cost",
      statusWarning: "Risk: Above Ceiling",
      profitableMsg: "Batch cost recovered! Remaining {kg} kg is pure profit and safe to discount at closing.",
      safeMsg: "Sell remaining {kg} kg at >= {price} UZS/kg to break even (deficit: {deficit} UZS).",
      warningMsg: "Warning: Required break-even price ({price} UZS/kg) exceeds market ceiling ({ceiling} UZS/kg).",
      unrecoverableMsg: "0 kg remaining with {deficit} UZS unrecovered deficit.",
      naiveNote: "Ignoring spoilage would falsely show {naive} UZS/kg (+{gap} UZS/kg hidden gap).",
      tabManual: "Manual Entry",
      tabSetup: "Morning Batch Setup (3–5 items)",
      tabLedger: "Audit Log & Export",
      manualSave: "Save Entry",
      setupNote: "Select 3 to 5 perishable products for today and set morning weight, purchase price, and market ceiling.",
      setupColProd: "Product",
      setupColKg: "Kg",
      setupColBuy: "Buy (UZS/kg)",
      setupColCeil: "Ceiling",
      applySetup: "Save Morning Setup",
      exportCsv: "Export CSV",
      exportJson: "Export JSON",
      undoBtn: "Undo Last",
      resetDayBtn: "Reset Day",
      colTime: "Time",
      colAction: "Action",
      colProd: "Product",
      colQty: "Kg",
      colAmount: "UZS",
      colSource: "Source / Transcript",
      emptyLedger: "No entries yet. Speak an Uzbek phrase or use Manual Entry.",
      toastSaved: "Transaction saved!",
      toastStockErr: "Error: quantity exceeds remaining stock.",
      toastMissingErr: "Please fill all required fields.",
      toastUndone: "Last entry undone.",
      toastSetupSaved: "Morning batch setup updated.",
      switchLabel: "max spoilage limit",
      footerTests: "Open browser self-tests (tests.html)"
    }
  };

  const SAMPLE_PHRASES = [
    "1.5 kilo uzum 45 mingga sotdim",
    "2 kilo uzum chiridi",
    "500 gramm mayiz 28 mingga sotdim",
    "bir yarim kilo olma yigirma besh mingga berdim",
    "5 kilo uzum 100 mingga olib keldim"
  ];

  function createDefaultState() {
    const batches = {};
    Core.DEFAULT_CATALOG.forEach((p) => {
      batches[p.id] = {
        product_id: p.id,
        active: Boolean(p.default_active),
        initial_qty_kg: p.default_batch_kg,
        purchase_price_uzs: p.default_purchase_price_uzs,
        market_ceiling_uzs: p.default_market_ceiling_uzs,
        restocked_qty_kg: 0,
        restocked_cost_uzs: 0,
        sold_qty_kg: 0,
        revenue_uzs: 0,
        spoiled_qty_kg: 0
      };
    });
    return {
      lang: "uz",
      activeTab: "ledger",
      batches: batches,
      ledger: []
    };
  }

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return createDefaultState();
      const parsed = JSON.parse(raw);
      if (!parsed || !parsed.batches) return createDefaultState();
      return parsed;
    } catch (_err) {
      return createDefaultState();
    }
  }

  let state = loadState();
  let pendingRawText = "";
  let recognition = null;
  let isListening = false;

  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (_err) {
      // Ignore storage quota issues in private browsing
    }
  }

  function t(key) {
    return (I18N[state.lang] && I18N[state.lang][key]) || I18N.en[key] || key;
  }

  function fmtNum(n) {
    if (n === null || n === undefined || Number.isNaN(n)) return "—";
    return Math.round(n).toLocaleString("en-US").replace(/,/g, " ");
  }

  function fmtKg(n) {
    return Number(n).toFixed(2).replace(/\.00$/, "").replace(/(\.\d)0$/, "$1");
  }

  function productLabel(pid) {
    const item = Core.DEFAULT_CATALOG.find((p) => p.id === pid);
    if (!item) return pid || "—";
    return state.lang === "uz" ? item.name_uz : `${item.name_en} (${item.name_uz})`;
  }

  function actionLabel(act) {
    if (act === "sale") return t("actionSale");
    if (act === "spoilage") return t("actionSpoilage");
    if (act === "restock") return t("actionRestock");
    return t("actionInvalid");
  }

  function showToast(msg) {
    const el = document.getElementById("toast");
    el.textContent = msg;
    el.classList.remove("hidden");
    clearTimeout(showToast._timer);
    showToast._timer = setTimeout(() => el.classList.add("hidden"), 2500);
  }

  function recomputeBatchesFromLedger() {
    Object.keys(state.batches).forEach((pid) => {
      const b = state.batches[pid];
      b.restocked_qty_kg = 0;
      b.restocked_cost_uzs = 0;
      b.sold_qty_kg = 0;
      b.revenue_uzs = 0;
      b.spoiled_qty_kg = 0;
    });
    state.ledger.forEach((entry) => {
      const b = state.batches[entry.product];
      if (!b) return;
      b.active = true;
      if (entry.action === "sale") {
        b.sold_qty_kg = Math.round((b.sold_qty_kg + entry.qty_kg) * 10000) / 10000;
        b.revenue_uzs = Math.round((b.revenue_uzs + entry.amount_uzs) * 100) / 100;
      } else if (entry.action === "spoilage") {
        b.spoiled_qty_kg = Math.round((b.spoiled_qty_kg + entry.qty_kg) * 10000) / 10000;
      } else if (entry.action === "restock") {
        b.restocked_qty_kg = Math.round((b.restocked_qty_kg + entry.qty_kg) * 10000) / 10000;
        b.restocked_cost_uzs = Math.round((b.restocked_cost_uzs + entry.amount_uzs) * 100) / 100;
      }
    });
  }

  function addLedgerTransaction(action, product, qtyKg, amountUzs, sourceText) {
    if (!product || !qtyKg || qtyKg <= 0 || !["sale", "spoilage", "restock"].includes(action)) {
      showToast(t("toastMissingErr"));
      return false;
    }
    if ((action === "sale" || action === "restock") && (!amountUzs || amountUzs <= 0)) {
      showToast(t("toastMissingErr"));
      return false;
    }

    const batch = state.batches[product];
    if (!batch) return false;
    batch.active = true;
    const metrics = Core.computeBatchMetrics(batch);
    if ((action === "sale" || action === "spoilage") && qtyKg > metrics.remaining_qty_kg + 1e-6) {
      showToast(t("toastStockErr"));
      return false;
    }

    const now = new Date();
    const hh = String(now.getHours()).padStart(2, "0");
    const mm = String(now.getMinutes()).padStart(2, "0");
    const ss = String(now.getSeconds()).padStart(2, "0");

    state.ledger.push({
      id: Date.now(),
      time: `${hh}:${mm}:${ss}`,
      action: action,
      product: product,
      qty_kg: Math.round(qtyKg * 10000) / 10000,
      amount_uzs: action === "spoilage" ? 0 : Math.round(amountUzs),
      source_text: sourceText || "Manual"
    });

    recomputeBatchesFromLedger();
    saveState();
    renderAll();
    showToast(t("toastSaved"));
    return true;
  }

  function openConfirmationCard(parsed) {
    pendingRawText = parsed.raw_text;
    const card = document.getElementById("confirmCard");
    card.classList.remove("hidden");

    document.getElementById("confirmRawText").textContent = parsed.raw_text;
    const badge = document.getElementById("confirmBadge");
    badge.className = `badge badge-${parsed.action}`;
    badge.textContent = actionLabel(parsed.action);

    document.getElementById("confirmAction").value =
      parsed.action === "invalid" ? "sale" : parsed.action;
    document.getElementById("confirmProduct").value = parsed.product || "uzum";
    document.getElementById("confirmQty").value = parsed.qty_kg !== null ? parsed.qty_kg : "";
    document.getElementById("confirmAmount").value =
      parsed.action === "spoilage" ? 0 : (parsed.amount_uzs || "");
    toggleAmountField("confirmAction", "confirmAmountWrap");
  }

  function toggleAmountField(selectId, wrapId) {
    const act = document.getElementById(selectId).value;
    const wrap = document.getElementById(wrapId);
    if (act === "spoilage") {
      wrap.classList.add("hidden");
    } else {
      wrap.classList.remove("hidden");
    }
  }

  function handleParseInput(rawText) {
    const text = (rawText || "").trim();
    if (!text) return;
    document.getElementById("phraseInput").value = text;
    const parsed = Core.parseUzbekUtterance(text, Core.DEFAULT_CATALOG);
    openConfirmationCard(parsed);
  }

  function renderSummary() {
    let totalCost = 0;
    let totalRev = 0;
    let totalSpoilLoss = 0;

    Object.values(state.batches).forEach((b) => {
      if (!b.active) return;
      const m = Core.computeBatchMetrics(b);
      totalCost += m.total_cost_uzs;
      totalRev += m.revenue_uzs;
      totalSpoilLoss += m.spoilage_loss_uzs;
    });

    const net = totalRev - totalCost;
    document.getElementById("sumCost").textContent = fmtNum(totalCost);
    document.getElementById("sumRev").textContent = fmtNum(totalRev);
    const netEl = document.getElementById("sumNet");
    netEl.textContent = (net > 0 ? "+" : "") + fmtNum(net);
    netEl.className = "metric-value " + (net >= 0 ? "positive" : "negative");
    document.getElementById("sumSpoil").textContent = fmtNum(totalSpoilLoss);
  }

  function renderProducts() {
    const grid = document.getElementById("productsGrid");
    grid.innerHTML = "";

    Core.DEFAULT_CATALOG.forEach((item) => {
      const b = state.batches[item.id];
      if (!b || !b.active) return;
      const m = Core.computeBatchMetrics(b);

      const statusText =
        m.status === "profitable"
          ? t("statusProfitable")
          : m.status === "warning_above_ceiling"
            ? t("statusWarning")
            : t("statusSafe");

      let guidance = "";
      if (m.status === "profitable") {
        guidance = t("profitableMsg").replace("{kg}", fmtKg(m.remaining_qty_kg));
      } else if (m.min_breakeven_price_uzs === null) {
        guidance = t("unrecoverableMsg").replace("{deficit}", fmtNum(m.deficit_uzs));
      } else if (m.status === "warning_above_ceiling") {
        guidance = t("warningMsg")
          .replace("{price}", fmtNum(m.min_breakeven_price_uzs))
          .replace("{ceiling}", fmtNum(b.market_ceiling_uzs));
      } else {
        guidance = t("safeMsg")
          .replace("{kg}", fmtKg(m.remaining_qty_kg))
          .replace("{price}", fmtNum(m.min_breakeven_price_uzs))
          .replace("{deficit}", fmtNum(m.deficit_uzs));
      }

      let naiveHtml = "";
      if (m.spoiled_qty_kg > 0 && m.deficit_uzs > 0 && m.min_breakeven_price_uzs !== null && m.naive_breakeven_price_uzs !== null) {
        const gap = m.min_breakeven_price_uzs - m.naive_breakeven_price_uzs;
        if (gap > 0) {
          naiveHtml = `<div class="naive-compare">${t("naiveNote")
            .replace("{naive}", fmtNum(m.naive_breakeven_price_uzs))
            .replace("{gap}", fmtNum(gap))}</div>`;
        }
      }

      const headlineValue =
        m.status === "profitable"
          ? `+${fmtNum(m.net_profit_uzs)} UZS`
          : m.min_breakeven_price_uzs !== null
            ? `${fmtNum(m.min_breakeven_price_uzs)} UZS/kg`
            : `-${fmtNum(m.deficit_uzs)} UZS`;

      const card = document.createElement("article");
      card.className = `product-card status-${m.status}`;
      card.dataset.productId = item.id;
      card.innerHTML = `
        <div class="prod-head">
          <div>
            <div class="prod-name">${productLabel(item.id)}</div>
            <div class="prod-sub">${fmtKg(m.total_stocked_kg)} kg × ${fmtNum(b.purchase_price_uzs)} UZS · ${t("switchLabel")}: ${m.switch_point_pct}%</div>
          </div>
          <span class="status-pill ${m.status}">${statusText}</span>
        </div>
        <div class="prod-stats">
          <div class="stat-item"><span>${t("remaining")}</span><strong>${fmtKg(m.remaining_qty_kg)} kg</strong></div>
          <div class="stat-item"><span>${t("sold")}</span><strong>${fmtKg(m.sold_qty_kg)} kg</strong></div>
          <div class="stat-item"><span>${t("spoiled")}</span><strong>${fmtKg(m.spoiled_qty_kg)} kg</strong></div>
        </div>
        <div class="progress-track"><div class="progress-fill" style="width:${m.recovery_pct}%"></div></div>
        <div class="breakeven-box ${m.status}">
          <strong>${headlineValue}</strong>
          <div>${guidance}</div>
          ${naiveHtml}
        </div>
      `;
      grid.appendChild(card);
    });
  }

  function renderSetupForm() {
    const container = document.getElementById("setupRows");
    container.innerHTML = `
      <div class="setup-row header">
        <span></span>
        <span>${t("setupColProd")}</span>
        <span>${t("setupColKg")}</span>
        <span>${t("setupColBuy")}</span>
        <span>${t("setupColCeil")}</span>
      </div>
    `;
    Core.DEFAULT_CATALOG.forEach((item) => {
      const b = state.batches[item.id];
      const row = document.createElement("div");
      row.className = "setup-row";
      row.innerHTML = `
        <input type="checkbox" id="chk_${item.id}" ${b.active ? "checked" : ""}>
        <label for="chk_${item.id}"><strong>${productLabel(item.id)}</strong></label>
        <input type="number" step="0.5" min="1" id="kg_${item.id}" value="${b.initial_qty_kg}">
        <input type="number" step="1000" min="1000" id="buy_${item.id}" value="${b.purchase_price_uzs}">
        <input type="number" step="1000" min="1000" id="ceil_${item.id}" value="${b.market_ceiling_uzs}">
      `;
      container.appendChild(row);
    });
  }

  function renderProductSelects() {
    ["confirmProduct", "manualProduct"].forEach((id) => {
      const sel = document.getElementById(id);
      const prev = sel.value;
      sel.innerHTML = "";
      Core.DEFAULT_CATALOG.forEach((item) => {
        const opt = document.createElement("option");
        opt.value = item.id;
        opt.textContent = productLabel(item.id);
        sel.appendChild(opt);
      });
      if (prev) sel.value = prev;
    });
  }

  function renderLedger() {
    const tbody = document.getElementById("ledgerBody");
    tbody.innerHTML = "";
    if (!state.ledger.length) {
      tbody.innerHTML = `<tr><td colspan="6" class="small-note">${t("emptyLedger")}</td></tr>`;
      return;
    }
    state.ledger
      .slice()
      .reverse()
      .forEach((row) => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td>${row.time}</td>
          <td><span class="badge badge-${row.action}">${actionLabel(row.action)}</span></td>
          <td>${productLabel(row.product)}</td>
          <td>${fmtKg(row.qty_kg)}</td>
          <td>${row.amount_uzs ? fmtNum(row.amount_uzs) : "—"}</td>
          <td>${row.source_text}</td>
        `;
        tbody.appendChild(tr);
      });
  }

  function renderSampleChips() {
    const wrap = document.getElementById("sampleChips");
    wrap.innerHTML = "";
    SAMPLE_PHRASES.forEach((phrase) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "chip";
      btn.textContent = phrase;
      btn.addEventListener("click", () => handleParseInput(phrase));
      wrap.appendChild(btn);
    });
  }

  function applyTranslations() {
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.getAttribute("data-i18n"));
    });
    document.getElementById("phraseInput").placeholder = t("phrasePlaceholder");
    document.getElementById("btnLangUz").classList.toggle("active", state.lang === "uz");
    document.getElementById("btnLangEn").classList.toggle("active", state.lang === "en");

    const micLabel = document.getElementById("micFabLabel");
    micLabel.textContent = isListening ? t("micStop") : t("micStart");

    const statusEl = document.getElementById("voiceStatus");
    if (!isListening) {
      const hasSpeech = Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);
      statusEl.textContent = hasSpeech ? t("micReady") : t("micUnsupported");
      statusEl.className = "voice-status";
    }
  }

  function switchTab(tabName) {
    state.activeTab = tabName;
    ["manual", "setup", "ledger"].forEach((name) => {
      document.getElementById(`panel_${name}`).classList.toggle("hidden", name !== tabName);
      document.getElementById(`tab_${name}`).classList.toggle("active", name === tabName);
    });
    saveState();
  }

  function renderAll() {
    applyTranslations();
    renderProductSelects();
    renderSummary();
    renderProducts();
    renderSetupForm();
    renderLedger();
    switchTab(state.activeTab || "ledger");
  }

  function exportCsv() {
    const header = ["time", "action", "product", "qty_kg", "amount_uzs", "source_text"];
    const lines = [header.join(",")];
    state.ledger.forEach((r) => {
      const esc = `"${String(r.source_text || "").replace(/"/g, '""')}"`;
      lines.push([r.time, r.action, r.product, r.qty_kg, r.amount_uzs, esc].join(","));
    });
    downloadFile("bozor_hisob_daily_ledger.csv", lines.join("\n"), "text/csv;charset=utf-8");
  }

  function exportJson() {
    const summary = {};
    Object.keys(state.batches).forEach((pid) => {
      if (state.batches[pid].active) {
        summary[pid] = Core.computeBatchMetrics(state.batches[pid]);
      }
    });
    const payload = {
      exported_at: new Date().toISOString(),
      batches: state.batches,
      metrics: summary,
      ledger: state.ledger
    };
    downloadFile("bozor_hisob_daily_report.json", JSON.stringify(payload, null, 2), "application/json");
  }

  function downloadFile(filename, content, mime) {
    const blob = new Blob([content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  function setupSpeechRecognition() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) return;
    recognition = new SR();
    recognition.lang = "uz-UZ";
    recognition.interimResults = false;
    recognition.continuous = false;

    recognition.onstart = () => {
      isListening = true;
      document.getElementById("micFab").classList.add("listening");
      document.getElementById("micFabLabel").textContent = t("micStop");
      const st = document.getElementById("voiceStatus");
      st.textContent = t("micListening");
      st.className = "voice-status listening";
    };

    recognition.onresult = (event) => {
      let transcript = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        transcript += event.results[i][0].transcript;
      }
      handleParseInput(transcript);
    };

    recognition.onerror = () => {
      isListening = false;
      document.getElementById("micFab").classList.remove("listening");
      applyTranslations();
    };

    recognition.onend = () => {
      isListening = false;
      document.getElementById("micFab").classList.remove("listening");
      applyTranslations();
    };
  }

  function bindEvents() {
    document.getElementById("btnLangUz").addEventListener("click", () => {
      state.lang = "uz";
      saveState();
      renderAll();
    });
    document.getElementById("btnLangEn").addEventListener("click", () => {
      state.lang = "en";
      saveState();
      renderAll();
    });

    document.getElementById("btnOpenSetup").addEventListener("click", () => {
      switchTab("setup");
      document.getElementById("panel_setup").scrollIntoView({ behavior: "smooth" });
    });

    document.getElementById("btnParse").addEventListener("click", () => {
      handleParseInput(document.getElementById("phraseInput").value);
    });

    document.getElementById("phraseInput").addEventListener("keydown", (e) => {
      if (e.key === "Enter") {
        e.preventDefault();
        handleParseInput(e.target.value);
      }
    });

    document.getElementById("micFab").addEventListener("click", () => {
      if (!recognition) {
        showToast(t("micUnsupported"));
        document.getElementById("phraseInput").focus();
        return;
      }
      if (isListening) {
        recognition.stop();
      } else {
        recognition.start();
      }
    });

    document.getElementById("confirmAction").addEventListener("change", () =>
      toggleAmountField("confirmAction", "confirmAmountWrap")
    );
    document.getElementById("manualAction").addEventListener("change", () =>
      toggleAmountField("manualAction", "manualAmountWrap")
    );

    document.getElementById("btnConfirmSave").addEventListener("click", () => {
      const act = document.getElementById("confirmAction").value;
      const prod = document.getElementById("confirmProduct").value;
      const qty = parseFloat(document.getElementById("confirmQty").value);
      const amt = parseFloat(document.getElementById("confirmAmount").value || "0");
      if (addLedgerTransaction(act, prod, qty, amt, pendingRawText)) {
        document.getElementById("confirmCard").classList.add("hidden");
        document.getElementById("phraseInput").value = "";
      }
    });

    document.getElementById("btnConfirmCancel").addEventListener("click", () => {
      document.getElementById("confirmCard").classList.add("hidden");
    });

    document.getElementById("manualForm").addEventListener("submit", (e) => {
      e.preventDefault();
      const act = document.getElementById("manualAction").value;
      const prod = document.getElementById("manualProduct").value;
      const qty = parseFloat(document.getElementById("manualQty").value);
      const amt = parseFloat(document.getElementById("manualAmount").value || "0");
      if (addLedgerTransaction(act, prod, qty, amt, "Manual")) {
        document.getElementById("manualQty").value = "";
        document.getElementById("manualAmount").value = "";
      }
    });

    document.getElementById("btnApplySetup").addEventListener("click", () => {
      Core.DEFAULT_CATALOG.forEach((item) => {
        const b = state.batches[item.id];
        b.active = document.getElementById(`chk_${item.id}`).checked;
        b.initial_qty_kg = Math.max(0.5, parseFloat(document.getElementById(`kg_${item.id}`).value) || item.default_batch_kg);
        b.purchase_price_uzs = Math.max(1000, parseFloat(document.getElementById(`buy_${item.id}`).value) || item.default_purchase_price_uzs);
        b.market_ceiling_uzs = Math.max(1000, parseFloat(document.getElementById(`ceil_${item.id}`).value) || item.default_market_ceiling_uzs);
      });
      saveState();
      renderAll();
      showToast(t("toastSetupSaved"));
    });

    ["manual", "setup", "ledger"].forEach((name) => {
      document.getElementById(`tab_${name}`).addEventListener("click", () => switchTab(name));
    });

    document.getElementById("btnUndo").addEventListener("click", () => {
      if (!state.ledger.length) return;
      state.ledger.pop();
      recomputeBatchesFromLedger();
      saveState();
      renderAll();
      showToast(t("toastUndone"));
    });

    document.getElementById("btnResetDay").addEventListener("click", () => {
      state.ledger = [];
      recomputeBatchesFromLedger();
      saveState();
      renderAll();
    });

    document.getElementById("btnExportCsv").addEventListener("click", exportCsv);
    document.getElementById("btnExportJson").addEventListener("click", exportJson);
  }

  function init() {
    recomputeBatchesFromLedger();
    renderSampleChips();
    setupSpeechRecognition();
    bindEvents();
    renderAll();

    if ("serviceWorker" in navigator && window.location.protocol.startsWith("http")) {
      navigator.serviceWorker.register("./sw.js").catch(() => {});
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
