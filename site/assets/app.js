(function () {
  const CATEGORIES = [
    ["hr", "HR / People"],
    ["marketing", "Marketing / Digital marketing / Social"],
    ["education", "Education / Teaching"],
    ["admin", "Admin / Customer support"],
    ["finance", "Accounting & Finance"],
    ["data", "Data & Analytics"],
    ["sales", "Sales"],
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
  const WORK_TYPES = [["remote", "Remote"], ["hybrid", "Hybrid"], ["onsite", "On-site"]];
  const VISA_OPTIONS = [["yes", "Sponsors visas"], ["unknown", "Sponsorship not mentioned"], ["no", "No sponsorship"]];
  const FALLBACK_COUNTRIES = [
    {code: "gb", name: "United Kingdom"},
    {code: "kw", name: "Kuwait"},
    {code: "sa", name: "Saudi Arabia"},
    {code: "ae", name: "United Arab Emirates"},
    {code: "qa", name: "Qatar"},
    {code: "ng", name: "Nigeria"},
  ];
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
    "country-boards": "country-boards/",
    "government-portals": "government/",
  };
  const SOURCE_LABEL = {
    wwr: "We Work Remotely",
    company: "Company career pages",
    reed: "Reed",
  };
  const TIERS = [
    ["official", "Official"],
    ["employer", "Employer direct"],
    ["trusted", "Trusted board"],
    ["aggregator", "Aggregator, verified advertiser"],
  ];
  const TIER_LABEL = Object.fromEntries(TIERS);
  const COUNTRY_CODES = new Set(FALLBACK_COUNTRIES.map((country) => country.code));
  const BOARD_SOURCES = new Set(["wwr", "reed"]);
  const AGGREGATOR_SOURCES = new Set();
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
  window.addEventListener("hashchange", revealDirectory);

  function revealDirectory() {
    if ((location.hash || "") !== "#directory") return;
    window.requestAnimationFrame(() => {
      const node = document.getElementById("directory");
      if (node) node.scrollIntoView({block: "start"});
    });
  }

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
      } else if (page === "entry") {
        const meta = await fetchJson("data/meta.json");
        const place = document.body.dataset.place || "uk";
        const entry = await fetchJson("data/entry-level/" + place + ".json");
        renderCurated(app, meta, entry, false);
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
      }       else if (page === "company") {
        await renderCompany(app);
      } else if (page === "agencies") {
        await renderAgencies(app);
      } else if (page === "about") {
        await renderAbout(app);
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
      ["We Work Remotely", "https://weworkremotely.com/"],
      ["Reed", "https://www.reed.co.uk/"],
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
      "country-boards": "Country job boards",
    };
    return names[id] || id;
  }

  async function renderHome(app, meta, catalog) {
    let entry = null;
    try {
      entry = await fetchJson("data/entry-level/uk.json");
    } catch (error) {
      entry = null;
    }
    const sections = catalog.sections || [];
    const directory = sections.map((section) => (
      "<a class='card cat-card' href='" + esc(sectionHref(section.id)) + "'>" +
      "<strong>" + esc(section.title) + "</strong>" +
      "<span class='muted'>" + esc(String(section.entryCount)) + " links</span></a>"
    )).join("");
    const list = entry
      ? curatedMarkup(entry)
      : "<p class='panel'>The entry-level list appears after the next refresh.</p>";
    const places = meta.countryStats || [];
    const placeCards = places.map((place) => (
      "<article class='card'>" +
      "<h3>" + esc(place.name) + "</h3>" +
      "<p class='muted'>" + esc(String(place.total || 0)) + " roles name " + esc(place.name) + ". " +
      esc(String(place.onsite || 0)) + " are on-site or hybrid. " +
      esc(String(place.entry || 0)) + " are entry-level.</p>" +
      "<p><a href='" + esc(href("jobs/?country=" + place.code)) + "'>All " + esc(place.name) + " jobs</a> · " +
      "<a href='" + esc(href("entry-level/" + place.slug + "/")) + "'>Entry-level</a></p></article>"
    )).join("");
    app.innerHTML = shell(meta, "home",
      "<section class='hero' id='entry'>" +
      list +
      "<p><a class='button secondary' href='" + esc(href("jobs/")) + "'>All roles, every level</a></p>" +
      (placeCards ? "<h2>Jobs by country</h2><div class='directory'>" + placeCards + "</div>" : "") +
      "</section>" +
      "<section id='directory'><h2>The directory</h2>" +
      "<p class='muted'>Every section of the awesome-remote-job list. New entries show up on the next refresh, with no editing by hand.</p>" +
      "<div class='directory thirds'>" + directory + "</div></section>"
    );
    if (entry) bindCurated(entry);
    revealDirectory();
  }

  function renderCurated(app, meta, entry) {
    app.innerHTML = shell(meta, "entry", curatedMarkup(entry) +
      "<p><a class='button secondary' href='" + esc(href("jobs/")) + "'>All roles, every level</a></p>");
    bindCurated(entry);
  }

  const FOCUS = [
    ["hr", "HR"],
    ["marketing", "Marketing"],
    ["sales", "Sales"],
    ["finance", "Accounting & Finance"],
    ["data", "Data & Analytics"],
    ["education", "Education"],
    ["admin", "Admin"],
  ];

  function curatedMarkup(data) {
    const tabs = (data.places || []).map((place) => {
      const current = place.slug === data.slug ? " aria-current='page'" : "";
      return "<a href='" + esc(href("entry-level/" + place.slug + "/")) + "'" + current + ">" + esc(place.tab) + "</a>";
    }).join("");
    const shareUrl = new URL(href("entry-level/" + data.slug + "/"), location.href).href;
    const whatsapp = "https://wa.me/?text=" + encodeURIComponent((data.headline || "") + " " + shareUrl);
    return "<p class='switcher' role='navigation' aria-label='Country'>" + tabs + "</p>" +
      "<h1 id='entry-title'>" + esc(data.headline || "Entry-level roles") + "</h1>" +
      "<p class='lede'>Internships, graduate trainee programmes, NYSC, apprenticeships and assistant roles. Senior, manager, director and VP jobs are left out.</p>" +
      "<div class='actions'>" +
      "<button type='button' class='secondary' id='copy-link' data-copy='" + esc(shareUrl) + "'>Copy link</button>" +
      "<a class='button secondary' href='" + esc(whatsapp) + "' target='_blank' rel='noopener'>Share on WhatsApp</a>" +
      "</div>" +
      "<div class='chips' id='entry-work' role='group' aria-label='Work type'>" +
      "<button type='button' class='chip' data-work='' aria-pressed='true'>All work types</button>" +
      "<button type='button' class='chip' data-work='remote'>Remote</button>" +
      "<button type='button' class='chip' data-work='hybrid'>Hybrid</button>" +
      "<button type='button' class='chip' data-work='onsite'>On-site</button>" +
      "</div>" +
      "<div class='chips' id='entry-category' role='group' aria-label='Category'>" +
      "<button type='button' class='chip' data-category='' aria-pressed='true'>All categories</button>" +
      FOCUS.map(([id, label]) => "<button type='button' class='chip' data-category='" + id + "'>" + esc(label) + "</button>").join("") +
      "</div>" +
      "<label class='check'><input id='show-check' type='checkbox'> Show " + esc(String(data.checkCount || (data.check || []).length)) + " roles to check eligibility</label>" +
      "<p id='entry-results' class='muted' aria-live='polite'></p>" +
      "<ul class='jobs' id='entry-list'></ul>";
  }

  function bindCurated(data) {
    const confirmedCount = (data.confirmed || []).length;
    const showByDefault = confirmedCount < 10 && (data.check || []).length > 0;
    const state = { work: "", category: "", showCheck: showByDefault };
    const confirmed = new Set((data.confirmed || []).map((job) => job.applyUrl));
    const toggle = document.getElementById("show-check");
    if (toggle && showByDefault) {
      toggle.checked = true;
      const note = document.createElement("p");
      note.className = "muted";
      note.id = "check-note";
      note.textContent = "Fewer than 10 roles name this country, so roles to check are shown as well. They do not name the country outright.";
      toggle.parentElement.insertAdjacentElement("afterend", note);
    }
    function paint() {
      const pool = (data.confirmed || []).concat(state.showCheck ? (data.check || []) : []);
      const matched = pool.filter((job) => {
        if (state.work && (job.workType || "remote") !== state.work) return false;
        if (state.category && job.category !== state.category) return false;
        return true;
      });
      document.querySelectorAll("#entry-work [data-work]").forEach((chip) => {
        chip.setAttribute("aria-pressed", String((chip.dataset.work || "") === state.work));
      });
      document.querySelectorAll("#entry-category [data-category]").forEach((chip) => {
        chip.setAttribute("aria-pressed", String((chip.dataset.category || "") === state.category));
      });
      const results = document.getElementById("entry-results");
      if (results) {
        results.textContent = matched.length + (matched.length === 1 ? " role" : " roles");
      }
      const list = document.getElementById("entry-list");
      if (list) {
        list.innerHTML = matched.length
          ? matched.map((job) => jobCard(job, {
            eligibility: confirmed.has(job.applyUrl) ? "confirmed" : "check",
            place: data.tab || "UK",
          })).join("")
          : "<li class='empty panel'>No entry-level roles match. Clear a filter, or turn on roles to check.</li>";
      }
    }
    const work = document.getElementById("entry-work");
    const categories = document.getElementById("entry-category");
    if (work) {
      work.addEventListener("click", (event) => {
        const chip = event.target.closest("[data-work]");
        if (!chip) return;
        state.work = chip.dataset.work || "";
        paint();
      });
    }
    if (categories) {
      categories.addEventListener("click", (event) => {
        const chip = event.target.closest("[data-category]");
        if (!chip) return;
        state.category = chip.dataset.category || "";
        paint();
      });
    }
    if (toggle) {
      toggle.addEventListener("change", () => {
        state.showCheck = toggle.checked;
        paint();
      });
    }
    const copy = document.getElementById("copy-link");
    if (copy) {
      copy.addEventListener("click", async () => {
        const url = copy.getAttribute("data-copy") || location.href;
        try {
          await navigator.clipboard.writeText(url);
          copy.textContent = "Link copied";
        } catch (error) {
          copy.textContent = "Copy from the address bar";
        }
      });
    }
    paint();
  }

  function stat(value, label) {
    return "<div class='panel stat'><b>" + esc(value ?? "0") + "</b><span>" + esc(label) + "</span></div>";
  }

  async function renderJobs(app, meta, data) {
    const jobs = data.jobs || [];
    const sources = sourceOptions(jobs);
    app.innerHTML = shell(meta, "jobs",
      "<h1>Live jobs</h1>" +
      "<p class='lede'>Newest first. Remote roles from public feeds, plus on-site and hybrid roles in the UK, Kuwait, Saudi Arabia, the UAE, Qatar, and Nigeria. The same role on several boards is shown once. " +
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
      "<p class='filter-label' id='work-label'>Work type</p>" +
      "<div class='chips' role='group' aria-labelledby='work-label' id='work-chips'>" + multiChips("work", WORK_TYPES, {}) + "</div>" +
      "<p class='filter-label' id='country-label'>Country</p>" +
      "<div class='chips' role='group' aria-labelledby='country-label' id='country-chips'>" + countryChips((meta.countries || FALLBACK_COUNTRIES), {}) + "</div>" +
      "<p class='filter-label' id='visa-label'>Visa sponsorship</p>" +
      "<div class='chips' role='group' aria-labelledby='visa-label' id='visa-chips'>" + multiChips("visa", VISA_OPTIONS, {}) + "</div>" +
      "<p class='filter-label' id='tier-label'>Credibility</p>" +
      "<div class='chips' role='group' aria-labelledby='tier-label' id='tier-chips'>" +
      TIERS.map(([id, label]) => (
        "<button type='button' class='chip' data-tier='" + id + "' aria-pressed='false'>" + esc(label) + " <span class='count'>0</span></button>"
      )).join("") +
      "</div>" +
      "<p class='muted'>Official portals without a feed we may copy are listed on <a href='" + esc(href("government/")) + "'>Government & official portals</a>. Low-trust boards are not copied.</p>" +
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
    state.work = state.work || [];
    state.country = state.country || [];
    state.visa = state.visa || [];
    state.tier = state.tier || [];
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
      let matched = filterJobs(jobs, state);
      if (state.country && state.country.length) {
        matched = matched.slice().sort((a, b) => {
          const aNamed = (a.namedCountries || []).some((code) => state.country.includes(code));
          const bNamed = (b.namedCountries || []).some((code) => state.country.includes(code));
          return Number(bNamed) - Number(aNamed);
        });
      }
      paintLevelChips(jobs, state);
      paintChoiceChips(jobs, state);
      paintTierChips(jobs, state);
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
      toggleList(state, "levels", chip.dataset.level);
      state.limit = 30;
      paint();
    });
    const tierBox = document.getElementById("tier-chips");
    if (tierBox) {
      tierBox.addEventListener("click", (event) => {
        const chip = event.target.closest("[data-tier]");
        if (!chip) return;
        toggleList(state, "tier", chip.dataset.tier);
        state.limit = 30;
        paint();
      });
    }
    ["work", "country", "visa"].forEach((field) => {
      const box = document.getElementById(field + "-chips");
      if (!box) return;
      box.addEventListener("click", (event) => {
        const chip = event.target.closest("[data-" + field + "]");
        if (!chip) return;
        toggleList(state, field, chip.dataset[field]);
        state.limit = 30;
        paint();
      });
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
      state.work = [];
      state.country = [];
      state.visa = [];
      state.tier = [];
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
      state.work = next.work || [];
      state.country = next.country || [];
      state.visa = next.visa || [];
      state.tier = next.tier || [];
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

  function toggleList(state, field, id) {
    const current = state[field] || [];
    state[field] = current.includes(id) ? current.filter((item) => item !== id) : current.concat(id);
  }

  function multiChips(field, options, counts) {
    return options.map(([id, label]) => (
      "<button type='button' class='chip' data-" + field + "='" + id + "' aria-pressed='false'>" +
      esc(label) + " <span class='count'>" + esc(String(counts[id] || 0)) + "</span></button>"
    )).join("");
  }

  function countryChips(countries, counts) {
    return countries.map((country) => (
      "<button type='button' class='chip' data-country='" + esc(country.code) + "' aria-pressed='false'>" +
      esc(country.name) + " <span class='count'>" + esc(String(counts[country.code] || 0)) + "</span></button>"
    )).join("");
  }

  function visaBucket(job) {
    if (job.sponsorship === "no") return "no";
    if (job.sponsorship === "yes" || job.ukSponsor) return "yes";
    return "unknown";
  }

  function paintChoiceChips(jobs, state) {
    const counts = choiceCounts(jobs, state);
    paintGroup("#work-chips [data-work]", "work", state.work, counts.work);
    paintGroup("#country-chips [data-country]", "country", state.country, counts.country);
    paintGroup("#visa-chips [data-visa]", "visa", state.visa, counts.visa);
  }

  function paintGroup(selector, field, selected, counts) {
    document.querySelectorAll(selector).forEach((chip) => {
      const id = chip.dataset[field];
      chip.setAttribute("aria-pressed", String((selected || []).includes(id)));
      const count = chip.querySelector(".count");
      if (count) count.textContent = String((counts && counts[id]) || 0);
    });
  }

  function choiceCounts(jobs, state) {
    const work = {remote: 0, hybrid: 0, onsite: 0};
    const country = {};
    const visa = {yes: 0, unknown: 0, no: 0};
    jobs.forEach((job) => {
      if (!matchesExcept(job, state, "work")) return;
      work[job.workType || "remote"] = (work[job.workType || "remote"] || 0) + 1;
    });
    jobs.forEach((job) => {
      if (!matchesExcept(job, state, "country")) return;
      (job.countries || []).forEach((code) => { country[code] = (country[code] || 0) + 1; });
    });
    jobs.forEach((job) => {
      if (!matchesExcept(job, state, "visa")) return;
      const bucket = visaBucket(job);
      visa[bucket] += 1;
    });
    return {work, country, visa};
  }

  function matchesExcept(job, state, skip) {
    if (state.category && job.category !== state.category) return false;
    if (state.levels && state.levels.length && !state.levels.includes(job.level || "unspecified")) return false;
    if (skip !== "work" && state.work && state.work.length && !state.work.includes(job.workType || "remote")) return false;
    if (skip !== "country" && state.country && state.country.length && !(job.countries || []).some((code) => state.country.includes(code))) return false;
    if (skip !== "visa" && state.visa && state.visa.length && !state.visa.includes(visaBucket(job))) return false;
    if (skip !== "tier" && state.tier && state.tier.length && !state.tier.includes(job.tier || "")) return false;
    if (!regionMatch(job, state.region)) return false;
    if (!passesEntry(job, state.levels)) return false;
    if (state.source && !(job.sources || []).some((source) => source.id === state.source)) return false;
    if (!postedMatch(job, state.posted)) return false;
    const query = (state.q || "").toLowerCase();
    if (!query) return true;
    return [job.title, job.company, job.location, job.snippet].join(" ").toLowerCase().includes(query);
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
      if (!matchesExcept(job, state, "level")) return;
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
      work: (params.get("work") || "").split(",").map((item) => item.trim()).filter((item) => WORK_TYPES.some(([id]) => id === item)),
      country: (params.get("country") || "").split(",").map((item) => item.trim()).filter((item) => COUNTRY_CODES.has(item)),
      visa: (params.get("visa") || "").split(",").map((item) => item.trim()).filter((item) => VISA_OPTIONS.some(([id]) => id === item)),
      tier: (params.get("tier") || "").split(",").map((item) => item.trim()).filter((item) => TIER_LABEL[item]),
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
    if (state.work && state.work.length) params.set("work", state.work.join(","));
    if (state.country && state.country.length) params.set("country", state.country.join(","));
    if (state.visa && state.visa.length) params.set("visa", state.visa.join(","));
    if (state.tier && state.tier.length) params.set("tier", state.tier.join(","));
    const query = params.toString();
    const next = location.pathname + (query ? "?" + query : "");
    if (next !== location.pathname + location.search) history.replaceState(null, "", next);
  }

  function filterJobs(jobs, state) {
    const query = (state.q || "").toLowerCase();
    return jobs.filter((job) => {
      if (state.category && job.category !== state.category) return false;
      if (state.levels && state.levels.length && !state.levels.includes(job.level || "unspecified")) return false;
      if (state.work && state.work.length && !state.work.includes(job.workType || "remote")) return false;
      if (state.country && state.country.length && !(job.countries || []).some((code) => state.country.includes(code))) return false;
      if (state.visa && state.visa.length && !state.visa.includes(visaBucket(job))) return false;
      if (state.tier && state.tier.length && !state.tier.includes(job.tier || "")) return false;
      if (!regionMatch(job, state.region)) return false;
      if (!passesEntry(job, state.levels)) return false;
      if (state.source && !(job.sources || []).some((source) => source.id === state.source)) return false;
      if (!postedMatch(job, state.posted)) return false;
      if (!query) return true;
      const blob = [job.title, job.company, job.location, job.snippet].join(" ").toLowerCase();
      return blob.includes(query);
    });
  }

  function selectingEarly(levels) {
    return Array.isArray(levels) && levels.length > 0 && levels.every((level) => (
      level === "internship" || level === "entry" || level === "junior"
    ));
  }

  function passesEntry(job, levels) {
    if (!selectingEarly(levels)) return true;
    return !job.entryBlocked;
  }

  function regionMatch(job, region) {
    const regions = job.regions || [];
    if (!region) return true;
    if (region === "uk") return job.ukOpen === true;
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

  function jobCard(job, extra) {
    extra = extra || {};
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
      "<div class='job-top'><span class='badges'>" + roleTag(job) + levelBadge(job) + workBadge(job) + tierBadge(job) + eligibilityBadge(job, extra) + visaBadges(job) + "</span>" +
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

  function workBadge(job) {
    const labels = {remote: "Remote", hybrid: "Hybrid", onsite: "On-site"};
    const type = job.workType || "remote";
    return "<span class='level'>" + esc(labels[type] || "On-site") + "</span>";
  }

  function tierBadge(job) {
    const label = TIER_LABEL[job.tier];
    if (!label) return "";
    const titles = {
      official: "Copied from an official portal whose terms allow reuse.",
      employer: "Copied from the employer's own career site.",
      trusted: "Copied from a moderated board that allows reuse.",
      aggregator: "Copied from a keyed job-search API. The advertiser is named, and anonymous or scam-like ads are left out.",
    };
    return "<span class='badge good' title='" + esc(titles[job.tier] || "") + "'>" + esc(label) + "</span>";
  }

  function paintTierChips(jobs, state) {
    document.querySelectorAll("#tier-chips [data-tier]").forEach((chip) => {
      const id = chip.dataset.tier;
      chip.setAttribute("aria-pressed", String((state.tier || []).includes(id)));
      const saved = state.tier;
      state.tier = [];
      const count = jobs.filter((job) => (job.tier || "") === id && matchesExcept(job, state, "tier")).length;
      state.tier = saved;
      const node = chip.querySelector(".count");
      if (node) node.textContent = String(count);
    });
  }

  function eligibilityBadge(job, extra) {
    if (extra && extra.eligibility === "confirmed") {
      return "<span class='badge good'>" + esc(extra.place || "UK") + " confirmed</span>";
    }
    if (extra && extra.eligibility === "check") {
      return "<span class='badge'>Check eligibility</span>";
    }
    return ukBadge(job);
  }

  function ukBadge(job) {
    if (job.ukLabel === "confirmed") {
      return "<span class='badge good' title='The listing names the UK.'>UK confirmed</span>";
    }
    return "<span class='badge' title='The listing does not name the UK. Check with the employer before you apply.'>Check eligibility</span>";
  }

  function visaBadges(job) {
    let html = "";
    if (job.ukSponsor) {
      html += "<span class='badge good' title='The employer name matches the UK Home Office register of licensed sponsors. Check with the employer that this role is sponsored.'>Licensed UK sponsor</span>";
    }
    if (job.sponsorship === "yes") html += "<span class='badge good'>Sponsors visas</span>";
    if (job.sponsorship === "no") html += "<span class='badge bad'>No sponsorship</span>";
    if (job.gulfNote && job.sponsorship !== "yes") {
      html += "<span class='badge warn' title='Employers in Kuwait, Saudi Arabia, the UAE and Qatar usually arrange the work visa for expatriate hires. This posting does not say that explicitly, so it is not badged as sponsoring.'>Gulf note</span>";
    }
    return html;
  }

  function creditLine() {
    return "Trusted boards: <a href='https://weworkremotely.com/'>We Work Remotely</a> and <a href='https://www.reed.co.uk/'>Reed</a>. Other roles come from employers' own career sites.";
  }

  async function renderCompanies(app, meta, data) {
    const companies = data.companies || [];
    app.innerHTML = shell(meta, "companies",
      "<h1>Companies</h1>" +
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
      "<div class='job-top'><span class='badges'>" + roleTag(job) + levelBadge(job) + workBadge(job) + tierBadge(job) + ukBadge(job) + visaBadges(job) + "</span>" +
      "<time class='when' datetime='" + esc(job.postedAt || "") + "'>" + esc(formatWhen(job.postedAt)) + "</time></div>" +
      "<h3>" + esc(job.title) + "</h3>" +
      "<div class='meta'>" + esc(place) + " · " + locationHtml(job.location) + "</div>" +
      "<div class='job-actions'><a class='button small' href='" + esc(safeUrl(job.applyUrl)) + "' rel='noopener' target='_blank'>Apply on " + esc(company.name) +
      "<span class='sr-only'> (opens in a new tab)</span></a></div></li>"
    );
  }

  const AGENCY_SECTORS = [
    ["finance", "Accounting & finance"],
    ["data", "Data"],
    ["hr", "HR"],
    ["education", "Education"],
    ["healthcare", "Healthcare"],
    ["marketing", "Marketing"],
    ["sales", "Sales"],
    ["admin", "Admin"],
    ["entry", "Graduate / entry-level"],
  ];
  const AGENCY_SECTOR_LABEL = Object.fromEntries(AGENCY_SECTORS);

  async function renderAgencies(app) {
    const [meta, data] = await Promise.all([
      fetchJson("data/meta.json"),
      fetchJson("data/agencies.json"),
    ]);
    const agencies = data.agencies || [];
    const countries = [];
    agencies.forEach((agency) => {
      if (!countries.some((item) => item.code === agency.country)) {
        countries.push({code: agency.country, name: agency.countryName});
      }
    });
    const params = new URLSearchParams(location.search);
    const state = {
      country: params.get("country") || "",
      sector: params.get("sector") || "",
    };
    app.innerHTML = shell(meta, "agencies",
      "<h1>Verified recruitment agencies</h1>" +
      "<p class='lede'>Agencies only, and only where an official licence or membership register could be checked. No named recruiters, and no personal phone numbers or email addresses.</p>" +
      "<div class='note'>" +
      "<p><strong>A genuine agency does not charge you to find you a job.</strong> In the UK, regulation 5 of the Conduct of Employment Agencies and Employment Businesses Regulations 2003 bans an agency from charging a work-seeker a fee for finding them work or for giving them information about jobs, apart from narrow exceptions written into those regulations.</p>" +
      "<p>In Nigeria, a private employment agency needs a recruiter’s licence from the Federal Ministry of Labour under section 23 of the Labour Act. The Gulf lists found for this page are domestic-worker registers, and those countries are not included here.</p>" +
      "<p><strong>Walk away if</strong> someone asks you to pay a fee, buy a starter kit, or pay for a visa or training before you have a job; the only contact is WhatsApp; the email is a personal name or a free webmail address; or the agency is not on the official register.</p>" +
      "<p>Report a UK agency to the <a href='https://www.gov.uk/government/organisations/employment-agency-standards-inspectorate'>Employment Agency Standards Inspectorate</a> or the <a href='https://www.rec.uk.com/jobseekers/making-a-complaint'>REC complaints process</a>. Report fraud to <a href='https://www.reportfraud.police.uk/'>Report Fraud</a>.</p>" +
      "</div>" +
      "<div class='panel'>" +
      "<p class='filter-label' id='agency-country-label'>Country</p>" +
      "<div class='chips' role='group' aria-labelledby='agency-country-label' id='agency-countries'>" +
      "<button type='button' class='chip' data-country=''>All listed</button>" +
      countries.map((item) => "<button type='button' class='chip' data-country='" + esc(item.code) + "'>" + esc(item.name) + "</button>").join("") +
      "</div>" +
      "<p class='filter-label' id='agency-sector-label'>Sector</p>" +
      "<div class='chips' role='group' aria-labelledby='agency-sector-label' id='agency-sectors'>" +
      "<button type='button' class='chip' data-sector=''>All sectors</button>" +
      AGENCY_SECTORS.map(([id, label]) => "<button type='button' class='chip' data-sector='" + id + "'>" + esc(label) + "</button>").join("") +
      "</div></div>" +
      "<p id='agency-count' class='muted' aria-live='polite'></p>" +
      "<div id='agency-list' class='directory'></div>" +
      "<h2>Countries not listed</h2>" +
      "<div class='directory'>" + (data.omitted || []).map(omittedCard).join("") + "</div>" +
      ((data.notes || []).map((note) => "<p class='muted'>" + esc(note) + "</p>").join(""))
    );
    const list = document.getElementById("agency-list");
    const count = document.getElementById("agency-count");
    function writeParams() {
      const next = new URLSearchParams();
      if (state.country) next.set("country", state.country);
      if (state.sector) next.set("sector", state.sector);
      const query = next.toString();
      const url = location.pathname + (query ? "?" + query : "");
      if (url !== location.pathname + location.search) history.replaceState(null, "", url);
    }
    function paint() {
      document.querySelectorAll("#agency-countries [data-country]").forEach((chip) => {
        chip.setAttribute("aria-pressed", String((chip.dataset.country || "") === state.country));
      });
      document.querySelectorAll("#agency-sectors [data-sector]").forEach((chip) => {
        chip.setAttribute("aria-pressed", String((chip.dataset.sector || "") === state.sector));
      });
      const matched = agencies.filter((agency) => {
        if (state.country && agency.country !== state.country) return false;
        if (state.sector && !(agency.sectors || []).includes(state.sector)) return false;
        return true;
      });
      count.textContent = matched.length + (matched.length === 1 ? " agency" : " agencies");
      list.innerHTML = matched.length
        ? matched.map(agencyCard).join("")
        : "<p class='empty panel'>No agencies match these filters.</p>";
      writeParams();
    }
    document.getElementById("agency-countries").addEventListener("click", (event) => {
      const chip = event.target.closest("[data-country]");
      if (!chip) return;
      state.country = chip.dataset.country || "";
      paint();
    });
    document.getElementById("agency-sectors").addEventListener("click", (event) => {
      const chip = event.target.closest("[data-sector]");
      if (!chip) return;
      state.sector = chip.dataset.sector || "";
      paint();
    });
    paint();
  }

  function agencyCard(agency) {
    const sectors = (agency.sectors || []).map((id) => (
      "<span class='tag'>" + esc(AGENCY_SECTOR_LABEL[id] || id) + "</span>"
    )).join("");
    const cities = (agency.cities || []).join(", ");
    const offices = agency.officeCount
      ? " <span class='muted'>" + esc(String(agency.officeCount)) + " offices on the register.</span>"
      : "";
    const phone = agency.phone
      ? "<p><strong>Phone</strong> " + esc(agency.phone) + "</p>"
      : "";
    const email = agency.email
      ? "<p><strong>Email</strong> <a href='mailto:" + esc(agency.email) + "'>" + esc(agency.email) + "</a></p>"
      : "";
    const register = agency.register || {};
    return (
      "<article class='card'>" +
      "<div class='card-top'><h3><a href='" + esc(safeUrl(agency.website)) + "' rel='noopener' target='_blank'>" + esc(agency.name) + "</a></h3>" +
      "<span class='badge good' title='Checked against the register named here.'>Licensed</span></div>" +
      "<p class='meta'>" + esc(agency.countryName || "") + (cities ? " · " + esc(cities) : "") + "</p>" +
      (agency.legalName ? "<p class='muted'>" + esc(agency.legalName) + "</p>" : "") +
      (sectors ? "<p class='badges'>" + sectors + "</p>" : "") +
      (agency.sectorNote ? "<p class='muted'>" + esc(agency.sectorNote) + "</p>" : "") +
      phone + email +
      "<p><a href='" + esc(safeUrl(agency.candidateUrl || agency.website)) + "' rel='noopener' target='_blank'>Register or send a CV</a>" +
      (agency.officesUrl ? " · <a href='" + esc(safeUrl(agency.officesUrl)) + "' rel='noopener' target='_blank'>Offices</a>" : "") +
      "</p>" +
      "<p class='muted'>Licensed: " + esc(register.name || "Official register") + ". <a href='" + esc(safeUrl(register.sourceUrl)) + "' rel='noopener' target='_blank'>Register entry</a>" +
      (register.companiesHouseUrl ? " · <a href='" + esc(safeUrl(register.companiesHouseUrl)) + "' rel='noopener' target='_blank'>Companies House</a> (" + esc(register.companiesHouseStatus || "checked") + ")" : "") +
      "." + offices + "</p>" +
      "<p class='muted'>Last verified " + esc(agency.lastVerified || "") + ".</p>" +
      "</article>"
    );
  }

  function omittedCard(item) {
    const link = item.url
      ? " <a href='" + esc(safeUrl(item.url)) + "' rel='noopener' target='_blank'>Official register</a>"
      : "";
    return "<article class='card'><h3>" + esc(item.name) + "</h3><p>" + esc(item.reason) + link + "</p></article>";
  }

  async function renderAbout(app) {
    const meta = await fetchJson("data/meta.json");
    app.innerHTML = shell(meta, "about",
      "<h1>How this works</h1>" +
      "<p class='lede'>JobRadar lists remote roles from public feeds, and on-site or hybrid roles in the United Kingdom, Kuwait, Saudi Arabia, the UAE, Qatar, and Nigeria. HR, marketing, education, admin, accounting and finance, and data and analytics each have a filter. Adding another country means one entry in the pipeline’s country list.</p>" +
      "<h2>Where the jobs come from</h2>" +
      "<p>Each role is badged <strong>Official</strong>, <strong>Employer direct</strong>, or <strong>Trusted board</strong>. Official means a government portal that publishes a feed we are allowed to reuse. Employer direct means the employer’s own career site, and only for a short list of established organisations. A trusted board has to be well known, established, and moderated, with a real company behind it. That is We Work Remotely (not its programming-only feed) and Reed, the UK board, when a key is set. The entry-level pages use official and employer roles, plus those two boards.</p>" +
      "<p>Remotive, Remote OK, Working Nomads, Jobicy, Himalayas, Arbeitnow, Adzuna and Jooble are not copied. Remotive is a real board, but it is smaller and not well known in these countries. The others are weakly moderated or they republish other sites’ ads. Crypto and niche developer companies are not copied either. Their names can still appear as links in the directory. Apply buttons open the original posting. Careerjet’s publisher terms do not allow a separate job database, so it is not used.</p>" +
      "<p>Verified recruitment agencies are a separate list. An agency is included only when it is on an official register. The page does not name individual recruiters or publish personal contact details. <a href='" + esc(href("agencies/")) + "'>Verified recruitment agencies</a>.</p>" +
      "<h2>Visa sponsorship</h2>" +
      "<p><strong>Licensed UK sponsor</strong> means the employer’s name matches the <a href='https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers'>Home Office Register of Licensed Sponsors</a> (Worker and Temporary Worker), published under the Open Government Licence. The match is the full name after removing words such as Ltd and Limited, or a single-word brand plus Bank, Payments, Technologies, Services, Airways, or University. A shared word inside a longer name is not enough. A match does not mean this particular role comes with a certificate of sponsorship.</p>" +
      "<p><strong>Sponsors visas</strong> means the posting itself says sponsorship is available, for example “visa sponsorship”, “Skilled Worker visa”, or “relocation and visa support”.</p>" +
      "<p><strong>No sponsorship</strong> means the posting says sponsorship is not available, or that it is only for people who already have the right to work, or for UK nationals only.</p>" +
      "<p>If none of that is said, the role is “Sponsorship not mentioned”. In Kuwait, Saudi Arabia, the UAE, and Qatar, employers usually arrange the work visa for expatriate hires. That is noted on the card, and the role is still not badged as sponsoring unless the posting says so.</p>" +
      "<p class='note'>Confirm sponsorship, eligibility, and the location with the employer before you apply. This site is a reading aid, not immigration advice.</p>" +
      "<p>The sponsor register is refreshed about once a week. Last updated <time data-updated>" + esc(formatUpdated(meta.updatedAt)) + "</time>.</p>"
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
    if (section.id === "government-portals") {
      extra = "<p>These are the official places to apply. JobRadar copies vacancies only when a portal publishes a feed and its terms allow reuse. The note on each card says how to apply there yourself.</p>";
    }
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
