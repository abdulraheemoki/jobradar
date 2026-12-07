# JobRadar

Remote and on-site jobs in the UK, the Gulf, and Nigeria, with visa sponsorship marked. It is a public, phone-friendly site of live jobs and the [awesome-remote-job](https://github.com/lukasz-madon/awesome-remote-job) directory. The home page and the job filters give equal space to HR, marketing, education, admin, accounting and finance, and data and analytics.

GitHub Pages publishes it at `https://abdulraheemoki.github.io/` plus the repository name. The address is filled in when the site is built, from the repository name, so renaming the repository does not leave old links in the pages.

The home page is the UK entry-level list. The same list has its own address for each place: `entry-level/uk/`, `entry-level/nigeria/`, `entry-level/uae/`, `entry-level/saudi-arabia/`, `entry-level/qatar/` and `entry-level/kuwait/`. Every role, at every level, is one click away on the jobs page.

It is aimed at a UK search across HR, marketing, digital marketing, education, teaching, and student admin, and it also keeps the rest of the directory. There is no login and no server. The pages are static files.

## It updates itself

GitHub Actions refreshes the site **every 6 hours**. The workflow re-reads the upstream list, so a new entry there shows up on its own. It also fetches the public job feeds and company career-page feeds.

GitHub turns scheduled workflows off after 60 days without a commit. A weekly keepalive commit (`.github/workflows/keepalive.yml`) writes a timestamp with the Actions token so the schedule stays switched on. Workflow runs themselves do not count as repository activity, and the default Actions token cannot re-enable a disabled workflow.

To refresh sooner: open the **Actions** tab, choose **Refresh and deploy**, and click **Run workflow**.

If a single feed fails, the site keeps the last successful copy of that feed and records the failure in the build log.

## Where the jobs come from

Live roles are copied only from three kinds of source. Each card is badged **Official**, **Employer direct**, or **Trusted board**.

- **Official.** A government or public-sector portal, and only when it publishes a vacancy feed whose terms allow reuse. The portals that do not are listed on Government & official portals, with how to apply.
- **Employer direct.** The employer’s own career site, for a short list of established organisations (UK banks and payments companies, Careem in Dubai, Moniepoint, Kuda and FairMoney in Nigeria, and well-known remote employers such as GitLab, Mozilla, Coursera and Khan Academy). Crypto companies and niche developer shops are not copied.
- **Trusted board.** Only a board that is well known, established, and moderated, with a real company behind it. That is [We Work Remotely](https://weworkremotely.com/) (not its programming-only feed) and [Reed](https://www.reed.co.uk/) when a key is set. Employers post the ads on both.

Remotive stays a directory link. It has an API, but it is a smaller remote board and is not well known in the UK, the Gulf, or Nigeria. Remote OK, Working Nomads, Jobicy, Himalayas, Arbeitnow, Adzuna and Jooble are not copied either. They are weakly moderated or they republish other sites’ ads.

Company openings that are copied come from that employer’s public Greenhouse, Lever, Ashby, Workable, Breezy, SmartRecruiters, Recruitee, or Personio board. Apply buttons open the original posting.

| Secret | What it unlocks | Where to get a key |
| --- | --- | --- |
| `REED_API_KEY` | UK jobs from Reed, badged Trusted board. Anonymous advertisers and scam wording are dropped. | [Reed Jobseeker API](https://www.reed.co.uk/developers/jobseeker) |
| `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` | UK jobs from Adzuna, badged Aggregator, verified advertiser. A named advertiser is required. | [Adzuna API signup](https://developer.adzuna.com/signup) |
| `JOOBLE_API_KEY` | Jooble’s UK feed only. Same badge and filters as Adzuna. | [UK Jooble API](https://uk.jooble.org/api/about) |
| `JOOBLE_API_KEY_AE`, `JOOBLE_API_KEY_SA`, `JOOBLE_API_KEY_QA`, `JOOBLE_API_KEY_KW`, `JOOBLE_API_KEY_NG` | The same Jooble feed for that country. | [UAE](https://ae.jooble.org/api/about), [Saudi Arabia](https://sa.jooble.org/api/about), [Qatar](https://qa.jooble.org/api/about), [Kuwait](https://kw.jooble.org/api/about), [Nigeria](https://ng.jooble.org/api/about) |
| `JOOBLE_API_KEYS` | Optional JSON object, for example `{"gb":"...","ae":"...","sa":"...","qa":"...","kw":"...","ng":"..."}`, instead of the separate country secrets. | Same pages as above |
| `CAREERJET_API_KEY` | Recognised, but listings are not stored. Careerjet’s publisher terms forbid an independent job database and each call needs the visitor’s IP. | [Careerjet publisher signup](https://www.careerjet.com/partners/register/as-publisher) |

Add each secret under **Settings → Secrets and variables → Actions**, then run **Refresh and deploy**. Until a secret is set, that feed adds nothing. Reed’s apply link goes back to Reed. Adzuna and Jooble links go back to their listings.

Careerjet is not used: its publisher terms do not allow a separate job database. Find a job (DWP), Bayt, GulfTalent, Naukrigulf, Jobberman, and MyJobMag have no sanctioned feed for republishing, so they are links on the Country job boards page.

The UK **Licensed sponsor** badge uses the [Home Office Register of Licensed Sponsors](https://www.gov.uk/government/publications/register-of-licensed-sponsors-workers) (Open Government Licence). The workflow refreshes that file about once a week.

Boards that do not offer a permitted feed, including Upwork and Wellfound, stay as directory cards. The site does not scrape them.

## Credits

The directory is from [awesome-remote-job](https://github.com/lukasz-madon/awesome-remote-job) by [Lukasz Madon](https://github.com/lukasz-madon), dedicated to the public domain under [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Job text remains with the boards and employers who published it.

## GitHub Pages

The site is published by the **Refresh and deploy** workflow. In the repository settings, **Pages → Build and deployment → Source** must be **GitHub Actions**.

## For developers

```bash
python scripts/test_logic.py
python scripts/pipeline.py
python -m http.server 8765 --directory site
```

Generated JSON lives in `site/data/`. The last good feed copies live in `cache/` and are reused when a source fails.
