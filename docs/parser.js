/**
 * Bozor Hisob — Client-side deterministic Uzbek market utterance parser
 * and spoilage-adjusted break-even engine.
 *
 * Designed for 1-to-1 logic parity with src/bozor_hisob/uzbek_parser.py
 * and src/bozor_hisob/breakeven.py. Works both in the browser and in Node.js.
 */

(function (root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.BozorHisobCore = factory();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const DEFAULT_CATALOG = [
    {
      id: "uzum",
      name_uz: "Uzum",
      name_uz_cyr: "Узум",
      name_en: "Grapes",
      default_batch_kg: 20.0,
      default_purchase_price_uzs: 20000,
      default_market_ceiling_uzs: 30000,
      default_active: true,
      aliases: ["uzum", "uzumi", "uzumdan", "uzumni", "uzumga", "uzim", "ozum", "uzumm"]
    },
    {
      id: "mayiz",
      name_uz: "Mayiz",
      name_uz_cyr: "Майиз",
      name_en: "Raisins",
      default_batch_kg: 10.0,
      default_purchase_price_uzs: 42000,
      default_market_ceiling_uzs: 60000,
      default_active: true,
      aliases: ["mayiz", "mayizi", "mayizdan", "mayizni", "maiz", "mayis", "magiz", "mayez"]
    },
    {
      id: "olma",
      name_uz: "Olma",
      name_uz_cyr: "Олма",
      name_en: "Apples",
      default_batch_kg: 30.0,
      default_purchase_price_uzs: 12000,
      default_market_ceiling_uzs: 18000,
      default_active: true,
      aliases: ["olma", "olmasi", "olmadan", "olmani", "olmaa", "alma", "olmo"]
    },
    {
      id: "anor",
      name_uz: "Anor",
      name_uz_cyr: "Анор",
      name_en: "Pomegranates",
      default_batch_kg: 20.0,
      default_purchase_price_uzs: 18000,
      default_market_ceiling_uzs: 27000,
      default_active: false,
      aliases: ["anor", "anori", "anordan", "anorni", "anoor", "anar", "anorr"]
    },
    {
      id: "gilos",
      name_uz: "Gilos",
      name_uz_cyr: "Гилос",
      name_en: "Cherries",
      default_batch_kg: 15.0,
      default_purchase_price_uzs: 28000,
      default_market_ceiling_uzs: 42000,
      default_active: false,
      aliases: ["gilos", "gilosi", "gilosdan", "gilosni", "gelos", "giloos", "gilo"]
    }
  ];

  const CYRILLIC_TO_LATIN = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "yo",
    "ж": "j", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "x", "ц": "s", "ч": "ch", "ш": "sh", "ъ": "'", "ь": "",
    "э": "e", "ю": "yu", "я": "ya", "ў": "o'", "қ": "q", "ғ": "g'", "ҳ": "h"
  };

  const UNITS_MAP = {
    "bir": 1, "bitta": 1,
    "ikki": 2, "ikkita": 2,
    "uch": 3, "uchta": 3,
    "to'rt": 4, "tort": 4, "to'rtta": 4, "tortta": 4,
    "besh": 5, "beshta": 5,
    "olti": 6, "oltita": 6,
    "yetti": 7, "yettita": 7,
    "sakkiz": 8, "sakkizta": 8,
    "to'qqiz": 9, "toqqiz": 9, "toqiz": 9
  };

  const TENS_MAP = {
    "o'n": 10, "on": 10,
    "yigirma": 20,
    "o'ttiz": 30, "ottiz": 30,
    "qirq": 40,
    "ellik": 50,
    "oltmish": 60,
    "yetmish": 70,
    "sakson": 80,
    "to'qson": 90, "toqson": 90
  };

  const FRACTION_MAP = {
    "yarim": 0.5,
    "chorak": 0.25
  };

  const QUESTION_OR_CHATTER_CUES = [
    "qancha", "necha", "turadi", "salom", "yaxshimisiz", "rahmat", "allo",
    "eshitilyaptimi", "beringchi", "yopiladi", "yozaman"
  ];

  const SPOILAGE_CUES = [
    "chiridi", "cheridi", "chirdi", "chirib", "aynidi", "aynedi", "aynib",
    "buzildi", "buzldi", "buzilib", "tashladim", "yaroqsiz", "isrof"
  ];

  const RESTOCK_CUES = [
    "olib keldim", "ob keldim", "keldi", "kirim", "xarid", "sotib oldim"
  ];

  const SALE_CUES = [
    "sotdim", "berdim", "ketdi", "sotildi"
  ];

  const STOP_TOKENS = new Set([
    "kilo", "kg", "kilogramm", "gramm", "gram", "gr", "g", "ming", "mingga",
    "mingdan", "so'm", "som", "so'mga", "somga", "sum", "sotdim", "berdim",
    "ketdi", "chiridi", "cheridi", "chirdi", "aynidi", "aynedi", "buzildi",
    "buzldi", "tashladim", "yaroqsiz", "bo'ldi", "boldi", "olib", "ob",
    "keldim", "keldi", "kirim", "qildim", "aka", "mana", "hozir", "xo'p",
    "xop", "emas", "bir", "ikki", "uch", "to'rt", "tort", "besh", "olti",
    "yetti", "sakkiz", "to'qqiz", "yarim", "chorak", "yuz"
  ]);

  function transliterateCyrillic(text) {
    let out = "";
    const lower = String(text || "").toLowerCase();
    for (let i = 0; i < lower.length; i += 1) {
      const ch = lower[i];
      out += Object.prototype.hasOwnProperty.call(CYRILLIC_TO_LATIN, ch)
        ? CYRILLIC_TO_LATIN[ch]
        : ch;
    }
    return out;
  }

  /**
   * Normalize raw Uzbek text from Web Speech API or keyboard input:
   * transliterate Cyrillic, unify apostrophes/commas, keep text after 'emas',
   * and repair split numbers ('1 5 kilo' -> '1.5 kilo', '19 000' -> '19000').
   */
  function normalizeText(text) {
    let norm = transliterateCyrillic(text);
    norm = norm.replace(/[‘’`ʼ]/g, "'");
    norm = norm.replace(/(\d),(\d)/g, "$1.$2");
    norm = norm.replace(/[^\w\s'.?]/g, " ");
    norm = norm.replace(/\s+/g, " ").trim();

    if ((" " + norm + " ").indexOf(" emas ") !== -1) {
      const parts = norm.split("emas");
      norm = parts[parts.length - 1].trim();
    }

    norm = norm.replace(/\b(\d{1,3})\s+(000)\b/g, "$1$2");
    norm = norm.replace(/\b(\d+)\s+(\d)\s+(kilo|kg|kilogramm)\b/g, "$1.$2 $3");
    return norm;
  }

  function convertSpokenNumerals(text) {
    const tokens = text ? text.split(" ") : [];
    const result = [];
    let i = 0;
    const n = tokens.length;

    while (i < n) {
      const tok = tokens[i];
      const isNumWord =
        Object.prototype.hasOwnProperty.call(UNITS_MAP, tok) ||
        Object.prototype.hasOwnProperty.call(TENS_MAP, tok) ||
        Object.prototype.hasOwnProperty.call(FRACTION_MAP, tok) ||
        tok === "yuz";

      if (!isNumWord) {
        result.push(tok);
        i += 1;
        continue;
      }

      let current = 0.0;
      let consumed = 0;
      while (i + consumed < n) {
        const w = tokens[i + consumed];
        if (Object.prototype.hasOwnProperty.call(UNITS_MAP, w)) {
          current += UNITS_MAP[w];
          consumed += 1;
        } else if (Object.prototype.hasOwnProperty.call(TENS_MAP, w)) {
          current += TENS_MAP[w];
          consumed += 1;
        } else if (w === "yuz") {
          current = (current > 0 ? current : 1.0) * 100.0;
          consumed += 1;
        } else if (Object.prototype.hasOwnProperty.call(FRACTION_MAP, w)) {
          current += FRACTION_MAP[w];
          consumed += 1;
        } else {
          break;
        }
      }

      if (Math.abs(current - Math.round(current)) < 1e-9) {
        result.push(String(Math.round(current)));
      } else {
        result.push(String(Number(current.toFixed(4))));
      }
      i += consumed;
    }

    return result.join(" ");
  }

  function levenshteinDistance(a, b) {
    if (a === b) return 0;
    if (!a.length) return b.length;
    if (!b.length) return a.length;
    let prev = [];
    for (let j = 0; j <= b.length; j += 1) prev[j] = j;
    for (let i = 1; i <= a.length; i += 1) {
      const curr = [i];
      for (let j = 1; j <= b.length; j += 1) {
        const cost = a[i - 1] === b[j - 1] ? 0 : 1;
        curr[j] = Math.min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost);
      }
      prev = curr;
    }
    return prev[b.length];
  }

  function stripUzbekSuffix(token) {
    const suffixes = ["dan", "ga", "ni", "si"];
    for (let i = 0; i < suffixes.length; i += 1) {
      const s = suffixes[i];
      if (token.length > s.length + 2 && token.endsWith(s)) {
        return token.slice(0, token.length - s.length);
      }
    }
    return token;
  }

  function matchProduct(tokens, catalog) {
    const numRe = /^\d+(?:\.\d+)?$/;
    for (let i = 0; i < tokens.length; i += 1) {
      const tok = tokens[i];
      if (STOP_TOKENS.has(tok) || numRe.test(tok)) continue;
      const candidates = [tok, stripUzbekSuffix(tok)];
      for (let p = 0; p < catalog.length; p += 1) {
        const prod = catalog[p];
        const valid = new Set([prod.id].concat(prod.aliases || []));
        if (candidates.some((c) => valid.has(c))) {
          return { product: prod.id, exact: true };
        }
      }
    }

    let bestId = null;
    let bestScore = 0.0;
    for (let i = 0; i < tokens.length; i += 1) {
      const tok = tokens[i];
      if (STOP_TOKENS.has(tok) || tok.length < 3 || numRe.test(tok)) continue;
      const stem = stripUzbekSuffix(tok);
      for (let p = 0; p < catalog.length; p += 1) {
        const pid = catalog[p].id;
        const dist = levenshteinDistance(stem, pid);
        const maxLen = Math.max(stem.length, pid.length);
        const sim = 1.0 - dist / maxLen;
        if (dist <= 1 || (maxLen >= 5 && dist <= 2 && sim >= 0.72)) {
          if (sim > bestScore) {
            bestScore = sim;
            bestId = pid;
          }
        }
      }
    }
    return { product: bestId, exact: false };
  }

  function detectAction(normText) {
    if (normText.indexOf("?") !== -1) return "invalid";
    const tokens = normText ? normText.split(" ") : [];
    for (let i = 0; i < QUESTION_OR_CHATTER_CUES.length; i += 1) {
      if (tokens.indexOf(QUESTION_OR_CHATTER_CUES[i]) !== -1) {
        return "invalid";
      }
    }
    for (let i = 0; i < SPOILAGE_CUES.length; i += 1) {
      if (normText.indexOf(SPOILAGE_CUES[i]) !== -1) return "spoilage";
    }
    for (let i = 0; i < RESTOCK_CUES.length; i += 1) {
      if (normText.indexOf(RESTOCK_CUES[i]) !== -1) return "restock";
    }
    for (let i = 0; i < SALE_CUES.length; i += 1) {
      if (normText.indexOf(SALE_CUES[i]) !== -1) return "sale";
    }
    return "invalid";
  }

  function round4(v) {
    return Math.round(v * 10000) / 10000;
  }

  function round2(v) {
    return Math.round(v * 100) / 100;
  }

  function extractQuantityKg(normText) {
    const kgMatch = normText.match(/\b(\d+(?:\.\d+)?)\s*(?:kg|kilo|kilogramm)\b/);
    if (kgMatch) return round4(parseFloat(kgMatch[1]));
    const gMatch = normText.match(/\b(\d+(?:\.\d+)?)\s*(?:gramm|gram|gr|g)\b/);
    if (gMatch) return round4(parseFloat(gMatch[1]) / 1000.0);
    return null;
  }

  function extractAmountUzs(normText) {
    const mingMatch = normText.match(/\b(\d+(?:\.\d+)?)\s*ming(?:ga|dan|lik)?\b/);
    if (mingMatch) return Math.round(parseFloat(mingMatch[1]) * 1000);
    const somMatch = normText.match(/\b(\d+(?:\.\d+)?)\s*(?:so'm|som|sum)(?:ga|dan)?\b/);
    if (somMatch) return Math.round(parseFloat(somMatch[1]));
    return null;
  }

  function parseUzbekUtterance(text, catalog) {
    const activeCatalog = catalog || DEFAULT_CATALOG;
    const norm = normalizeText(text);
    const normWithNums = convertSpokenNumerals(norm);
    const action = detectAction(normWithNums);

    if (action === "invalid") {
      return {
        raw_text: text,
        normalized_text: normWithNums,
        action: "invalid",
        product: null,
        qty_kg: null,
        amount_uzs: 0,
        confidence: "high",
        missing_fields: []
      };
    }

    const tokens = normWithNums ? normWithNums.split(" ") : [];
    const prodMatch = matchProduct(tokens, activeCatalog);
    const qtyKg = extractQuantityKg(normWithNums);
    const amtOpt = extractAmountUzs(normWithNums);
    const amountUzs = action === "spoilage" ? 0 : (amtOpt || 0);

    const missing = [];
    if (!prodMatch.product) missing.push("product");
    if (qtyKg === null || qtyKg <= 0) missing.push("qty_kg");
    if ((action === "sale" || action === "restock") && amountUzs <= 0) {
      missing.push("amount_uzs");
    }

    if (missing.length > 0) {
      return {
        raw_text: text,
        normalized_text: normWithNums,
        action: missing.length >= 2 ? "invalid" : action,
        product: prodMatch.product,
        qty_kg: qtyKg,
        amount_uzs: amountUzs,
        confidence: "low",
        missing_fields: missing
      };
    }

    return {
      raw_text: text,
      normalized_text: normWithNums,
      action: action,
      product: prodMatch.product,
      qty_kg: qtyKg,
      amount_uzs: amountUzs,
      confidence: prodMatch.exact ? "high" : "medium",
      missing_fields: []
    };
  }

  /**
   * Compute spoilage-adjusted remaining stock, profit/deficit, dynamic minimum
   * break-even price per remaining kg, naive comparison price, and switch-point s*.
   */
  function computeBatchMetrics(batch) {
    const totalStockedKg = round4((batch.initial_qty_kg || 0) + (batch.restocked_qty_kg || 0));
    const totalCostUzs = round2(
      (batch.initial_qty_kg || 0) * (batch.purchase_price_uzs || 0) + (batch.restocked_cost_uzs || 0)
    );
    const avgCostUzs = totalStockedKg > 0 ? totalCostUzs / totalStockedKg : 0;
    const soldKg = round4(batch.sold_qty_kg || 0);
    const spoiledKg = round4(batch.spoiled_qty_kg || 0);
    const revenueUzs = round2(batch.revenue_uzs || 0);

    const remainingKg = round4(Math.max(0, totalStockedKg - soldKg - spoiledKg));
    const naiveRemainingKg = round4(Math.max(0, totalStockedKg - soldKg));
    const netProfitUzs = round2(revenueUzs - totalCostUzs);
    const deficitUzs = round2(Math.max(0, totalCostUzs - revenueUzs));
    const spoilageLossUzs = round2(spoiledKg * avgCostUzs);
    const spoilageSharePct = totalStockedKg > 0 ? round2((spoiledKg / totalStockedKg) * 100) : 0;

    let minBreakevenUzs = 0;
    if (deficitUzs > 0) {
      minBreakevenUzs = remainingKg > 0 ? round2(deficitUzs / remainingKg) : null;
    }

    let naiveBreakevenUzs = 0;
    if (deficitUzs > 0) {
      naiveBreakevenUzs = naiveRemainingKg > 0 ? round2(deficitUzs / naiveRemainingKg) : null;
    }

    const ceiling = batch.market_ceiling_uzs || 0;
    let status = "safe";
    let exceedsCeiling = false;
    if (deficitUzs <= 0) {
      status = "profitable";
    } else if (minBreakevenUzs === null || (ceiling > 0 && minBreakevenUzs > ceiling)) {
      status = "warning_above_ceiling";
      exceedsCeiling = true;
    }

    const recoveryPct = totalCostUzs > 0 ? Math.min(100, round2((revenueUzs / totalCostUzs) * 100)) : 100;
    const switchPointPct =
      ceiling > 0 && (batch.purchase_price_uzs || 0) < ceiling
        ? round2((1 - batch.purchase_price_uzs / ceiling) * 100)
        : 0;

    return {
      total_stocked_kg: totalStockedKg,
      total_cost_uzs: totalCostUzs,
      remaining_qty_kg: remainingKg,
      naive_remaining_qty_kg: naiveRemainingKg,
      sold_qty_kg: soldKg,
      spoiled_qty_kg: spoiledKg,
      spoilage_share_pct: spoilageSharePct,
      spoilage_loss_uzs: spoilageLossUzs,
      revenue_uzs: revenueUzs,
      net_profit_uzs: netProfitUzs,
      deficit_uzs: deficitUzs,
      min_breakeven_price_uzs: minBreakevenUzs,
      naive_breakeven_price_uzs: naiveBreakevenUzs,
      recovery_pct: recoveryPct,
      switch_point_pct: switchPointPct,
      status: status,
      exceeds_market_ceiling: exceedsCeiling
    };
  }

  return {
    DEFAULT_CATALOG,
    transliterateCyrillic,
    normalizeText,
    convertSpokenNumerals,
    levenshteinDistance,
    parseUzbekUtterance,
    computeBatchMetrics
  };
});
