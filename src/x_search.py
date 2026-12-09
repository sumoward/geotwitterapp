from dataclasses import dataclass

import requests

RECENT_SEARCH_URL = "https://api.x.com/2/tweets/search/recent"
RADIUS_KM = 10


@dataclass(frozen=True)
class Post:
    id: str
    text: str
    username: str | None
    coordinates: tuple[float, float] | None


class SearchError(Exception):
    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


def exact_coordinates(post: dict) -> tuple[float, float] | None:
    point = (post.get("geo") or {}).get("coordinates") or {}
    pair = point.get("coordinates")
    if point.get("type") != "Point" or not isinstance(pair, list) or len(pair) != 2:
        return None
    longitude, latitude = pair
    if (
        type(latitude) in (int, float)
        and type(longitude) in (int, float)
        and -90 <= latitude <= 90
        and -180 <= longitude <= 180
    ):
        return latitude, longitude
    return None


def search_posts(token: str, latitude: float, longitude: float) -> list[Post]:
    try:
        result = requests.get(
            RECENT_SEARCH_URL,
            headers={"Authorization": f"Bearer {token}"},
            params={
                "query": f"point_radius:[{longitude:.6f} {latitude:.6f} {RADIUS_KM}km]",
                "max_results": 25,
                "tweet.fields": "author_id,geo",
                "expansions": "author_id",
                "user.fields": "username",
            },
            timeout=(3.05, 8),
            allow_redirects=False,
        )
    except requests.Timeout:
        raise SearchError("X search timed out. Try again later.", 504) from None
    except requests.RequestException:
        raise SearchError("Could not reach X search. Try again later.") from None

    if result.status_code in {401, 402, 403}:
        raise SearchError("X denied the search. Check the bearer token and API access.", 503)
    if result.status_code == 429:
        raise SearchError("X search quota exceeded. Try again later.", 503)
    if result.status_code != 200:
        raise SearchError("X search is unavailable. Try again later.")

    try:
        payload = result.json()
        usernames = {user["id"]: user["username"] for user in payload.get("includes", {}).get("users", [])}
        return [
            Post(
                id=post["id"],
                text=post["text"],
                username=usernames.get(post.get("author_id")),
                coordinates=exact_coordinates(post),
            )
            for post in payload.get("data", [])
        ]
    except (AttributeError, KeyError, TypeError, ValueError):
        raise SearchError("X returned an unreadable search response.") from None
