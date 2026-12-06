# Remote Work Hub

A public, phone-friendly site of live remote jobs and the [awesome-remote-job](https://github.com/lukasz-madon/awesome-remote-job) directory.

Live site: [https://abdulraheemoki.github.io/remote-work-hub/](https://abdulraheemoki.github.io/remote-work-hub/)

It is aimed at a UK search across HR, marketing, digital marketing, education, teaching, and student admin, and it also keeps the rest of the directory. There is no login and no server. The pages are static files.

## It updates itself

GitHub Actions refreshes the site **every 6 hours**. The workflow re-reads the upstream list, so a new entry there shows up on its own. It also fetches the public job feeds and company career-page feeds.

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

Company openings come from public Greenhouse, Lever, Ashby, Workable, Breezy, SmartRecruiters, Recruitee, and Personio job boards when a company publishes one. Apply buttons open the original posting.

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
