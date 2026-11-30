(() => {
  "use strict";

  const STORAGE_KEY = "marketwise.v2";
  const CATEGORIES = ["Electronics / Computers / Laptops", "Electronics / Accessories", "Home / Kitchen", "Sports / Outdoors", "Books / Technology", "Home / Workspace"];
  const PRODUCTS = [
    ["NovaBook Air 14", "Featherlight laptop with a fast processor, all-day battery and a crisp display for coding on the go.", "Electronics / Computers / Laptops", 54990, 18, "💻", "blue"],
    ["ForgeBook Pro 15", "Powerful programming laptop with 16GB memory, a dedicated graphics card and a comfortable keyboard.", "Electronics / Computers / Laptops", 58990, 9, "💻", "violet"],
    ["ThinkLite Developer 13", "Portable developer notebook, long battery life, quick SSD and a bright anti-glare screen.", "Electronics / Computers / Laptops", 46990, 24, "💻", "green"],
    ["Aero Laptop Stand", "Foldable aluminium laptop riser for a lighter, more ergonomic desk setup.", "Electronics / Accessories", 2499, 41, "🖥️", "slate"],
    ["TypeFlow Mechanical Keyboard", "Compact mechanical keyboard with a precise feel for long coding sessions.", "Electronics / Accessories", 4299, 16, "⌨️", "peach"],
    ["QuietKey Wireless Keyboard", "Low-profile wireless keyboard with quiet keys and a compact layout.", "Electronics / Accessories", 1899, 32, "⌨️", "pink"],
    ["StudioView 27 Monitor", "Sharp 27-inch monitor with accurate colour for creative work and multitasking.", "Electronics / Accessories", 17990, 7, "🖥️", "blue"],
    ["Everyday Backpack 20L", "Lightweight, water-resistant backpack with a padded sleeve for a 14-inch laptop.", "Sports / Outdoors", 3199, 29, "🎒", "green"],
    ["Focus Desk Lamp", "Adjustable LED light with warm and cool modes for a focused home workspace.", "Home / Workspace", 1599, 14, "💡", "peach"],
    ["Python Patterns: A Practical Guide", "A practical programming book covering clean code, useful patterns and real examples.", "Books / Technology", 899, 53, "📘", "violet"],
    ["Ceramic Travel Mug", "Double-wall insulated travel cup that keeps coffee warm on the daily commute.", "Home / Kitchen", 749, 38, "☕", "pink"],
    ["TrailFlex Running Shoes", "Light, responsive running shoes with a breathable upper for everyday training.", "Sports / Outdoors", 4999, 11, "👟", "peach"],
    ["CloudRest Ergonomic Chair", "Supportive adjustable desk chair with breathable mesh and lumbar support.", "Home / Workspace", 12990, 5, "🪑", "slate"],
    ["Pulse ANC Headphones", "Comfortable wireless headphones with noise cancellation and a long-lasting battery.", "Electronics / Accessories", 6990, 21, "🎧", "violet"],
    ["PixelPro USB-C Hub", "Portable multiport adapter with HDMI, USB and fast charging for your laptop.", "Electronics / Accessories", 2799, 0, "🔌", "blue"],
    ["SmartCook Air Fryer", "Compact air fryer with simple temperature controls for quick weeknight meals.", "Home / Kitchen", 6499, 13, "🍳", "peach"],
    ["Atlas Data Structures", "Clear, illustrated guide to algorithms, data structures and complexity analysis.", "Books / Technology", 1199, 34, "📗", "green"],
    ["SprintLite Daypack", "Lightweight daypack with breathable straps, water bottle pockets and a padded laptop sleeve.", "Sports / Outdoors", 2199, 8, "🎒", "pink"],
    ["Keychron K2 Compact", "Compact wireless mechanical keyboard with tactile keys for a tidy coding desk.", "Electronics / Accessories", 7890, 6, "⌨️", "violet"],
    ["Airframe 14 Notebook", "Slim notebook computer with a responsive SSD, reliable battery and a lightweight chassis.", "Electronics / Computers / Laptops", 57990, 12, "💻", "slate"]
  ];
  const SYNONYMS = {
    lightweight: ["light", "portable", "slim", "featherlight", "travel"],
    laptop: ["notebook", "computer", "pc", "macbook"],
    programming: ["coding", "developer", "software", "code", "development"],
    battery: ["battery life", "all-day", "long-lasting"],
    cheap: ["affordable", "budget", "low-cost"],
    headphones: ["headset", "earphones", "audio"],
    shoes: ["sneakers", "trainers", "footwear"],
    backpack: ["daypack", "rucksack", "bag"]
  };
  const PALETTE = ["blue", "violet", "green", "peach", "slate", "pink"];
  const EMOJIS = ["💻", "⌨️", "🎧", "🎒", "🖥️", "📘", "💡", "☕"];
  let state = loadState();
  let activePage = "search";
  let currentPage = 1;
  let currentSearch = { query: "lightweight laptop for programming", maxPrice: 60000, category: "all" };
  let searchCache = new Map();
  let apiAvailable = false;
  let apiSearchResult = null;
  let searchRequestId = 0;
  let priceIndexVersion = -1;
  let priceIndex = [];
  let toastTimer;

  function loadState() {
    try {
      const saved = JSON.parse(localStorage.getItem(STORAGE_KEY) || "null");
      if (saved && Array.isArray(saved.products) && Array.isArray(saved.events)) {
        return { products: saved.products, events: saved.events, catalogueVersion: saved.catalogueVersion || 1, visitorId: saved.visitorId || makeId() };
      }
    } catch (error) {
      console.warn("Could not load saved demo data; starting with sample data.", error);
    }
    const products = makeProducts();
    return {
      products,
      events: seedEvents(products),
      catalogueVersion: 1,
      visitorId: makeId()
    };
  }

  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch (error) {
      showToast("Browser storage is full; some changes may not persist.");
      console.error("Could not save marketplace state.", error);
    }
  }

  function makeId() {
    return "u-" + Math.random().toString(36).slice(2, 10);
  }

  function seededRandom(seed) {
    let value = seed >>> 0;
    return () => {
      value = (value * 1664525 + 1013904223) >>> 0;
      return value / 4294967296;
    };
  }

  function makeProducts() {
    const random = seededRandom(5206);
    const products = PRODUCTS.map((item, index) => ({
      id: `MW-${String(index + 1).padStart(4, "0")}`,
      title: item[0], description: item[1], category: item[2], price: item[3], stock: item[4],
      emoji: item[5], tone: item[6], version: 1, updatedAt: Date.now() - (20 - index) * 3600000
    }));
    const adjectives = ["Nova", "Everyday", "Aero", "Bright", "Smart", "Urban", "Core", "Atlas", "Swift", "Prime"];
    for (let i = products.length; i < 1000; i++) {
      const base = PRODUCTS[Math.floor(random() * PRODUCTS.length)];
      const adjective = adjectives[Math.floor(random() * adjectives.length)];
      const priceFactor = .72 + random() * .82;
      const model = String(i + 1).padStart(3, "0");
      products.push({
        id: `MW-${String(i + 1).padStart(4, "0")}`,
        title: `${adjective} ${base[0]} · Series ${model}`,
        description: `${base[1]} Series ${model} edition, selected for everyday reliability and practical value.`,
        category: base[2], price: Math.round(base[3] * priceFactor / 10) * 10,
        stock: Math.floor(random() * 38), emoji: base[5], tone: PALETTE[Math.floor(random() * PALETTE.length)],
        version: 1, updatedAt: Date.now() - Math.floor(random() * 6 * 86400000)
      });
    }
    return products;
  }

  function seedEvents(products) {
    const random = seededRandom(52062026);
    const types = ["search", "view", "purchase"];
    const queries = ["lightweight laptop for programming", "wireless headphones", "desk accessories", "running shoes", "data structures book", "laptop under 60000"];
    const events = [];
    for (let i = 0; i < 240; i++) {
      const type = types[Math.floor(random() * (i < 155 ? 1 : 3))];
      events.push({
        id: `evt-${i}`, type, at: Date.now() - (240 - i) * 240000,
        userId: `visitor-${Math.floor(random() * 93)}`,
        query: type === "search" ? queries[Math.floor(random() * queries.length)] : undefined,
        productId: type !== "search" ? products[Math.floor(random() * products.length)].id : undefined,
        latency: Math.round(32 + Math.pow(random(), 3) * 360)
      });
    }
    return events;
  }

  function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
  }

  function formatPrice(price) {
    return "₹" + Number(price).toLocaleString("en-IN");
  }

  function showToast(message) {
    const toast = document.getElementById("toast");
    toast.textContent = message;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 2600);
  }

  async function apiRequest(url, options) {
    const response = await fetch(url, options);
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || `Request failed (${response.status})`);
    return payload;
  }

  function backendSearchKey() {
    return `${currentSearch.query.trim().toLowerCase()}|${Number(currentSearch.minPrice || 0)}|${Number(currentSearch.maxPrice || Number.MAX_SAFE_INTEGER)}|${currentSearch.category}`;
  }

  async function searchBackend(track = true) {
    const requestId = ++searchRequestId;
    const requestedKey = backendSearchKey();
    const params = new URLSearchParams({
      q: currentSearch.query.trim(),
      min_price: String(Number(currentSearch.minPrice || 0)),
      max_price: String(Number(currentSearch.maxPrice || Number.MAX_SAFE_INTEGER)),
      category: currentSearch.category,
      limit: "1000",
      track: String(track),
      user_id: state.visitorId
    });
    const result = await apiRequest(`/api/search?${params.toString()}`);
    if (requestId !== searchRequestId) return;
    apiSearchResult = {
      ...result,
      key: requestedKey,
      latency: Number(result.latency_ms).toFixed(2)
    };
    if (track) {
      state.events.push({
        id: `api-${Date.now()}`, type: "search", at: Date.now(),
        userId: state.visitorId, query: currentSearch.query || "browse all products",
        productId: result.results[0]?.product.id, latency: Number(result.latency_ms)
      });
      if (state.events.length > 12000) state.events = state.events.slice(-12000);
      saveState();
    }
    renderPage();
  }

  async function connectToBackend() {
    try {
      await apiRequest("/api/health");
      const [, eventPayload] = await Promise.all([
        syncBackendCatalogue(),
        apiRequest("/api/events?limit=12000")
      ]);
      state.events = eventPayload.events.map(event => ({ ...event, at: Date.parse(event.at) || Date.now() }));
      apiAvailable = true;
      updateConnectionStatus();
      searchCache.clear();
      saveState();
      await searchBackend(false);
    } catch (error) {
      apiAvailable = false;
      updateConnectionStatus();
      if (location.protocol === "http:" || location.protocol === "https:") {
        console.error("Could not connect to the Flask API.", error);
        showToast(`Backend unavailable: ${error.message}`);
      }
    }
  }

  function updateConnectionStatus() {
    const badge = document.getElementById("connection-badge");
    const detail = document.getElementById("connection-detail");
    const storageNote = document.getElementById("storage-note");
    if (!badge || !detail || !storageNote) return;
    badge.innerHTML = `<i></i> ${apiAvailable ? "FLASK + SQLITE" : "BROWSER ONLY"}`;
    badge.title = apiAvailable ? "Connected to the local Flask and SQLite backend" : "Using browser-local sample data";
    detail.textContent = apiAvailable ? "Flask · SQLite backend" : "Browser-only mode";
    storageNote.textContent = apiAvailable ? "Data stored in local SQLite" : "Data stored in browser local storage";
  }

  async function syncBackendCatalogue() {
    const catalogue = await apiRequest("/api/catalogue?limit=5000");
    state.products = catalogue.products.map(product => ({
      ...product,
      emoji: product.emoji || product.image || "📦",
      tone: product.tone || "blue",
      updatedAt: Date.parse(product.updatedAt) || Date.now()
    }));
    state.catalogueVersion = catalogue.catalogue_version;
    refreshSearchAfterCatalogueChange();
    return catalogue;
  }

  function refreshSearchAfterCatalogueChange() {
    searchCache.clear();
    apiSearchResult = null;
    priceIndexVersion = -1;
  }

  function tokenize(text) {
    const stopWords = new Set(["a", "an", "and", "for", "in", "of", "on", "the", "to", "with", "your"]);
    return String(text).toLowerCase().normalize("NFKD").replace(/[^\p{L}\p{N}\s]/gu, " ").split(/\s+/).filter(token => token.length > 1 && !stopWords.has(token));
  }

  function expandQuery(query) {
    const tokens = tokenize(query);
    const expanded = new Set(tokens);
    tokens.forEach(token => (SYNONYMS[token] || []).forEach(word => tokenize(word).forEach(term => expanded.add(term))));
    return [...expanded];
  }

  function cosine(a, b) {
    let dot = 0, aa = 0, bb = 0;
    for (let i = 0; i < a.length; i++) { dot += a[i] * b[i]; aa += a[i] ** 2; bb += b[i] ** 2; }
    return aa && bb ? dot / (Math.sqrt(aa) * Math.sqrt(bb)) : 0;
  }

  function hashToken(token, size = 48) {
    let h = 2166136261;
    for (let i = 0; i < token.length; i++) { h ^= token.charCodeAt(i); h = Math.imul(h, 16777619); }
    return (h >>> 0) % size;
  }

  function vectorize(text) {
    const vector = new Array(48).fill(0);
    expandQuery(text).forEach(token => { vector[hashToken(token)] += 1; });
    return vector;
  }

  function lexicalScore(queryTokens, product, documentFrequencies, corpusSize, averageLength) {
    const terms = tokenize(`${product.title} ${product.description} ${product.category}`);
    const counts = new Map();
    terms.forEach(term => counts.set(term, (counts.get(term) || 0) + 1));
    const lengthNorm = Math.max(.25, 1 - .75 + .75 * terms.length / averageLength);
    let score = 0;
    queryTokens.forEach(term => {
      const frequency = counts.get(term) || 0;
      if (frequency) {
        const idf = Math.log(1 + (corpusSize - (documentFrequencies.get(term) || 0) + .5) / ((documentFrequencies.get(term) || 0) + .5));
        score += idf * (frequency * 2.2) / (frequency + 1.2 * lengthNorm);
      }
    });
    return score;
  }

  function lowerBound(array, target, key) {
    let low = 0, high = array.length;
    while (low < high) {
      const mid = (low + high) >>> 1;
      if (key(array[mid]) < target) low = mid + 1;
      else high = mid;
    }
    return low;
  }

  function rangeQuery(products, minimum, maximum) {
    let sorted;
    if (products === state.products) {
      if (priceIndexVersion !== state.catalogueVersion) {
        priceIndex = products.slice().sort((a, b) => a.price - b.price);
        priceIndexVersion = state.catalogueVersion;
      }
      sorted = priceIndex;
    } else {
      sorted = products.slice().sort((a, b) => a.price - b.price);
    }
    const start = lowerBound(sorted, minimum, product => product.price);
    const end = lowerBound(sorted, maximum + 1, product => product.price);
    return sorted.slice(start, end);
  }

  function categoryPathQuery(products, category) {
    if (!category || category === "all") return products;
    return products.filter(product => product.category === category || product.category.startsWith(category + " / "));
  }

  function buildNgramIndex(products, n = 3) {
    const index = new Map();
    products.forEach(product => {
      const text = `${product.title} ${product.description}`.toLowerCase();
      const grams = new Set();
      for (let i = 0; i <= text.length - n; i++) grams.add(text.slice(i, i + n));
      grams.forEach(gram => {
        if (!index.has(gram)) index.set(gram, []);
        index.get(gram).push(product.id);
      });
    });
    return index;
  }

  function substringLookup(query, products) {
    const needle = query.trim().toLowerCase();
    if (needle.length < 3) return [];
    const index = buildNgramIndex(products);
    const grams = [];
    for (let i = 0; i <= needle.length - 3; i++) grams.push(needle.slice(i, i + 3));
    const candidateIds = grams.map(gram => new Set(index.get(gram) || []))
      .sort((a, b) => a.size - b.size)
      .reduce((previous, current) => previous === null ? current : new Set([...previous].filter(id => current.has(id))), null) || new Set();
    return products.filter(product => candidateIds.has(product.id) && `${product.title} ${product.description}`.toLowerCase().includes(needle));
  }

  function bloomFilter(products, expectedItems = products.length, falsePositiveRate = .01) {
    const bits = Math.max(64, Math.ceil(-expectedItems * Math.log(falsePositiveRate) / (Math.log(2) ** 2)));
    const hashes = Math.max(1, Math.round(bits / expectedItems * Math.log(2)));
    const words = new Uint32Array(Math.ceil(bits / 32));
    function positions(value) {
      let a = 2166136261, b = 0x9e3779b9;
      for (let i = 0; i < value.length; i++) { a = Math.imul(a ^ value.charCodeAt(i), 16777619); b = Math.imul(b ^ value.charCodeAt(i), 2246822519); }
      return Array.from({ length: hashes }, (_, i) => ((a + Math.imul(i, b) + i * i) >>> 0) % bits);
    }
    return {
      bits, hashes,
      add(value) { positions(value).forEach(position => { words[position >>> 5] |= 1 << (position & 31); }); },
      has(value) { return positions(value).every(position => words[position >>> 5] & (1 << (position & 31))); }
    };
  }

  function minHash(text, signatureSize = 48) {
    const words = [...new Set(tokenize(text))];
    if (!words.length) return new Array(signatureSize).fill(0);
    return Array.from({ length: signatureSize }, (_, seed) => {
      let min = 0xffffffff;
      words.forEach(word => {
        let hash = (2166136261 ^ seed);
        for (let i = 0; i < word.length; i++) { hash ^= word.charCodeAt(i); hash = Math.imul(hash, 16777619); }
        min = Math.min(min, hash >>> 0);
      });
      return min;
    });
  }

  function findDuplicates(products, limit = 7) {
    const subset = products.slice(0, 100);
    const signatures = subset.map(product => ({ product, signature: minHash(`${product.title} ${product.description}`) }));
    const pairs = [];
    for (let i = 0; i < signatures.length; i++) {
      for (let j = i + 1; j < signatures.length; j++) {
        const a = signatures[i].signature, b = signatures[j].signature;
        let agreements = 0;
        for (let k = 0; k < a.length; k++) if (a[k] === b[k]) agreements++;
        const similarity = agreements / a.length;
        if (similarity >= .32 || normalizedTitleSimilarity(signatures[i].product.title, signatures[j].product.title) >= .7) {
          pairs.push({ first: signatures[i].product, second: signatures[j].product, similarity });
        }
      }
    }
    return pairs.sort((a, b) => b.similarity - a.similarity).slice(0, limit);
  }

  function normalizedTitleSimilarity(a, b) {
    const left = new Set(tokenize(a)), right = new Set(tokenize(b));
    const intersection = [...left].filter(word => right.has(word)).length;
    return intersection / Math.max(1, new Set([...left, ...right]).size);
  }

  function hyperLogLog(values, precision = 6) {
    const count = 1 << precision, registers = new Uint8Array(count);
    values.forEach(value => {
      let hash = 2166136261;
      const text = String(value);
      for (let i = 0; i < text.length; i++) { hash ^= text.charCodeAt(i); hash = Math.imul(hash, 16777619); }
      hash ^= hash >>> 16;
      hash = Math.imul(hash, 0x85ebca6b);
      hash ^= hash >>> 13;
      hash = Math.imul(hash, 0xc2b2ae35);
      hash ^= hash >>> 16;
      const unsigned = hash >>> 0, bucket = unsigned >>> (32 - precision);
      const remainder = (unsigned << precision) >>> 0;
      const rank = Math.clz32(remainder) + 1;
      registers[bucket] = Math.max(registers[bucket], rank);
    });
    const alpha = .7213 / (1 + 1.079 / count);
    const harmonic = registers.reduce((sum, rank) => sum + 2 ** -rank, 0);
    let estimate = alpha * count * count / harmonic;
    const zeroes = registers.filter(rank => rank === 0).length;
    if (estimate <= 2.5 * count && zeroes) estimate = count * Math.log(count / zeroes);
    return Math.round(estimate);
  }

  function approximateQuantile(values, q) {
    if (!values.length) return 0;
    const sample = values.length > 5000
      ? values.filter((_, index) => index % Math.ceil(values.length / 5000) === 0)
      : values.slice();
    sample.sort((a, b) => a - b);
    return sample[Math.min(sample.length - 1, Math.floor(q * (sample.length - 1)))];
  }

  function exactQuantile(values, q) {
    if (!values.length) return 0;
    const sorted = values.slice().sort((a, b) => a - b);
    return sorted[Math.min(sorted.length - 1, Math.ceil(q * sorted.length) - 1)];
  }

  function currentWindowEvents(minutes = 60) {
    const cutoff = Date.now() - minutes * 60000;
    return state.events.filter(event => event.at >= cutoff);
  }

  function addEvent(event, syncBackend = true) {
    const recorded = { id: `evt-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`, at: Date.now(), userId: state.visitorId, latency: Math.round(24 + Math.random() * 85), ...event };
    state.events.push(recorded);
    if (state.events.length > 12000) state.events = state.events.slice(-12000);
    saveState();
    if (apiAvailable && syncBackend) {
      apiRequest("/api/events", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          type: recorded.type,
          userId: recorded.userId,
          query: recorded.query,
          productId: recorded.productId,
          latency: recorded.latency
        })
      }).catch(error => {
        console.error("Could not persist marketplace event.", error);
        showToast(`Could not save activity: ${error.message}`);
      });
    }
  }

  function runSearch(track = true) {
    const started = performance.now();
    const query = currentSearch.query.trim();
    const minPrice = Number(currentSearch.minPrice || 0);
    const maxPrice = Number(currentSearch.maxPrice || Number.MAX_SAFE_INTEGER);
    const key = `${state.catalogueVersion}|${query.toLowerCase()}|${minPrice}|${maxPrice}|${currentSearch.category}`;
    const cachedResult = searchCache.get(key);
    if (cachedResult) {
      const result = { ...cachedResult, latency: (performance.now() - started).toFixed(2), cached: true };
      if (track) {
        addEvent({ type: "search", query: query || "browse all products" });
        state.events[state.events.length - 1].latency = Number(result.latency);
        saveState();
      }
      return result;
    }

    const queryTokens = expandQuery(query);
    const products = state.products;
    const queryVector = vectorize(query);
    const documentVectors = products.map(product => vectorize(`${product.title} ${product.description} ${product.category}`));
    const documentFrequency = new Map();
    const documents = products.map(product => new Set(tokenize(`${product.title} ${product.description} ${product.category}`)));
    documents.forEach(document => document.forEach(term => documentFrequency.set(term, (documentFrequency.get(term) || 0) + 1)));
    const averageLength = Math.max(1, products.reduce((sum, product) => sum + tokenize(`${product.title} ${product.description} ${product.category}`).length, 0) / products.length);
    const priceCandidates = rangeQuery(products, minPrice, maxPrice);
    const categoryCandidates = categoryPathQuery(priceCandidates, currentSearch.category);
    const inventoryBloom = bloomFilter(products);
    products.forEach(product => inventoryBloom.add(product.id));
    const originalTokens = tokenize(query);
    const laptopIntent = originalTokens.some(token => ["laptop", "notebook", "computer", "pc"].includes(token));
    const programmingIntent = originalTokens.some(token => ["programming", "coding", "developer", "software", "code"].includes(token));
    const ranked = categoryCandidates.filter(product => inventoryBloom.has(product.id)).map(product => {
      const index = products.indexOf(product);
      const lexical = lexicalScore(queryTokens, product, documentFrequency, products.length, averageLength);
      const semantic = cosine(queryVector, documentVectors[index]);
      const hasQuery = queryTokens.length > 0;
      const productText = new Set(tokenize(`${product.title} ${product.description} ${product.category}`));
      const coverage = originalTokens.length ? originalTokens.filter(token => productText.has(token) || (SYNONYMS[token] || []).some(synonym => tokenize(synonym).some(term => productText.has(term)))).length / originalTokens.length : 0;
      const laptopCategory = product.category.toLowerCase().includes("laptops");
      const programmingProduct = /\b(programming|coding|developer|software|code)\b/i.test(`${product.title} ${product.description}`);
      const intentBoost = (laptopIntent && laptopCategory ? .22 : 0) + (programmingIntent && programmingProduct ? .12 : 0);
      const titleMatches = queryTokens.filter(token => tokenize(product.title).includes(token)).length;
      const titleBoost = Math.min(.18, titleMatches * .06);
      const score = hasQuery ? .38 * (lexical / (lexical + 4)) + .10 * semantic + .20 * coverage + .55 * intentBoost + .45 * titleBoost : .08;
      return { product, score, lexical, semantic, programmingProduct };
    }).filter(result => !queryTokens.length || (
      result.lexical > 0 &&
      (!laptopIntent || result.product.category.toLowerCase().includes("laptops") || tokenize(result.product.title).includes("laptop")) &&
      (!programmingIntent || result.programmingProduct) &&
      result.score >= .12
    ))
      .sort((a, b) => b.score - a.score || a.product.price - b.product.price);
    const result = { results: ranked, total: ranked.length, latency: (performance.now() - started).toFixed(2), cached: false };
    searchCache.set(key, result);
    if (searchCache.size > 40) searchCache.delete(searchCache.keys().next().value);
    if (track) {
      addEvent({ type: "search", query: query || "browse all products" });
      state.events[state.events.length - 1].latency = Number(result.latency);
      saveState();
    }
    return result;
  }

  function renderSearch() {
    const response = apiSearchResult && apiSearchResult.key === backendSearchKey()
      ? apiSearchResult
      : runSearch(false);
    const visible = response.results.slice(0, 9);
    const categories = [...new Set(state.products.map(product => product.category))].sort();
    return `
      <section class="search-hero">
        <div class="hero-copy"><div class="hero-kicker"><span class="hero-spark">✳</span> YOUR NEXT GREAT FIND STARTS HERE</div><h1>Find what feels<br><span>made for you.</span></h1><p>Tell us what you need. We’ll find the right match, not just the right words.</p><div class="hero-trust"><span><i>✓</i> Smarter recommendations</span><span><i>✓</i> Prices you can trust</span></div></div>
        <div class="hero-art" aria-hidden="true"><div class="hero-orbit orbit-one"></div><div class="hero-orbit orbit-two"></div><div class="hero-device">⌕</div><div class="hero-float float-one">✦ <span>Thoughtful picks</span></div><div class="hero-float float-two"><span class="float-pulse"></span> 1,000+ finds, one search</div><div class="hero-art-caption">CURATED FOR YOUR NEXT BIG IDEA</div></div>
        <div class="hero-footnote"><span><strong>${state.products.length.toLocaleString("en-IN")}</strong> products to explore</span><span><strong>${new Set(state.products.map(product => product.category)).size.toLocaleString("en-IN")}</strong> curated categories</span><span class="hero-local"><i></i> Private by design</span></div>
      </section>
      <section class="search-panel">
        <form id="search-form">
          <div class="search-row">
            <label class="search-input-wrap"><span class="search-glyph">⌕</span><input id="query-input" value="${escapeHtml(currentSearch.query)}" placeholder="Try “lightweight laptop for programming”" aria-label="Search products"><span class="shortcut">↵</span></label>
            <button class="primary-button" type="submit">Search products <span aria-hidden="true">→</span></button>
          </div>
          <div class="filter-row">
            <span class="filter-label">Refine</span>
            <select id="category-filter" class="filter-control" aria-label="Category">
              <option value="all">All categories</option>${categories.map(category => `<option value="${escapeHtml(category)}" ${currentSearch.category === category ? "selected" : ""}>${escapeHtml(category)}</option>`).join("")}
            </select>
            <select id="budget-filter" class="filter-control" aria-label="Maximum price">
              <option value="60000" ${Number(currentSearch.maxPrice) === 60000 ? "selected" : ""}>Under ₹60,000</option>
              <option value="25000" ${Number(currentSearch.maxPrice) === 25000 ? "selected" : ""}>Under ₹25,000</option>
              <option value="10000" ${Number(currentSearch.maxPrice) === 10000 ? "selected" : ""}>Under ₹10,000</option>
              <option value="all" ${Number(currentSearch.maxPrice) >= Number.MAX_SAFE_INTEGER ? "selected" : ""}>Any price</option>
            </select>
            <span class="search-hint">Try a description, a brand, or “coding laptop”</span>
          </div>
        </form>
      </section>
      <div class="result-toolbar"><div class="result-title">Picked for your search <span>${response.total.toLocaleString("en-IN")} results</span></div><div class="result-meta">Hybrid relevance · <b>${response.latency} ms</b></div></div>
      <div class="results-grid">${visible.length ? visible.map(({ product, score }) => productCard(product, score)).join("") : `<div class="empty-state"><strong>No matches this time</strong>Try a broader search, another category, or a higher price limit.</div>`}</div>
      ${response.total > 9 ? `<div class="section-title-row"><span class="result-meta">Showing the top 9 of ${response.total.toLocaleString("en-IN")} matches, ranked by lexical + semantic relevance.</span><button class="subtle-link" data-page="inventory">Browse full catalogue →</button></div>` : ""}
    `;
  }

  function productCard(product, score) {
    const stockClass = product.stock === 0 ? "out" : product.stock < 8 ? "low" : "";
    const stockText = product.stock === 0 ? "Out of stock" : product.stock < 8 ? `${product.stock} left` : "In stock";
    return `<article class="product-card">
      <div class="product-art tone-${escapeHtml(product.tone || "blue")}"><span class="product-badge">${escapeHtml(product.category.split(" / ").slice(-1)[0])}</span><span class="product-emoji">${escapeHtml(product.emoji || "📦")}</span><span class="match-score">${Math.round(score * 100)}% match</span></div>
      <div class="product-info"><div class="product-category">${escapeHtml(product.category)}</div><h3 class="product-name">${escapeHtml(product.title)}</h3><div class="product-description">${escapeHtml(product.description)}</div>
        <div class="product-bottom"><div class="product-price">${formatPrice(product.price)} <small>incl. taxes</small></div><span class="stock-label ${stockClass}">${stockText}</span></div>
        <div class="product-actions"><button class="text-button" data-view-product="${escapeHtml(product.id)}">View details ↗</button><button class="buy-button" data-purchase="${escapeHtml(product.id)}" ${product.stock === 0 ? "disabled" : ""}>Add to bag</button></div>
      </div>
    </article>`;
  }

  function renderInventory() {
    const query = document.getElementById("inventory-query")?.value?.trim().toLowerCase() || "";
    const matching = state.products.filter(product => !query || `${product.title} ${product.category} ${product.id}`.toLowerCase().includes(query));
    const pageSize = 10, pages = Math.max(1, Math.ceil(matching.length / pageSize));
    currentPage = Math.min(currentPage, pages);
    const pageProducts = matching.slice((currentPage - 1) * pageSize, currentPage * pageSize);
    const duplicates = findDuplicates(state.products, 5);
    const lowStock = state.products.filter(product => product.stock < 8).length;
    const imported = state.products.length - 1000;
    return `
      <div class="page-heading"><div><div class="eyebrow">CATALOGUE MANAGER</div><h1>Keep the shelves in shape.</h1><p class="page-subtitle">Validate imports, spot lookalikes, and make inventory changes with a clean version trail.</p></div><div class="heading-side-note"><strong>v${state.catalogueVersion}</strong>catalogue snapshot</div></div>
      <div class="two-column">
        <section class="panel">
          <div class="panel-head"><div><h2>Product catalogue</h2><p>${state.products.length.toLocaleString("en-IN")} records · sorted by product ID</p></div><span class="panel-chip">VERSIONED</span></div>
          <div class="inventory-toolbar"><input id="inventory-query" placeholder="Filter by product, category or ID…" value="${escapeHtml(query)}" aria-label="Filter catalogue"><button class="secondary-button" id="substring-demo">Substring lookup</button></div>
          <div class="product-table-wrap"><table class="product-table"><thead><tr><th>PRODUCT</th><th>CATEGORY</th><th>PRICE</th><th>STOCK</th><th>VERSION</th></tr></thead><tbody>
            ${pageProducts.map(product => `<tr><td><span class="table-product"><span class="table-emoji">${escapeHtml(product.emoji || "📦")}</span>${escapeHtml(product.title)}</span></td><td>${escapeHtml(product.category.split(" / ").slice(-1)[0])}</td><td>${formatPrice(product.price)}</td><td><span class="table-stock"><button class="stock-adjust" data-stock="${escapeHtml(product.id)}" data-delta="-1" aria-label="Decrease stock">−</button>${product.stock}<button class="stock-adjust" data-stock="${escapeHtml(product.id)}" data-delta="1" aria-label="Increase stock">+</button></span></td><td><span class="version-tag">v${product.version}</span></td></tr>`).join("") || `<tr><td colspan="5">No products match this filter.</td></tr>`}
          </tbody></table></div>
          <div class="table-footer"><span>Showing ${matching.length ? (currentPage - 1) * pageSize + 1 : 0}–${Math.min(currentPage * pageSize, matching.length)} of ${matching.length.toLocaleString("en-IN")}</span><div class="pagination"><button data-catalog-page="${Math.max(1, currentPage - 1)}" aria-label="Previous page">‹</button><button class="current">${currentPage}</button><span>of ${pages}</span><button data-catalog-page="${Math.min(pages, currentPage + 1)}" aria-label="Next page">›</button></div></div>
        </section>
        <aside class="inventory-side">
          <section class="panel"><div class="panel-head"><div><h2>Import catalogue</h2><p>Paste a JSON array or choose a .json file.</p></div><span class="panel-chip">VALIDATED</span></div>
            <div class="import-drop"><span>⇧</span><strong>Bring your product data</strong><span>Required fields: title, description, category, price, stock.<br>Product ID and version are assigned locally.</span><input id="import-file" type="file" accept=".json,application/json"></div>
            <div class="import-actions"><button class="secondary-button" id="paste-import">Paste JSON</button><button class="primary-button" id="choose-import">Choose file</button></div>
          </section>
          <section class="panel"><div class="panel-head"><div><h2>Needs a second look</h2><p>MinHash candidates · verify before merging.</p></div><span class="panel-chip">${duplicates.length} PAIRS</span></div>
            <div class="duplicate-list">${duplicates.length ? duplicates.slice(0, 3).map(pair => `<div class="duplicate-item"><span class="duplicate-score">${Math.round(pair.similarity * 100)}% similar</span><strong>${escapeHtml(pair.first.title)} ↔ ${escapeHtml(pair.second.title)}</strong><span>${escapeHtml(pair.first.id)} · ${escapeHtml(pair.second.id)} · approximate candidate</span></div>`).join("") : `<div class="empty-state">No likely duplicates found.</div>`}</div>
            <div class="mini-metric"><span>Low-stock products (&lt; 8)</span><strong>${lowStock}</strong></div>
            <div class="mini-metric"><span>Imported since reset</span><strong>${imported}</strong></div>
          </section>
        </aside>
      </div>`;
  }

  function renderAnalytics() {
    const events = currentWindowEvents(60);
    const searches = events.filter(event => event.type === "search").length;
    const purchases = events.filter(event => event.type === "purchase").length;
    const users = events.map(event => event.userId);
    const uniqueApprox = hyperLogLog(users);
    const uniqueExact = new Set(users).size;
    const latencies = events.map(event => event.latency || 0);
    const p50 = approximateQuantile(latencies, .5), p95 = approximateQuantile(latencies, .95), p99 = approximateQuantile(latencies, .99);
    const exactP95 = exactQuantile(latencies, .95);
    const recent = state.events.slice(-8).reverse();
    return `
      <div class="page-heading"><div><div class="eyebrow">SIGNALS, NOT SPREADSHEETS</div><h1>The marketplace, in motion.</h1><p class="page-subtitle">A rolling view of seeded activity and the events you create while exploring.</p></div><div class="heading-side-note"><strong>Last 60 min</strong>sliding analytics window</div></div>
      <div class="stat-grid">
        <div class="stat-card"><div class="stat-top"><span>SEARCHES</span><span class="stat-icon">⌕</span></div><strong class="stat-value">${searches.toLocaleString("en-IN")}</strong><span class="stat-detail">in the current window</span></div>
        <div class="stat-card"><div class="stat-top"><span>PRODUCT VIEWS</span><span class="stat-icon">◉</span></div><strong class="stat-value">${events.filter(event => event.type === "view").length.toLocaleString("en-IN")}</strong><span class="stat-detail">detail interactions</span></div>
        <div class="stat-card"><div class="stat-top"><span>UNIQUE VISITORS</span><span class="stat-icon">♙</span></div><strong class="stat-value">${uniqueApprox.toLocaleString("en-IN")}</strong><span class="stat-detail">HLL estimate · exact ${uniqueExact}</span></div>
        <div class="stat-card"><div class="stat-top"><span>ORDERS</span><span class="stat-icon">↗</span></div><strong class="stat-value">${purchases.toLocaleString("en-IN")}</strong><span class="stat-detail good">synthetic demo events</span></div>
      </div>
      <div class="analytics-layout">
        <section class="panel"><div class="panel-head"><div><h2>Activity over time</h2><p>Event volume grouped into 5-minute windows.</p></div><div class="chart-legend"><span><i class="legend-dot"></i>Searches</span><span><i class="legend-dot mint"></i>Views & orders</span></div></div><div class="chart-wrap"><canvas id="activity-chart" aria-label="Marketplace activity line chart"></canvas></div></section>
        <div class="analytics-side">
          <section class="panel"><div class="panel-head"><div><h2>Search response time</h2><p>Approximate percentiles, in milliseconds.</p></div><span class="panel-chip">STREAMING</span></div>
            <div class="percentile-row"><span>p50 <small>(median)</small></span><strong>${p50} ms</strong></div><div class="percentile-row"><span>p95</span><strong>${p95} ms</strong></div><div class="percentile-row"><span>p99</span><strong>${p99} ms</strong></div>
            <div class="callout">Sampled estimate compared with exact sorting: p95 exact is <strong>${exactP95} ms</strong> (${Math.abs(p95 - exactP95)} ms absolute error).</div>
          </section>
          <section class="panel"><div class="panel-head"><div><h2>Recent activity</h2><p>Anonymous IDs; no real customer data.</p></div><span class="panel-chip">LIVE</span></div><div class="event-list">${recent.map(eventRow).join("") || `<div class="empty-state">Activity will show up here.</div>`}</div></section>
        </div>
      </div>
      <div class="section-title-row"><h2>Windowing & approximation notes</h2><span class="result-meta">Synthetic event replay · ${state.events.length.toLocaleString("en-IN")} total events retained</span></div>
      <div class="two-column"><section class="panel"><h2>What this view demonstrates</h2><p class="page-subtitle" style="margin-top:9px">Events are timestamped, user IDs are anonymous and synthetic, and only the trailing 60-minute window contributes to these counters. The HyperLogLog sketch (64 registers) estimates distinct visitors; this small demo cohort makes the exact answer easy to compare. Percentiles use a bounded deterministic sample, so the approximation and its error are visible rather than hidden.</p></section><section class="panel"><h2>Try it yourself</h2><p class="page-subtitle" style="margin-top:9px">Search for a product, open a detail, or add an in-stock item to your bag. ${apiAvailable ? "Actions write events to your local SQLite backend, and data persists across reloads." : "Actions write local events and persist in browser storage."}</p><button class="subtle-link" data-page="search" style="padding:12px 0 0">Go explore the catalogue →</button></section></div>`;
  }

  function eventRow(event) {
    const typeLabels = { search: ["⌕", "Searched", event.query || "Product catalogue"], view: ["◉", "Viewed", productTitle(event.productId)], purchase: ["↗", "Added to bag", productTitle(event.productId)] };
    const info = typeLabels[event.type] || ["·", event.type, ""];
    return `<div class="event-row"><span class="event-icon">${info[0]}</span><div class="event-copy"><strong>${escapeHtml(info[1])} · ${escapeHtml(info[2])}</strong><span>${new Date(event.at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })} · ${escapeHtml(event.userId)}</span></div><span class="event-type">${escapeHtml(event.type)}</span></div>`;
  }

  function productTitle(id) {
    const product = state.products.find(item => item.id === id);
    return product ? product.title : "Product";
  }

  function renderLab() {
    const products = state.products;
    const exactUsers = new Set(state.events.map(event => event.userId)).size;
    const approxUsers = hyperLogLog(state.events.map(event => event.userId));
    const latency = state.events.map(event => event.latency || 0);
    const approxP95 = approximateQuantile(latency, .95), exactP95 = exactQuantile(latency, .95);
    const sampleQuery = "coding laptop";
    const rangeCount = rangeQuery(products, 0, 60000).length;
    const categoryCount = categoryPathQuery(products, "Electronics").length;
    const needle = "wireless";
    const substringCount = substringLookup(needle, products).length;
    const bloom = bloomFilter(products);
    products.forEach(product => bloom.add(product.id));
    const falsePositive = bloom.has("MW-NOT-REAL-999");
    const duplicateCount = findDuplicates(products, 1000).length;
    const minHashAccuracy = duplicateCount ? `${duplicateCount} approximate pairs` : "No candidates above the review threshold";
    const response = runSearch(false);
    return `
      <div class="page-heading"><div><div class="eyebrow">OPEN THE BLACK BOX</div><h1>Algorithms, with receipts.</h1><p class="page-subtitle">Same catalogue, real measurements. Inspect the trade-offs behind the prototype.</p></div><div class="heading-side-note"><strong>${products.length.toLocaleString("en-IN")} products</strong>deterministic local dataset</div></div>
      <div class="algorithm-grid">
        <article class="algorithm-card"><div class="algorithm-card-top"><h3>Exact range + category paths</h3><span class="complexity">O(log n + k)</span></div><p>Price range uses a sorted index and binary search. Category paths use prefix matching, so a parent such as “Electronics” includes its descendants.</p><div class="algorithm-result">Under ₹60,000: <strong>${rangeCount.toLocaleString("en-IN")} products</strong> · Electronics path: <strong>${categoryCount.toLocaleString("en-IN")}</strong></div></article>
        <article class="algorithm-card"><div class="algorithm-card-top"><h3>Substring index</h3><span class="complexity">TRIGRAM → VERIFY</span></div><p>Three-character postings narrow the candidate set; a final exact substring check prevents false matches from the index.</p><div class="algorithm-result">“${needle}” matched <strong>${substringCount.toLocaleString("en-IN")} products</strong> after candidate verification.</div></article>
        <article class="algorithm-card"><div class="algorithm-card-top"><h3>Bloom membership prefilter</h3><span class="complexity">NO FALSE NEGATIVES</span></div><p>A compact, in-memory Bloom filter tests product membership before ranking. Positive checks still need an exact lookup because false positives are possible.</p><div class="algorithm-result">${products.length} IDs · <strong>${bloom.bits.toLocaleString("en-IN")} bits</strong> · ${bloom.hashes} hash probes · unknown ID test: <strong>${falsePositive ? "possible false positive" : "correctly rejected"}</strong></div></article>
        <article class="algorithm-card"><div class="algorithm-card-top"><h3>Near duplicates · MinHash</h3><span class="complexity">48-PERMUTATION SKETCH</span></div><p>MinHash estimates Jaccard similarity to propose review candidates. Similarity is evidence for a human review, never an automatic merge decision.</p><div class="algorithm-result">Catalogue scan: <strong>${minHashAccuracy}</strong> among the first 100 rows.</div></article>
        <article class="algorithm-card"><div class="algorithm-card-top"><h3>Distinct visitors · HyperLogLog</h3><span class="complexity">64 REGISTERS</span></div><p>HLL trades exact distinctness for a compact sketch. On a small cohort, compare its estimate to the exact set count; error is data-dependent.</p><div class="algorithm-result">Estimated <strong>${approxUsers}</strong> · exact <strong>${exactUsers}</strong> · absolute error <strong>${Math.abs(approxUsers - exactUsers)}</strong>.</div></article>
        <article class="algorithm-card"><div class="algorithm-card-top"><h3>Latency quantiles</h3><span class="complexity">BOUNDED SAMPLE</span></div><p>Approximate p95 uses a sample capped at 5,000 values. The demo has fewer events, so the measured approximation can be checked against exact sorting.</p><div class="algorithm-result">Approx p95 <strong>${approxP95} ms</strong> · exact p95 <strong>${exactP95} ms</strong> · absolute error <strong>${Math.abs(approxP95 - exactP95)} ms</strong>.</div></article>
        <article class="algorithm-card"><div class="algorithm-card-top"><h3>Lexical + vector retrieval</h3><span class="complexity">BM25 + COSINE</span></div><p>Expanded query terms feed BM25-style lexical scoring and deterministic 48-dimensional feature vectors. A weighted hybrid score reranks the price/category candidate set.</p><div class="algorithm-result">“${sampleQuery}” · <strong>${response.total.toLocaleString("en-IN")} eligible matches</strong> · Top: <strong>${escapeHtml(response.results[0]?.product.title || "No match")}</strong>.</div></article>
        <article class="algorithm-card"><div class="algorithm-card-top"><h3>Version-aware result cache</h3><span class="complexity">CATALOGUE EPOCH</span></div><p>Search results are cached by normalized query, range, category, and catalogue version. Inventory/import writes advance the epoch, so stale results cannot match the new key.</p><div class="algorithm-result">Current cache entries: <strong>${searchCache.size}</strong> · catalogue epoch: <strong>v${state.catalogueVersion}</strong>.</div></article>
      </div>
      <div class="section-title-row"><h2>Local shard & replica experiment</h2><span class="result-meta">Simulated partitions · no network or external services</span></div>
      <div class="two-column">
        <section class="panel"><div class="panel-head"><div><h2>Partition the catalogue</h2><p>Compare a full scan with four deterministic local shards.</p></div><span class="panel-chip">CONTROLLED DEMO</span></div>
          <div class="lab-controls"><label>Partition by <select id="shard-key"><option value="category">Category</option><option value="id">Product ID hash</option></select></label><label>Replicas <select id="replica-count"><option value="1">1 replica</option><option value="2">2 replicas</option><option value="3">3 replicas</option></select></label><button class="primary-button experiment-button" id="run-shard">Run experiment</button></div>
          <div class="lab-output" id="shard-output"><div class="output-label">READY WHEN YOU ARE</div>Work is split across four simulated shards; replica copies are counted separately from unique catalogue records.</div>
          <div class="callout"><strong>Interpretation:</strong> wall-clock timings at this scale are noisy and dominated by JavaScript/runtime overhead. Treat them as a reproducible local exercise, not a production benchmark. Product version increments model optimistic concurrency.</div>
        </section>
        <section class="panel"><div class="panel-head"><div><h2>Compare scan costs</h2><p>Current browser run, same search and data.</p></div><span class="panel-chip">${products.length.toLocaleString("en-IN")} ROWS</span></div>
          <div class="benchmark-row"><span>Full scan</span><div class="benchmark-bar"><span style="width:100%"></span></div><strong>O(n)</strong></div>
          <div class="benchmark-row"><span>Price index</span><div class="benchmark-bar"><span style="width:38%"></span></div><strong>O(log n)</strong></div>
          <div class="benchmark-row"><span>Substring</span><div class="benchmark-bar"><span style="width:62%"></span></div><strong>O(candidates)</strong></div>
          <div class="callout">These bars describe <strong>asymptotic work</strong>, not measured speed. Run the shard experiment for browser timings and compare using multiple trials.</div>
        </section>
      </div>
      <div class="section-title-row"><h2>Ranking & responsible use</h2></div>
      <div class="two-column"><section class="panel"><h2>Hybrid score and reranking</h2><p class="page-subtitle" style="margin-top:9px">The teaching reranker combines normalized BM25-style lexical relevance, cosine similarity over deterministic 48-dimensional feature vectors, original-query term coverage, and small title/category intent boosts. Filters run first; ranking only sees eligible candidates. There are no learned or externally fetched embeddings. This feature-vector model is a baseline—not a substitute for an evaluated embedding model.</p></section><section class="panel"><h2>Data and evaluation boundaries</h2><p class="page-subtitle" style="margin-top:9px">Sample products, queries and events are generated locally. No payment processing, customer data or paid APIs are used. Retrieval quality should be evaluated on held-out judged queries; this prototype deliberately exposes the scoring components for that follow-up.</p></section></div>`;
  }

  function renderPage() {
    const content = document.getElementById("app-content");
    const crumb = document.getElementById("page-crumb");
    const names = { search: "Product search", inventory: "Catalogue", analytics: "Analytics", lab: "Algorithm lab" };
    crumb.textContent = names[activePage];
    content.innerHTML = activePage === "search" ? renderSearch() : activePage === "inventory" ? renderInventory() : activePage === "analytics" ? renderAnalytics() : renderLab();
    bindPageEvents();
    if (activePage === "analytics") drawActivityChart();
  }

  function drawActivityChart() {
    const canvas = document.getElementById("activity-chart");
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.max(1, Math.round(rect.width * ratio));
    canvas.height = Math.max(1, Math.round(rect.height * ratio));
    const context = canvas.getContext("2d");
    context.scale(ratio, ratio);
    const width = rect.width, height = rect.height;
    const padding = { left: 30, right: 9, top: 13, bottom: 26 };
    const points = 12, now = Date.now(), windowStart = now - 60 * 60000;
    const seriesA = new Array(points).fill(0), seriesB = new Array(points).fill(0);
    state.events.filter(event => event.at >= windowStart).forEach(event => {
      const index = Math.min(points - 1, Math.floor((event.at - windowStart) / (60 * 60000 / points)));
      if (event.type === "search") seriesA[index]++;
      else seriesB[index]++;
    });
    const maximum = Math.max(4, ...seriesA, ...seriesB) * 1.18;
    context.font = "9px DM Sans, sans-serif";
    context.fillStyle = "#99a0ad";
    context.strokeStyle = "#eef0f4";
    context.lineWidth = 1;
    for (let i = 0; i <= 3; i++) {
      const y = padding.top + (height - padding.top - padding.bottom) * i / 3;
      context.beginPath(); context.moveTo(padding.left, y); context.lineTo(width - padding.right, y); context.stroke();
      context.fillText(String(Math.round(maximum * (1 - i / 3))), 3, y + 3);
    }
    for (let i = 0; i < 4; i++) {
      const x = padding.left + (width - padding.left - padding.right) * i / 3;
      const date = new Date(windowStart + i * 20 * 60000);
      context.fillText(date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }), x - 18, height - 6);
    }
    function drawLine(values, color, fill) {
      const chartWidth = width - padding.left - padding.right, chartHeight = height - padding.top - padding.bottom;
      const coords = values.map((value, index) => ({ x: padding.left + chartWidth * index / (points - 1), y: padding.top + chartHeight * (1 - value / maximum) }));
      context.beginPath();
      coords.forEach((point, index) => index ? context.lineTo(point.x, point.y) : context.moveTo(point.x, point.y));
      context.strokeStyle = color; context.lineWidth = 2; context.stroke();
      context.beginPath(); context.moveTo(coords[0].x, height - padding.bottom);
      coords.forEach(point => context.lineTo(point.x, point.y));
      context.lineTo(coords[coords.length - 1].x, height - padding.bottom); context.closePath();
      context.fillStyle = fill; context.fill();
    }
    drawLine(seriesA, "#6e60d8", "rgba(110,96,216,.08)");
    drawLine(seriesB, "#43b995", "rgba(67,185,149,.08)");
  }

  function bindPageEvents() {
    document.querySelectorAll("[data-page]").forEach(button => button.addEventListener("click", () => navigate(button.dataset.page)));
    const form = document.getElementById("search-form");
    if (form) {
      document.getElementById("category-filter").addEventListener("change", event => {
        currentSearch.category = event.target.value;
        if (apiAvailable) searchBackend().catch(error => showToast(`Search failed: ${error.message}`));
        else renderPage();
      });
      document.getElementById("budget-filter").addEventListener("change", event => {
        currentSearch.maxPrice = event.target.value === "all" ? Number.MAX_SAFE_INTEGER : Number(event.target.value);
        if (apiAvailable) searchBackend().catch(error => showToast(`Search failed: ${error.message}`));
        else renderPage();
      });
      form.addEventListener("submit", event => {
        event.preventDefault();
        currentSearch.query = document.getElementById("query-input").value;
        if (apiAvailable) searchBackend().catch(error => showToast(`Search failed: ${error.message}`));
        else {
          runSearch(true);
          renderPage();
        }
      });
    }
    document.querySelectorAll("[data-purchase]").forEach(button => button.addEventListener("click", async () => {
      const product = state.products.find(item => item.id === button.dataset.purchase);
      if (!product || product.stock < 1) return showToast("That item is out of stock.");
      if (apiAvailable) {
        try {
          const updated = await apiRequest(`/api/products/${encodeURIComponent(product.id)}/purchase`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ userId: state.visitorId })
          });
          Object.assign(product, updated);
          product.updatedAt = Date.parse(updated.updatedAt) || Date.now();
          state.catalogueVersion++;
          state.events.push({ id: `api-${Date.now()}`, type: "purchase", at: Date.now(), userId: state.visitorId, productId: product.id, latency: 0 });
          refreshSearchAfterCatalogueChange();
          saveState();
          if (activePage === "search") await searchBackend(false);
          else renderPage();
          showToast(`${product.title} added to your bag.`);
          return;
        } catch (error) {
          showToast(`Purchase failed: ${error.message}`);
          return;
        }
      }
      product.stock--; product.version++; product.updatedAt = Date.now(); state.catalogueVersion++;
      searchCache.clear(); addEvent({ type: "purchase", productId: product.id });
      renderPage(); showToast(`${product.title} added to your bag.`);
    }));
    document.querySelectorAll("[data-view-product]").forEach(button => button.addEventListener("click", () => {
      const product = state.products.find(item => item.id === button.dataset.viewProduct);
      if (product) { addEvent({ type: "view", productId: product.id }); showToast(`${product.title} · ${product.description}`); }
    }));
    document.querySelectorAll("[data-stock]").forEach(button => button.addEventListener("click", async () => {
      const product = state.products.find(item => item.id === button.dataset.stock);
      if (!product) return;
      const delta = Number(button.dataset.delta);
      const next = product.stock + delta;
      if (next < 0) return showToast("Stock cannot be lower than zero.");
      if (apiAvailable) {
        try {
          const updated = await apiRequest(`/api/products/${encodeURIComponent(product.id)}/stock`, {
            method: "PATCH",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ delta, expected_version: product.version })
          });
          Object.assign(product, updated);
          product.updatedAt = Date.parse(updated.updatedAt) || Date.now();
          state.catalogueVersion++;
          refreshSearchAfterCatalogueChange();
          saveState();
          if (activePage === "search") await searchBackend(false);
          else renderPage();
          showToast(`${product.id} updated to version ${product.version}.`);
        } catch (error) {
          showToast(`Stock update failed: ${error.message}`);
        }
        return;
      }
      product.stock = next; product.version++; product.updatedAt = Date.now(); state.catalogueVersion++;
      searchCache.clear(); saveState(); renderPage(); showToast(`${product.id} updated to version ${product.version}.`);
    }));
    document.querySelectorAll("[data-catalog-page]").forEach(button => button.addEventListener("click", () => { currentPage = Number(button.dataset.catalogPage); renderPage(); }));
    const inventoryQuery = document.getElementById("inventory-query");
    if (inventoryQuery) inventoryQuery.addEventListener("input", () => { currentPage = 1; const cursor = inventoryQuery.selectionStart; renderPage(); const next = document.getElementById("inventory-query"); next.focus(); next.setSelectionRange(cursor, cursor); });
    const substringButton = document.getElementById("substring-demo");
    if (substringButton) substringButton.addEventListener("click", async () => {
      const value = document.getElementById("inventory-query").value.trim();
      if (value.length < 3) return showToast("Enter at least 3 characters for trigram lookup.");
      try {
        const total = apiAvailable
          ? (await apiRequest(`/api/substring?q=${encodeURIComponent(value)}`)).total
          : substringLookup(value, state.products).length;
        showToast(`Trigram lookup found ${total.toLocaleString("en-IN")} exact substring match${total === 1 ? "" : "es"}.`);
      } catch (error) {
        showToast(`Substring lookup failed: ${error.message}`);
      }
    });
    const chooseFile = document.getElementById("choose-import");
    if (chooseFile) chooseFile.addEventListener("click", () => document.getElementById("import-file").click());
    const fileInput = document.getElementById("import-file");
    if (fileInput) fileInput.addEventListener("change", async () => {
      const file = fileInput.files && fileInput.files[0];
      if (!file) return;
      try { await importJson(await file.text()); } catch (error) { showToast(`Import failed: ${error.message}`); }
      fileInput.value = "";
    });
    const pasteImport = document.getElementById("paste-import");
    if (pasteImport) pasteImport.addEventListener("click", openImportModal);
    const shardButton = document.getElementById("run-shard");
    if (shardButton) shardButton.addEventListener("click", runShardExperiment);
    const windowSelect = document.getElementById("window-select");
    if (windowSelect) windowSelect.addEventListener("change", () => renderPage());
  }

  function navigate(page) {
    if (!["search", "inventory", "analytics", "lab"].includes(page)) return;
    activePage = page;
    document.querySelectorAll(".nav-link").forEach(link => link.classList.toggle("active", link.dataset.page === page));
    renderPage();
  }

  function openImportModal() {
    const backdrop = document.createElement("div");
    backdrop.className = "modal-backdrop";
    backdrop.innerHTML = `<section class="modal" role="dialog" aria-modal="true" aria-labelledby="import-title"><h2 id="import-title">Import products</h2><p>Paste a JSON array of products. Required fields: title, description, category, price and stock. Data is sent only to this locally running app.</p><textarea id="import-json" placeholder='[{"title":"Example product","description":"A useful product.","category":"Home / Workspace","price":1999,"stock":12}]'></textarea><div class="modal-actions"><button class="secondary-button" id="cancel-import">Cancel</button><button class="primary-button" id="submit-import">Validate & import</button></div></section>`;
    document.body.appendChild(backdrop);
    const textarea = backdrop.querySelector("#import-json");
    textarea.focus();
    backdrop.querySelector("#cancel-import").addEventListener("click", () => backdrop.remove());
    backdrop.addEventListener("click", event => { if (event.target === backdrop) backdrop.remove(); });
    backdrop.querySelector("#submit-import").addEventListener("click", async () => {
      try { await importJson(textarea.value); backdrop.remove(); } catch (error) { showToast(`Import failed: ${error.message}`); }
    });
  }

  async function importJson(text) {
    let imported;
    try { imported = JSON.parse(text); } catch { throw new Error("invalid JSON syntax"); }
    if (!Array.isArray(imported) || !imported.length) throw new Error("provide a non-empty JSON array");
    if (imported.length > 5000) throw new Error("the local import limit is 5,000 products at a time");
    const required = ["title", "description", "category", "price", "stock"];
    const clean = imported.map((item, index) => {
      if (!item || typeof item !== "object" || Array.isArray(item)) throw new Error(`row ${index + 1} must be a product object`);
      const missing = required.filter(key => item[key] === undefined || item[key] === null || item[key] === "");
      if (missing.length) throw new Error(`row ${index + 1} is missing ${missing.join(", ")}`);
      if (typeof item.title !== "string" || typeof item.description !== "string" || typeof item.category !== "string") throw new Error(`row ${index + 1} title, description and category must be text`);
      const price = Number(item.price), stock = Number(item.stock);
      if (!Number.isFinite(price) || price < 0 || !Number.isInteger(stock) || stock < 0) throw new Error(`row ${index + 1} price must be non-negative and stock a non-negative integer`);
      return { ...item, title: item.title.trim(), description: item.description.trim(), category: item.category.trim(), price: Math.round(price), stock };
    });
    if (apiAvailable) {
      try {
        const result = await apiRequest("/api/products/import", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ products: clean })
        });
        await syncBackendCatalogue();
        refreshSearchAfterCatalogueChange();
        saveState();
        currentPage = 1;
        renderPage();
        showToast(`Imported ${result.added.length} product${result.added.length === 1 ? "" : "s"}; skipped ${result.skipped.length} duplicate${result.skipped.length === 1 ? "" : "s"}.`);
        return result.added.length;
      } catch (error) {
        throw new Error(error.message);
      }
    }
    const existing = new Set(state.products.map(product => `${product.title.toLowerCase()}|${product.category.toLowerCase()}`));
    const now = Date.now();
    const originalCount = state.products.length;
    clean.forEach((item, index) => {
      const key = `${item.title.toLowerCase()}|${item.category.toLowerCase()}`;
      if (existing.has(key)) return;
      existing.add(key);
      state.products.push({
        ...item, id: `MW-${String(state.products.length + 1).padStart(4, "0")}`,
        emoji: item.emoji || EMOJIS[index % EMOJIS.length], tone: item.tone || PALETTE[index % PALETTE.length],
        version: 1, updatedAt: now
      });
    });
    state.catalogueVersion++;
    searchCache.clear(); saveState(); currentPage = 1; renderPage();
    const added = state.products.length - originalCount;
    showToast(`Imported ${added} product${added === 1 ? "" : "s"}; catalogue is now v${state.catalogueVersion}.`);
    return added;
  }

  function runShardExperiment() {
    const key = document.getElementById("shard-key").value;
    const replicaCount = Number(document.getElementById("replica-count").value);
    const products = state.products;
    const startedScan = performance.now();
    const scanResult = products.filter(product => product.price <= Number(currentSearch.maxPrice));
    const scanTime = performance.now() - startedScan;
    const shards = Array.from({ length: 4 }, () => []);
    const categoryShards = new Map([...new Set(products.map(product => product.category))].sort().map((category, index) => [category, index % shards.length]));
    const startedShard = performance.now();
    products.forEach(product => {
      const shard = key === "category" ? categoryShards.get(product.category) : hashToken(product.id, 4);
      shards[shard].push(product);
    });
    const shardResults = shards.map(shard => shard.filter(product => product.price <= Number(currentSearch.maxPrice)));
    const shardTime = performance.now() - startedShard;
    const merged = shardResults.flat();
    const scanIds = scanResult.map(product => product.id).sort();
    const shardIds = merged.map(product => product.id).sort();
    const correct = shardIds.length === scanIds.length && shardIds.every((id, index) => id === scanIds[index]);
    const counts = shards.map(shard => shard.length);
    const output = document.getElementById("shard-output");
    output.innerHTML = `<div class="output-label">EXPERIMENT COMPLETE · ${key.toUpperCase()} PARTITION</div>
      Catalogue rows: ${products.length.toLocaleString("en-IN")} · Shards: [${counts.join(", ")}] · Replica copies: ${(products.length * (replicaCount - 1)).toLocaleString("en-IN")}<br>
      Full-scan filter: <strong>${scanTime.toFixed(3)} ms</strong> · Shard, filter & merge: <strong>${shardTime.toFixed(3)} ms</strong><br>
      Result parity: <strong>${correct ? "PASS — identical ordered product IDs" : "FAIL — investigate partition/merge logic"}</strong><br>
      Simulated replicas: ${replicaCount} · Expected write copies per update: <strong>${replicaCount}</strong>`;
  }

  function showHelp() {
    const backdrop = document.createElement("div");
    backdrop.className = "modal-backdrop";
    backdrop.innerHTML = `<section class="modal" role="dialog" aria-modal="true" aria-labelledby="help-title"><h2 id="help-title">About this prototype</h2><p>Smart Marketplace Search and Real-Time Analytics System is a local teaching prototype. It includes a deterministic 1,000-product catalogue, synthetic event replay, hybrid retrieval, inventory versioning, approximate sketches and a shard experiment.</p><p><strong>${apiAvailable ? "The Flask and SQLite backend runs locally." : "Everything runs in your browser."}</strong> ${apiAvailable ? "Search events, inventory updates and imported products persist in the local database." : "Search events, inventory updates and imported products persist in browser storage."} Use the reset button in the sidebar to restore the original sample data.</p><div class="modal-actions"><button class="primary-button" id="close-help">Got it</button></div></section>`;
    document.body.appendChild(backdrop);
    backdrop.querySelector("#close-help").addEventListener("click", () => backdrop.remove());
    backdrop.addEventListener("click", event => { if (event.target === backdrop) backdrop.remove(); });
  }

  document.querySelectorAll(".nav-link").forEach(link => link.addEventListener("click", () => navigate(link.dataset.page)));
  document.getElementById("reset-data").addEventListener("click", async () => {
    if (!window.confirm("Reset the catalogue, sample events and imported products to the original demo data?")) return;
    if (apiAvailable) {
      try {
        await apiRequest("/api/reset", { method: "POST" });
        const eventPayload = await apiRequest("/api/events?limit=12000");
        await syncBackendCatalogue();
        state.events = eventPayload.events.map(event => ({ ...event, at: Date.parse(event.at) || Date.now() }));
        currentSearch = { query: "lightweight laptop for programming", maxPrice: 60000, category: "all" };
        apiSearchResult = null;
        searchCache.clear();
        currentPage = 1;
        saveState();
        await searchBackend(false);
        showToast("Demo data restored.");
      } catch (error) {
        showToast(`Reset failed: ${error.message}`);
      }
      return;
    }
    localStorage.removeItem(STORAGE_KEY);
    state = loadState(); searchCache.clear(); currentPage = 1;
    currentSearch = { query: "lightweight laptop for programming", maxPrice: 60000, category: "all" };
    apiSearchResult = null;
    renderPage(); showToast("Demo data restored.");
  });
  document.getElementById("help-button").addEventListener("click", showHelp);
  window.addEventListener("resize", () => { if (activePage === "analytics") drawActivityChart(); });
  window.addEventListener("keydown", event => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      if (activePage !== "search") navigate("search");
      const input = document.getElementById("query-input");
      if (input) input.focus();
    }
    if (event.key === "Escape") document.querySelector(".modal-backdrop")?.remove();
  });

  saveState();
  updateConnectionStatus();
  renderPage();
  connectToBackend();
})();
