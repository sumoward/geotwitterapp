# geotwitterapp

Search X (formerly Twitter) for recent posts near a latitude and longitude. Results show up in a list; posts with exact coordinates also appear on an interactive map. This is an on-demand search app, not a stream or a complete archive.

## Setup

You need Python 3.10 or newer and an X developer app with access to the [Recent Search endpoint](https://docs.x.com/x-api/posts/search-recent-posts) and the [`point_radius` operator](https://docs.x.com/x-api/posts/search/integrate/operators). API access, quota, and charges depend on your X plan.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Set your app-only bearer token as `X_BEARER_TOKEN` in the local, git-ignored `.env` file. Load it into your shell before starting the app; the app does not read `.env` automatically. Never commit a live token.

```sh
set -a
source .env
set +a
python app.py
```

Open <http://127.0.0.1:8080> and submit decimal coordinates. Each search requests up to 25 posts from the last seven days within 10 km. X can return place-only matches: these are listed but not plotted. Sparse geotags can also mean no results. Missing access, rate limits, and upstream outages are reported separately from empty searches.

## Architecture and deployment

- `app.py` exposes Bottle routes and the WSGI callable `app:app`. It validates input with `src/coords_form.py`.
- `src/x_search.py` calls X API v2 directly with an explicit network timeout, normalizes results, and translates API failures into user-facing errors.
- `views/index_template.tpl` renders escaped results; `static/map.js` plots validated coordinates with Leaflet and OpenStreetMap. The list works without JavaScript, and no map file is generated on disk.

Coordinates are sent to X for search. When a map is shown, the browser also requests Leaflet assets and tiles from third parties; tile requests reveal the viewed area. The app does not persist searches. The built-in server is for local development only. For a shared deployment, configure a production WSGI server, HTTPS, and access controls or rate limits to protect your X quota. Review X Developer terms and the [OpenStreetMap tile usage policy](https://operations.osmfoundation.org/policies/tiles/) before deploying publicly.

## Checks

```sh
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m pytest
```

Tests use mocked responses and do not require credentials or network access. GitHub Actions runs the same checks on Python 3.10 and 3.14.

## Documentation

- [Wiki seed pages](wiki/Home.md), including [AI Lessons Learned](wiki/AI-Lessons-Learned.md) — to be published to the GitHub wiki
- [Contributing](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)

## Licence

MIT — see [LICENSE](LICENSE).
