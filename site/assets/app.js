(function () {
  const CATEGORIES = [
    ["hr", "HR / People"],
    ["marketing", "Marketing / Digital marketing / Social"],
    ["education", "Education / Teaching"],
    ["admin", "Admin / Customer support"],
    ["data", "Data / Analytics"],
    ["design", "Design"],
    ["software", "Software"],
    ["other", "Other"],
  ];
  const CATEGORY_LABEL = Object.fromEntries(CATEGORIES);
  const LEVELS = [
    ["internship", "Internship"],
    ["entry", "Entry level / Graduate"],
    ["junior", "Junior"],
    ["mid", "Mid-level"],
    ["senior", "Senior"],
    ["lead", "Lead / Manager & above"],
    ["unspecified", "Not specified"],
  ];
  const LEVEL_LABEL = Object.fromEntries(LEVELS);
  const SECTION_PATH = {
    "articles-posts": "articles/",
    videos: "videos/",
    books: "books/",
    humor: "humour/",
    "job-boards": "job-boards/",
    "job-boards-aggregators": "aggregators/",
    housing: "housing/",
    "relocation-incentives": "relocation/",
    interviewing: "interviewing/",
    events: "events/",
    newsletters: "newsletters/",
    podcasts: "podcasts/",
    companies: "companies/",
    qa: "qa/",
    communities: "communities/",
    conferences: "conferences/",
    tools: "tools/",
    "law-finance": "law/",
    others: "others/",
  };
  const SOURCE_LABEL = {
    remotive: "Remotive",
    remoteok: "Remote OK",
    wwr: "We Work Remotely",
    workingnomads: "Working Nomads",
    jobicy: "Jobicy",
    himalayas: "Himalayas",
    arbeitnow: "Arbeitnow",
    company: "Company career pages",
  };
  const BOARD_SOURCES = new Set(["remotive", "wwr", "workingnomads"]);
  const AGGREGATOR_SOURCES = new Set(["remoteok"]);
  const CONTENT_SECTIONS = new Set(["articles-posts", "newsletters", "podcasts", "videos"]);

  function siteBase() {
    const script = document.querySelector("script[src*='app.js']");
    if (!script) return "";
    return new URL(script.src).pathname.replace(/\/assets\/app\.js$/, "");
  }

  function href(path) {
    const root = siteBase();
    if (!path) return root + "/";
    return root + "/" + String(path).replace(/^\//, "");
  }

  function esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[char]));
  }

  function safeUrl(url) {
    try {
      const parsed = new URL(url, location.origin);
      if (parsed.protocol === "http:" || parsed.protocol === "https:") return parsed.href;
    } catch (error) {
      return "#";
    }
    return "#";
  }

  async function fetchJson(path) {
    const response = await fetch(href(path), { cache: "no-cache" });
    if (!response.ok) throw new Error("Could not load " + path + " (" + response.status + ")");
    return response.json();
  }

  function formatWhen(iso) {
    if (!iso) return "Date not listed";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "Date not listed";
    return new Intl.DateTimeFormat("en-GB", {
      day: "numeric",
      month: "short",
      year: "numeric",
      timeZone: "Europe/London",
    }).format(date);
  }

  function formatUpdated(iso) {
    if (!iso) return "not yet";
    const date = new Date(iso);
    if (Number.isNaN(date.getTime())) return "not yet";
    return new Intl.DateTimeFormat("en-GB", {
      day: "numeric",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
      timeZone: "Europe/London",
      timeZoneName: "short",
    }).format(date);
  }

  function sectionHref(id) {
    if (SECTION_PATH[id]) return href(SECTION_PATH[id]);
    return href("s/") + "?id=" + encodeURIComponent(id);
  }

  function companyHref(slug) {
    if (!slug || !/^[a-z0-9-]+$/.test(slug)) return "";
    return href("company/") + "?c=" + slug;
  }

  document.addEventListener("DOMContentLoaded", init);

  async function init() {
    const app = document.getElementById("app");
    const page = document.body.dataset.page || "home";
    try {
      if (page === "home") {
        const [meta, catalog] = await Promise.all([
          fetchJson("data/meta.json"),
          fetchJson("data/catalog.json"),
        ]);
        await renderHome(app, meta, catalog);
      } else if (page === "jobs") {
        const [meta, data] = await Promise.all([
          fetchJson("data/meta.json"),
          fetchJson("data/jobs.json"),
        ]);
        await renderJobs(app, meta, data);
      } else if (page === "companies") {
        const [meta, data] = await Promise.all([
          fetchJson("data/meta.json"),
          fetchJson("data/companies.json"),
        ]);
        await renderCompanies(app, meta, data);
      } else if (page === "company") {
        await renderCompany(app);
      } else {
        await renderSection(app);
      }
    } catch (error) {
      app.innerHTML = "<p class='error'>" + esc(error.message || "The latest data could not be loaded.") + "</p>";
    }
  }

  function stampUpdated(meta) {
    const label = formatUpdated(meta && meta.updatedAt);
    document.querySelectorAll("[data-updated]").forEach((node) => {
      node.textContent = label;
      if (meta && meta.updatedAt) node.setAttribute("datetime", meta.updatedAt);
    });
  }

  function shell(meta, page, inner) {
    stampUpdated(meta);
    const stale = (meta.sources || []).filter((source) => source.status === "stale" || source.status === "error");
    const banner = stale.length
      ? "<p class='note'>Some feeds did not refresh. Those sections are still showing the last successful copy.</p>"
      : "";
    return banner + inner;
  }

  function footer(meta) {
    const credits = [
      ["Remotive", "https://remotive.com/"],
      ["Remote OK", "https://remoteok.com/"],
      ["We Work Remotely", "https://weworkremotely.com/"],
      ["Working Nomads", "https://www.workingnomads.com/jobs"],
      ["Jobicy", "https://jobicy.com/"],
      ["Himalayas", "https://himalayas.app/"],
      ["Arbeitnow", "https://www.arbeitnow.com/"],
      ["Arbeitnow UK", "https://www.arbeitnow.co.uk/"],
    ];
    const items = credits.map(([name, url]) => (
      "<li><a href='" + esc(safeUrl(url)) + "'>" + esc(name) + "</a></li>"
    )).join("");
    const sections = Object.entries(SECTION_PATH).map(([id, path]) => (
      "<li><a href='" + esc(href(path)) + "'>" + esc(titleFor(id)) + "</a></li>"
    )).join("");
    return (
      "<footer class='site-footer'><div class='wrap'>" +
      "<p>Job listings stay on their original sites. Apply buttons use the link each public feed asks us to show, and the source is named on every role.</p>" +
      "<ul class='footer-links'>" + items + "</ul>" +
      "<p>The directory is taken from <a href='https://github.com/lukasz-madon/awesome-remote-job'>awesome-remote-job</a> by Lukasz Madon, dedicated to the public domain under <a href='https://creativecommons.org/publicdomain/zero/1.0/'>CC0</a>. Company openings are read from public Greenhouse, Lever, Ashby, Workable, Breezy, SmartRecruiters, Recruitee, and Personio job boards.</p>" +
      "<p>This is a static site. A scheduled refresh reads the upstream list and the feeds every 6 hours. No account, and no ad tracking.</p>" +
      "<ul class='footer-links'>" + sections + "</ul>" +
      "<p>Last updated <time datetime='" + esc(meta.updatedAt || "") + "'>" + esc(formatUpdated(meta.updatedAt)) + "</time>.</p>" +
      "</div></footer>"
    );
  }

  function titleFor(id) {
    const names = {
      "articles-posts": "Articles & posts",
      videos: "Videos",
      books: "Books",
      humor: "Humour",
      "job-boards": "Job boards",
      "job-boards-aggregators": "Aggregators",
      housing: "Housing",
      "relocation-incentives": "Relocation",
      interviewing: "Interviewing",
      events: "Events",
      newsletters: "Newsletters",
      podcasts: "Podcasts",
      companies: "Companies",
      qa: "Q&A",
      communities: "Communities",
      conferences: "Conferences",
      tools: "Tools",
      "law-finance": "Law & finance",
      others: "Others",
    };
    return names[id] || id;
  }

  async function renderHome(app, meta, catalog) {
    const sections = catalog.sections || [];
    const highlights = meta.highlights || [];
    const cards = [
      ["hr", "People, recruiting, and HR operations."],
      ["marketing", "Marketing, content, social, and brand."],
      ["education", "Teaching, tutoring, and student admin."],
      ["admin", "Administration and customer support."],
    ].map(([id, text]) => (
      "<a class='card cat-card' href='" + esc(href("jobs/") + "?category=" + id) + "'>" +
      "<strong>" + esc(CATEGORY_LABEL[id]) + "</strong><span class='muted'>" + esc(text) + "</span></a>"
    )).join("");
    const directory = sections.map((section) => (
      "<a class='card cat-card' href='" + esc(sectionHref(section.id)) + "'>" +
      "<strong>" + esc(section.title) + "</strong>" +
      "<span class='muted'>" + esc(String(section.entryCount)) + " links</span></a>"
    )).join("");
    const latest = highlights.length
      ? "<ul class='jobs'>" + highlights.map(jobCard).join("") + "</ul>"
      : "<p>Live roles will show here after the first refresh.</p>";
    app.innerHTML = shell(meta, "home",
      "<section class='hero'>" +
      "<h1>Remote jobs, kept current.</h1>" +
      "<p class='lede'>A phone-friendly hub of live remote roles and the classic remote-work directory. It leans toward HR, marketing, digital marketing, education, teaching, and student admin, including roles you can do from the UK.</p>" +
      "<form class='search panel' action='" + esc(href("jobs/")) + "' method='get'>" +
      "<label for='q'>Search roles, companies, or places</label>" +
      "<input id='q' name='q' type='search' placeholder='Marketing manager, tutor, student support'>" +
      "<div class='actions'><button type='submit'>Search jobs</button>" +
      "<a class='button secondary' href='" + esc(href("jobs/") + "?region=uk") + "'>Open from the UK</a></div>" +
      "</form></section>" +
      "<section class='stats' aria-label='Snapshot'>" +
      stat(meta.jobCount, "live roles") +
      stat(meta.companiesWithOpenRoles, "companies with openings") +
      stat(meta.companiesWithFeed, "companies with a jobs feed") +
      stat(meta.directoryCount, "directory links") +
      "</section>" +
      "<section><h2>Start with these roles</h2><div class='grid-2'>" + cards + "</div></section>" +
      "<section><h2>Newest matching roles</h2>" + latest +
      "<p><a class='button' href='" + esc(href("jobs/")) + "'>Browse every live role</a></p></section>" +
      "<section id='directory'><h2>The directory</h2>" +
      "<p class='muted'>Every section of the awesome-remote-job list. New entries show up on the next refresh, with no editing by hand.</p>" +
      "<div class='directory thirds'>" + directory + "</div></section>"
    );
  }

  function stat(value, label) {
    return "<div class='panel stat'><b>" + esc(value ?? "0") + "</b><span>" + esc(label) + "</span></div>";
  }

  async function renderJobs(app, meta, data) {
    const jobs = data.jobs || [];
    const sources = sourceOptions(jobs);
    app.innerHTML = shell(meta, "jobs",
      "<h1>Live remote jobs</h1>" +
      "<p class='lede'>Newest first. The same role on several boards is shown once, with a link back to each source. " +
      creditLine() + "</p>" +
      "<div class='panel'>" +
      "<label for='job-search'>Search</label>" +
      "<input id='job-search' type='search' placeholder='Title, company, or place'>" +
      "<div class='chips' role='group' aria-label='Role category'>" +
      "<button type='button' class='chip' data-category='' aria-pressed='true'>All roles</button>" +
      CATEGORIES.map(([id, label]) => (
        "<button type='button' class='chip' data-category='" + id + "' aria-pressed='false'>" + esc(label) + "</button>"
      )).join("") +
      "</div>" +
      "<p class='filter-label' id='level-label'>Experience</p>" +
      "<div class='chips' role='group' aria-labelledby='level-label' id='level-chips'>" +
      levelChipsHtml({}) +
      "</div>" +
      "<div class='filters'>" +
      "<label>Region <select id='region'>" + regionOptions() + "</select></label>" +
      "<label>Source <select id='source'><option value=''>All sources</option>" + sources + "</select></label>" +
      "<label>Posted <select id='posted'><option value='any'>Any time</option><option value='24h'>Past 24 hours</option><option value='7d'>Past 7 days</option><option value='30d'>Past 30 days</option></select></label>" +
      "<button type='button' class='secondary' id='clear'>Clear filters</button>" +
      "</div></div>" +
      "<p id='results' aria-live='polite' class='muted'></p>" +
      "<ul class='jobs' id='list'></ul>" +
      "<p><button type='button' id='more' class='secondary'>Show more</button></p>" +
      "<p class='muted'>Boards without a public feed, including Upwork and Wellfound, stay in the <a href='" + esc(href("job-boards/")) + "'>job board directory</a>. Their terms do not allow scraping, so they are links only.</p>"
    );
    const state = readJobParams();
    state.limit = 30;
    state.levels = state.levels || [];
    const search = document.getElementById("job-search");
    const region = document.getElementById("region");
    const source = document.getElementById("source");
    const posted = document.getElementById("posted");
    search.value = state.q;
    region.value = state.region;
    source.value = state.source;
    posted.value = state.posted;
    setChips(state.category);

    function paint() {
      state.q = search.value.trim();
      state.region = region.value;
      state.source = source.value;
      state.posted = posted.value;
      state.levels = normaliseLevels(state.levels);
      writeJobParams(state);
      const matched = filterJobs(jobs, state);
      paintLevelChips(jobs, state);
      document.getElementById("results").textContent = matched.length + (matched.length === 1 ? " role" : " roles");
      document.getElementById("list").innerHTML = matched.length
        ? matched.slice(0, state.limit).map(jobCard).join("")
        : "<li class='empty panel'>No roles match these filters. Clear one of them, or try a wider region.</li>";
      document.getElementById("more").hidden = state.limit >= matched.length;
    }
    document.querySelectorAll(".chip[data-category]").forEach((chip) => {
      chip.addEventListener("click", () => {
        state.category = chip.dataset.category || "";
        state.limit = 30;
        setChips(state.category);
        paint();
      });
    });
    document.getElementById("level-chips").addEventListener("click", (event) => {
      const chip = event.target.closest("[data-level]");
      if (!chip) return;
      const id = chip.dataset.level;
      if (state.levels.includes(id)) state.levels = state.levels.filter((item) => item !== id);
      else state.levels.push(id);
      state.limit = 30;
      paint();
    });
    [search, region, source, posted].forEach((input) => {
      input.addEventListener("input", () => { state.limit = 30; paint(); });
      input.addEventListener("change", () => { state.limit = 30; paint(); });
    });
    document.getElementById("clear").addEventListener("click", () => {
      state.q = "";
      state.category = "";
      state.region = "";
      state.source = "";
      state.posted = "any";
      state.levels = [];
      state.limit = 30;
      search.value = "";
      region.value = "";
      source.value = "";
      posted.value = "any";
      setChips("");
      paint();
    });
    document.getElementById("more").addEventListener("click", () => {
      state.limit += 30;
      paint();
    });
    window.addEventListener("popstate", () => {
      const next = readJobParams();
      state.q = next.q;
      state.category = next.category;
      state.region = next.region;
      state.source = next.source;
      state.posted = next.posted;
      state.levels = next.levels || [];
      search.value = state.q;
      region.value = state.region;
      source.value = state.source;
      posted.value = state.posted;
      setChips(state.category);
      paint();
    });
    paint();
  }

  function setChips(category) {
    document.querySelectorAll(".chip[data-category]").forEach((chip) => {
      chip.setAttribute("aria-pressed", String((chip.dataset.category || "") === category));
    });
  }

  function normaliseLevels(levels) {
    const chosen = new Set(levels || []);
    return LEVELS.map(([id]) => id).filter((id) => chosen.has(id));
  }

  function levelChipsHtml(counts) {
    return LEVELS.map(([id, label]) => (
      "<button type='button' class='chip' data-level='" + id + "' aria-pressed='false'>" +
      esc(label) + " <span class='count'>" + esc(String(counts[id] || 0)) + "</span></button>"
    )).join("");
  }

  function paintLevelChips(jobs, state) {
    const counts = levelCounts(jobs, state);
    document.querySelectorAll("#level-chips [data-level]").forEach((chip) => {
      const id = chip.dataset.level;
      chip.setAttribute("aria-pressed", String(state.levels.includes(id)));
      const count = chip.querySelector(".count");
      if (count) count.textContent = String(counts[id] || 0);
    });
  }

  function levelCounts(jobs, state) {
    const counts = Object.fromEntries(LEVELS.map(([id]) => [id, 0]));
    jobs.forEach((job) => {
      if (state.category && job.category !== state.category) return;
      if (!regionMatch(job, state.region)) return;
      if (state.source && !(job.sources || []).some((source) => source.id === state.source)) return;
      if (!postedMatch(job, state.posted)) return;
      const query = (state.q || "").toLowerCase();
      if (query) {
        const blob = [job.title, job.company, job.location, job.snippet].join(" ").toLowerCase();
        if (!blob.includes(query)) return;
      }
      const level = job.level || "unspecified";
      if (counts[level] !== undefined) counts[level] += 1;
    });
    return counts;
  }

  function regionOptions() {
    return [
      ["", "All regions"],
      ["uk", "Open from the UK"],
      ["worldwide", "Worldwide"],
      ["gb", "United Kingdom"],
      ["eu", "Europe"],
      ["us", "United States"],
      ["ca", "Canada"],
      ["latam", "Latin America"],
      ["apac", "Asia-Pacific"],
      ["af", "Africa"],
      ["me", "Middle East"],
      ["unknown", "Location not listed"],
    ].map(([value, label]) => "<option value='" + value + "'>" + esc(label) + "</option>").join("");
  }

  function sourceOptions(jobs) {
    const ids = new Set();
    jobs.forEach((job) => (job.sources || []).forEach((source) => ids.add(source.id)));
    return [...ids].sort().map((id) => (
      "<option value='" + esc(id) + "'>" + esc(SOURCE_LABEL[id] || id) + "</option>"
    )).join("");
  }

  function readJobParams() {
    const params = new URLSearchParams(location.search);
    return {
      q: params.get("q") || "",
      category: params.get("category") || "",
      region: params.get("region") || "",
      source: params.get("source") || "",
      posted: params.get("posted") || "any",
      levels: (params.get("level") || "").split(",").map((item) => item.trim()).filter((item) => LEVEL_LABEL[item]),
    };
  }

  function writeJobParams(state) {
    const params = new URLSearchParams();
    if (state.q) params.set("q", state.q);
    if (state.category) params.set("category", state.category);
    if (state.region) params.set("region", state.region);
    if (state.source) params.set("source", state.source);
    if (state.posted && state.posted !== "any") params.set("posted", state.posted);
    const levels = normaliseLevels(state.levels);
    if (levels.length) params.set("level", levels.join(","));
    const query = params.toString();
    const next = location.pathname + (query ? "?" + query : "");
    if (next !== location.pathname + location.search) history.replaceState(null, "", next);
  }

  function filterJobs(jobs, state) {
    const query = (state.q || "").toLowerCase();
    return jobs.filter((job) => {
      if (state.category && job.category !== state.category) return false;
      if (state.levels && state.levels.length && !state.levels.includes(job.level || "unspecified")) return false;
      if (!regionMatch(job, state.region)) return false;
      if (state.source && !(job.sources || []).some((source) => source.id === state.source)) return false;
      if (!postedMatch(job, state.posted)) return false;
      if (!query) return true;
      const blob = [job.title, job.company, job.location, job.snippet].join(" ").toLowerCase();
      return blob.includes(query);
    });
  }

  function regionMatch(job, region) {
    const regions = job.regions || [];
    if (!region) return true;
    if (region === "uk") return regions.some((item) => item === "Worldwide" || item === "United Kingdom" || item === "Europe");
    if (region === "worldwide") return regions.includes("Worldwide");
    if (region === "gb") return regions.includes("United Kingdom");
    if (region === "eu") return regions.includes("Europe");
    if (region === "us") return regions.includes("United States");
    if (region === "ca") return regions.includes("Canada");
    if (region === "latam") return regions.includes("Latin America");
    if (region === "apac") return regions.includes("Asia-Pacific");
    if (region === "af") return regions.includes("Africa");
    if (region === "me") return regions.includes("Middle East");
    if (region === "unknown") return regions.includes("Unspecified");
    return true;
  }

  function postedMatch(job, posted) {
    if (!posted || posted === "any") return true;
    if (!job.postedAt) return false;
    const then = new Date(job.postedAt).getTime();
    if (Number.isNaN(then)) return false;
    const hours = posted === "24h" ? 24 : posted === "7d" ? 168 : 720;
    return Date.now() - then <= hours * 3600 * 1000;
  }

  function jobCard(job) {
    const source = (job.sources || []).find((item) => item.url === job.applyUrl) || (job.sources || [])[0] || { name: "the listing", url: job.applyUrl };
    const others = (job.sources || []).filter((item) => item.url !== source.url);
    const companyLink = companyHref(job.companySlug);
    const company = companyLink
      ? "<a class='company-link' href='" + esc(companyLink) + "'>" + esc(job.company) + "</a>"
      : esc(job.company);
    const also = others.length
      ? "<span class='also'>Also on " + others.map((item) => (
        "<a href='" + esc(safeUrl(item.url)) + "' rel='noopener' target='_blank'>" + esc(item.name) + "</a>"
      )).join(", ") + "</span>"
      : "";
    const salary = job.salary ? "<p class='salary'>" + esc(job.salary) + "</p>" : "";
    const snippet = job.snippet ? "<p class='snippet'>" + esc(job.snippet) + "</p>" : "";
    return (
      "<li class='job'>" +
      "<div class='job-top'><span class='badges'>" + roleTag(job) + levelBadge(job) + "</span>" +
      "<time class='when' datetime='" + esc(job.postedAt || "") + "'>" + esc(formatWhen(job.postedAt)) + "</time></div>" +
      "<h3>" + esc(job.title) + "</h3>" +
      "<div class='meta'>" + company + " · " + locationHtml(job.location) + "</div>" +
      snippet + salary +
      "<div class='job-actions'><a class='button small' href='" + esc(safeUrl(job.applyUrl)) + "' rel='noopener' target='_blank'>Apply on " + esc(source.name) +
      "<span class='sr-only'> (opens in a new tab)</span></a>" + also + "</div></li>"
    );
  }

  function locationHtml(location) {
    const raw = (location || "").trim();
    if (!raw || raw === "Location not listed") return "Location not listed";
    const parts = raw.split(/\s*,\s*/).filter(Boolean);
    if (parts.length <= 4) return esc(parts.join(", "));
    const shortName = {
      "united kingdom": "UK",
      "uk": "UK",
      "great britain": "UK",
      "united states": "US",
      "united states of america": "US",
      "usa": "US",
      "us": "US",
      "canada": "Canada",
    };
    const preferred = ["united kingdom", "uk", "great britain", "united states", "usa", "us", "canada"];
    const head = [];
    const used = new Set();
    function add(part) {
      const label = shortName[part.toLowerCase()] || part;
      if (used.has(label)) return;
      used.add(label);
      head.push(label);
    }
    for (const key of preferred) {
      if (head.length >= 3) break;
      const found = parts.find((part) => part.toLowerCase() === key);
      if (found) add(found);
    }
    for (const part of parts) {
      if (head.length >= 3) break;
      add(part);
    }
    const more = parts.length - head.length;
    return "<details class='loc'><summary>" + esc(head.join(", ")) + " + " + more + " more</summary><p>" + esc(parts.join(", ")) + "</p></details>";
  }

  function roleTag(job) {
    return "<span class='tag tag-" + esc(job.category || "other") + "'>" + esc(CATEGORY_LABEL[job.category] || "Other") + "</span>";
  }

  function levelBadge(job) {
    const level = job.level || "unspecified";
    return "<span class='level level-" + esc(level) + "'>" + esc(LEVEL_LABEL[level] || "Not specified") + "</span>";
  }

  function creditLine() {
    return "Sources: <a href='https://remotive.com/'>Remotive</a>, <a href='https://remoteok.com/'>Remote OK</a>, <a href='https://weworkremotely.com/'>We Work Remotely</a>, <a href='https://www.workingnomads.com/jobs'>Working Nomads</a>, <a href='https://jobicy.com/'>Jobicy</a>, <a href='https://himalayas.app/'>Himalayas</a>, <a href='https://www.arbeitnow.com/'>Arbeitnow</a>, and company career pages.";
  }

  async function renderCompanies(app, meta, data) {
    const companies = data.companies || [];
    app.innerHTML = shell(meta, "companies",
      "<h1>Companies that hire remotely</h1>" +
      "<p class='lede'>" + esc(String(meta.companiesWithFeed || 0)) + " companies publish openings through a public career-page feed. " +
      esc(String(meta.companiesWithOpenRoles || 0)) + " of them have roles open right now. The others keep their description and careers link.</p>" +
      "<div class='panel filters'>" +
      "<label>Search <input id='company-search' type='search' placeholder='Company name'></label>" +
      "<label>Show <select id='company-filter'><option value='all'>All companies</option><option value='open'>Open roles</option><option value='feed'>Has a live feed</option><option value='directory'>Directory only</option></select></label>" +
      "<label>Sort <select id='company-sort'><option value='open'>Open roles</option><option value='name'>Name</option></select></label>" +
      "</div>" +
      "<p id='company-count' class='muted' aria-live='polite'></p>" +
      "<div class='directory' id='company-list'></div>"
    );
    const search = document.getElementById("company-search");
    const filter = document.getElementById("company-filter");
    const sort = document.getElementById("company-sort");
    function paint() {
      const query = search.value.trim().toLowerCase();
      let rows = companies.filter((company) => {
        if (query && !(company.name + " " + (company.description || "")).toLowerCase().includes(query)) return false;
        if (filter.value === "open") return company.openRoles > 0;
        if (filter.value === "feed") return Boolean(company.provider);
        if (filter.value === "directory") return !company.provider;
        return true;
      });
      rows.sort((a, b) => {
        if (sort.value === "name") return a.name.localeCompare(b.name);
        return (b.remoteRoles - a.remoteRoles) || (b.openRoles - a.openRoles) || a.name.localeCompare(b.name);
      });
      document.getElementById("company-count").textContent = rows.length + (rows.length === 1 ? " company" : " companies");
      document.getElementById("company-list").innerHTML = rows.map(companyCard).join("") || "<p class='empty panel'>No companies match.</p>";
    }
    [search, filter, sort].forEach((input) => input.addEventListener("input", paint));
    filter.addEventListener("change", paint);
    sort.addEventListener("change", paint);
    paint();
  }

  function companyCard(company) {
    const status = company.linkStatus === "down" ? "<span class='badge bad'>Link may be down</span>" : "";
    let detail = "Careers page only";
    if (company.provider && company.openRoles > 0) {
      detail = company.openRoles + " open roles · " + company.remoteRoles + " remote";
    } else if (company.provider && company.feedStatus === "stale") {
      detail = "Feed paused · showing the last good copy";
    } else if (company.provider) {
      detail = providerLabel(company.provider) + " feed · no openings right now";
    }
    return (
      "<a class='card cat-card' href='" + esc(companyHref(company.id)) + "'>" +
      "<div class='card-top'><strong>" + esc(company.name) + "</strong>" + status + "</div>" +
      "<p class='clamp muted'>" + esc(company.description || "Remote-friendly company from the curated list.") + "</p>" +
      "<p class='meta'>" + esc(detail) + "</p></a>"
    );
  }

  function providerLabel(provider) {
    const names = {
      greenhouse: "Greenhouse",
      lever: "Lever",
      ashby: "Ashby",
      workable: "Workable",
      breezy: "Breezy",
      smartrecruiters: "SmartRecruiters",
      recruitee: "Recruitee",
      personio: "Personio",
    };
    return names[provider] || provider;
  }

  async function renderCompany(app) {
    const id = (new URLSearchParams(location.search).get("c") || "").replace(/[^a-z0-9-]/g, "");
    const metaPromise = fetchJson("data/meta.json");
    let record = null;
    if (id) {
      try {
        record = await fetchJson("data/company-jobs/" + id + ".json");
      } catch (error) {
        record = null;
      }
    }
    const meta = await metaPromise;
    if (!record) {
      const data = await fetchJson("data/companies.json");
      const company = (data.companies || []).find((item) => item.id === id);
      if (!company) {
        app.innerHTML = shell(meta, "companies", "<h1>Company not found</h1><p><a href='" + esc(href("companies/")) + "'>Back to companies</a></p>");
        return;
      }
      record = company;
      record.jobs = [];
    }
    const jobs = record.jobs || [];
    const selected = (new URLSearchParams(location.search).get("level") || "").split(",").map((item) => item.trim()).filter((item) => LEVEL_LABEL[item]);
    const list = jobs.length
      ? "<p class='filter-label' id='company-level-label'>Experience</p>" +
        "<div class='chips' role='group' aria-labelledby='company-level-label' id='company-level-chips'>" + levelChipsHtml({}) + "</div>" +
        "<p id='company-results' class='muted' aria-live='polite'></p>" +
        "<ul class='jobs' id='company-jobs'></ul>"
      : "<p class='panel'>No public jobs feed was found for this company, or it has no openings in the feed. Use the careers page for the latest.</p>";
    const truncated = record.truncated
      ? "<p class='muted'>Showing " + esc(String(record.shown || jobs.length)) + " of " + esc(String(record.openRoles || 0)) + " open roles, remote first.</p>"
      : "";
    const down = record.linkStatus === "down" ? "<p class='badge bad'>The careers link may be down</p>" : "";
    app.innerHTML = shell(meta, "companies",
      "<p><a href='" + esc(href("companies/")) + "'>All companies</a></p>" +
      "<h1>" + esc(record.name) + "</h1>" +
      "<p class='lede'>" + esc(record.description || "") + "</p>" +
      down +
      "<p><strong>" + esc(String(record.openRoles || 0)) + "</strong> open roles · <strong>" + esc(String(record.remoteRoles || 0)) + "</strong> marked remote" +
      (record.provider ? " · via their public " + esc(providerLabel(record.provider)) + " board" : "") + "</p>" +
      "<p><a class='button' href='" + esc(safeUrl(record.careersUrl)) + "' rel='noopener' target='_blank'>Open careers page<span class='sr-only'> (opens in a new tab)</span></a></p>" +
      truncated + list +
      "<p class='muted'>Updated <time datetime='" + esc(meta.updatedAt || "") + "'>" + esc(formatUpdated(meta.updatedAt)) + "</time>.</p>"
    );
    const state = { levels: normaliseLevels(selected) };
    function paintCompany() {
      state.levels = normaliseLevels(state.levels);
      const params = new URLSearchParams(location.search);
      params.set("c", record.id || id);
      if (state.levels.length) params.set("level", state.levels.join(","));
      else params.delete("level");
      const next = location.pathname + "?" + params.toString();
      if (next !== location.pathname + location.search) history.replaceState(null, "", next);
      const matched = jobs.filter((job) => !state.levels.length || state.levels.includes(job.level || "unspecified"));
      const counts = Object.fromEntries(LEVELS.map(([key]) => [key, 0]));
      jobs.forEach((job) => {
        const level = job.level || "unspecified";
        if (counts[level] !== undefined) counts[level] += 1;
      });
      document.querySelectorAll("#company-level-chips [data-level]").forEach((chip) => {
        const key = chip.dataset.level;
        chip.setAttribute("aria-pressed", String(state.levels.includes(key)));
        const count = chip.querySelector(".count");
        if (count) count.textContent = String(counts[key] || 0);
      });
      const results = document.getElementById("company-results");
      if (results) results.textContent = jobs.length ? matched.length + (matched.length === 1 ? " role" : " roles") : "";
      const listNode = document.getElementById("company-jobs");
      if (listNode) {
        listNode.innerHTML = matched.length
          ? matched.map((job) => companyJob(job, record)).join("")
          : (jobs.length ? "<li class='empty panel'>No roles at this level. Clear the experience filter to see the rest.</li>" : "");
      }
    }
    const levelBox = document.getElementById("company-level-chips");
    if (levelBox) {
      levelBox.addEventListener("click", (event) => {
        const chip = event.target.closest("[data-level]");
        if (!chip) return;
        const key = chip.dataset.level;
        if (state.levels.includes(key)) state.levels = state.levels.filter((item) => item !== key);
        else state.levels.push(key);
        paintCompany();
      });
    }
    paintCompany();
  }

  function companyJob(job, company) {
    const place = job.workplace === "remote" ? "Remote" : job.workplace === "hybrid" ? "Hybrid" : job.workplace === "onsite" ? "On-site" : "Workplace not listed";
    return (
      "<li class='job'>" +
      "<div class='job-top'><span class='badges'>" + roleTag(job) + levelBadge(job) + "</span>" +
      "<time class='when' datetime='" + esc(job.postedAt || "") + "'>" + esc(formatWhen(job.postedAt)) + "</time></div>" +
      "<h3>" + esc(job.title) + "</h3>" +
      "<div class='meta'>" + esc(place) + " · " + locationHtml(job.location) + "</div>" +
      "<div class='job-actions'><a class='button small' href='" + esc(safeUrl(job.applyUrl)) + "' rel='noopener' target='_blank'>Apply on " + esc(company.name) +
      "<span class='sr-only'> (opens in a new tab)</span></a></div></li>"
    );
  }

  async function renderSection(app) {
    const [meta, catalog] = await Promise.all([
      fetchJson("data/meta.json"),
      fetchJson("data/catalog.json"),
    ]);
    const requested = document.body.dataset.section || new URLSearchParams(location.search).get("id") || "";
    const section = (catalog.sections || []).find((item) => item.id === requested);
    if (!section) {
      app.innerHTML = shell(meta, "directory", "<h1>Section not found</h1><p><a href='" + esc(href("") + "#directory") + "'>Browse the directory</a></p>");
      return;
    }
    let extra = "";
    if (section.id === "job-boards" || section.id === "job-boards-aggregators") {
      extra = await jobPreview(section.id);
    }
    if (CONTENT_SECTIONS.has(section.id)) {
      extra = await contentPreview(section.id) + extra;
    }
    const groups = section.groups || [];
    const loose = section.entries || [];
    app.innerHTML = shell(meta, "directory",
      "<h1>" + esc(section.title) + "</h1>" +
      "<p class='muted'>" + esc(String(section.entryCount)) + " links from the curated list. Updated <time datetime='" + esc(meta.updatedAt || "") + "'>" + esc(formatUpdated(meta.updatedAt)) + "</time>.</p>" +
      extra +
      "<div class='panel filters'>" +
      "<label>Search <input id='dir-search' type='search' placeholder='Name or description'></label>" +
      "<label class='check'><input id='hide-down' type='checkbox'> Hide links that look down</label>" +
      "</div>" +
      "<div id='dir'></div>"
    );
    const search = document.getElementById("dir-search");
    const hide = document.getElementById("hide-down");
    function entriesOf(list) {
      const query = search.value.trim().toLowerCase();
      return list.filter((entry) => {
        if (hide.checked && entry.linkStatus === "down") return false;
        if (!query) return true;
        return (entry.name + " " + (entry.description || "")).toLowerCase().includes(query);
      });
    }
    function paint() {
      const blocks = [];
      if (loose.length) blocks.push("<div class='directory'>" + entriesOf(loose).map(directoryCard).join("") + "</div>");
      groups.forEach((group) => {
        const cards = entriesOf(group.entries || []);
        if (!cards.length && (search.value || hide.checked)) return;
        blocks.push("<section class='group'><h2>" + esc(group.title) + "</h2><div class='directory'>" + cards.map(directoryCard).join("") + "</div></section>");
      });
      document.getElementById("dir").innerHTML = blocks.join("") || "<p class='empty panel'>Nothing matches.</p>";
    }
    search.addEventListener("input", paint);
    hide.addEventListener("change", paint);
    paint();
  }

  async function jobPreview(sectionId) {
    try {
      const data = await fetchJson("data/jobs.json");
      const allowed = sectionId === "job-boards" ? BOARD_SOURCES : AGGREGATOR_SOURCES;
      const jobs = (data.jobs || []).filter((job) => (job.sources || []).some((source) => allowed.has(source.id))).slice(0, 6);
      if (!jobs.length) {
        return "<p>Latest roles from the public feeds are on the <a href='" + esc(href("jobs/")) + "'>jobs page</a>.</p>";
      }
      return "<h2>Latest from the feeds</h2><ul class='jobs'>" + jobs.map(jobCard).join("") + "</ul><p><a class='button' href='" + esc(href("jobs/")) + "'>All live roles</a></p><h2>Every listing in this section</h2>";
    } catch (error) {
      return "";
    }
  }

  async function contentPreview(sectionId) {
    try {
      const data = await fetchJson("data/content.json");
      const feeds = (data.sections && data.sections[sectionId]) || [];
      const items = [];
      feeds.forEach((feed) => {
        (feed.items || []).forEach((item) => items.push({ ...item, sourceName: feed.sourceName }));
      });
      items.sort((a, b) => (b.postedAt || "").localeCompare(a.postedAt || ""));
      if (!items.length) {
        return "<p class='muted'>No public RSS or Atom feed was found for these links. The curated list is below.</p>";
      }
      const cards = items.slice(0, 8).map((item) => (
        "<li class='card'><div class='card-top'><time class='when' datetime='" + esc(item.postedAt || "") + "'>" + esc(formatWhen(item.postedAt)) + "</time></div>" +
        "<h3><a href='" + esc(safeUrl(item.url)) + "' rel='noopener' target='_blank'>" + esc(item.title) + "</a></h3>" +
        "<p class='meta'>" + esc(item.sourceName || "Feed") + "</p></li>"
      )).join("");
      return "<h2>Latest from feeds</h2><ul class='jobs'>" + cards + "</ul><h2>From the curated list</h2>";
    } catch (error) {
      return "";
    }
  }

  function linkify(text) {
    return esc(text).replace(/https?:\/\/[^\s<]+/g, (url) => {
      const clean = url.replace(/[),.;]+$/, "");
      const trail = url.slice(clean.length);
      return "<a href='" + esc(safeUrl(clean)) + "' rel='noopener' target='_blank'>" + clean + "</a>" + trail;
    });
  }

  function directoryCard(entry) {
    const badge = entry.linkStatus === "down" ? "<span class='badge bad'>Link may be down</span>" : "";
    return (
      "<article class='card'>" +
      "<div class='card-top'><h3><a href='" + esc(safeUrl(entry.url)) + "' rel='noopener' target='_blank'>" + esc(entry.name) + "</a></h3>" + badge + "</div>" +
      (entry.description ? "<p>" + linkify(entry.description) + "</p>" : "") +
      "</article>"
    );
  }
})();
