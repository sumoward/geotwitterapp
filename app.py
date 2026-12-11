import os
from pathlib import Path
from urllib.parse import urlsplit

from bottle import Bottle, request, response, static_file, template

from src.coords_form import CoordsForm
from src.x_search import SearchError, search_posts

ROOT = Path(__file__).resolve().parent
DEFAULT_LATITUDE = "53.349137"
DEFAULT_LONGITUDE = "-6.247751"


def is_same_site_submission():
    source = request.get_header("Origin")
    if source is None:
        source = request.get_header("Referer")
    if source is None:
        return True
    try:
        parsed = urlsplit(source)
    except ValueError:
        return False
    host = request.get_header("Host", "")
    forwarded_hosts = request.get_header("X-Forwarded-Host", "").split(",")
    allowed_hosts = {entry.strip().lower() for entry in [host, *forwarded_hosts] if entry.strip()}
    return parsed.scheme in {"http", "https"} and parsed.netloc.lower() in allowed_hosts


def create_app():
    app = Bottle()

    def render(latitude=DEFAULT_LATITUDE, longitude=DEFAULT_LONGITUDE, error=None, posts=None):
        response.set_header("Cache-Control", "no-store")
        response.set_header("Referrer-Policy", "strict-origin-when-cross-origin")
        return template(
            "index_template",
            template_lookup=[str(ROOT / "views")],
            latitude=latitude,
            longitude=longitude,
            error=error,
            posts=posts,
            show_map=posts is not None and any(post.coordinates is not None for post in posts),
        )

    @app.get("/")
    def index():
        return render()

    @app.get("/static/map.js")
    def map_script():
        return static_file("map.js", root=str(ROOT / "static"))

    @app.post("/map")
    def nearby():
        if not is_same_site_submission():
            response.status = 403
            return render(error="Submit searches from this site.")

        form = CoordsForm(request.forms)
        if not form.validate():
            response.status = 400
            return render(
                latitude=request.forms.get("latitude", ""),
                longitude=request.forms.get("longitude", ""),
                error="Enter a latitude from −90 to 90 and a longitude from −180 to 180.",
            )

        latitude, longitude = form.latitude.data, form.longitude.data
        token = os.getenv("X_BEARER_TOKEN", "").strip()
        if not token:
            response.status = 503
            return render(latitude, longitude, "Search is not configured. Set X_BEARER_TOKEN.")

        try:
            posts = search_posts(token, latitude, longitude)
        except SearchError as exc:
            response.status = exc.status
            return render(latitude, longitude, str(exc))
        return render(latitude, longitude, posts=posts)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8080)
