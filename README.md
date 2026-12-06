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

Live roles are taken only from official public APIs and RSS feeds that allow reuse, with a link back to each source:

- [Remotive](https://remotive.com/) API
- [Remote OK](https://remoteok.com/) API
- [We Work Remotely](https://weworkremotely.com/) RSS
- [Working Nomads](https://www.workingnomads.com/jobs) API
- [Jobicy](https://jobicy.com/) API
- [Himalayas](https://himalayas.app/) API
- [Arbeitnow](https://www.arbeitnow.com/) API, including the UK board

Company openings come from public Greenhouse, Lever, Ashby, Workable, Breezy, SmartRecruiters, Recruitee, and Personio job boards when a company publishes one. Remote roles are kept. On-site and hybrid roles are kept when the location is in one of the countries above. Apply buttons open the original posting.

Reed, Adzuna, and Jooble are built in and add nothing until a key is stored as a GitHub Actions secret. The refresh skips them cleanly when the secret is missing.

| Secret | What it unlocks | Where to get a free key |
| --- | --- | --- |
| `REED_API_KEY` | UK jobs from Reed | [Reed Jobseeker API](https://www.reed.co.uk/developers/jobseeker) |
| `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` | UK jobs from Adzuna | [Adzuna API signup](https://developer.adzuna.com/signup) |
| `JOOBLE_API_KEYS` | One JSON object, for example `{"gb":"...","ae":"...","sa":"...","qa":"...","kw":"...","ng":"..."}` | A separate free key on each country’s page: [UK](https://uk.jooble.org/api/about), [UAE](https://ae.jooble.org/api/about), [Saudi Arabia](https://sa.jooble.org/api/about), [Qatar](https://qa.jooble.org/api/about), [Kuwait](https://kw.jooble.org/api/about), [Nigeria](https://ng.jooble.org/api/about) |
| `JOOBLE_API_KEY_GB`, `JOOBLE_API_KEY_AE`, `JOOBLE_API_KEY_SA`, `JOOBLE_API_KEY_QA`, `JOOBLE_API_KEY_KW`, `JOOBLE_API_KEY_NG` | The same Jooble feeds, one secret per country | Same pages as above |
| `JOOBLE_API_KEY` | Jooble’s UK feed only | [UK Jooble API](https://uk.jooble.org/api/about) |

Add the secret under **Settings → Secrets and variables → Actions**, then run **Refresh and deploy**. Adzuna asks that each listing be credited to Adzuna, which the apply link does. Jooble allows the results to be shown on your own site. Reed’s jobseeker key is free; the apply link goes back to Reed.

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
