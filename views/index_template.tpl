<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Nearby X posts</title>
  % if show_map:
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
          integrity="sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=" crossorigin="anonymous">
    <script defer src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"
            integrity="sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=" crossorigin="anonymous"></script>
    <script defer src="/static/map.js"></script>
  % end
</head>
<body>
  <main>
    <h1>Nearby X posts</h1>
    <p>Search for recent posts within 10 km of a latitude and longitude.</p>
    % if error:
      <p role="alert">{{error}}</p>
    % end
    <form action="/map" method="post">
      <p><label>Latitude <input name="latitude" type="number" step="any" min="-90" max="90" value="{{latitude}}" required></label></p>
      <p><label>Longitude <input name="longitude" type="number" step="any" min="-180" max="180" value="{{longitude}}" required></label></p>
      <button type="submit">Search</button>
    </form>
    % if posts is not None:
      <h2>Search results</h2>
      % if posts:
        % if show_map:
          <p>Only posts with exact coordinates appear on the map.</p>
          <div id="results-map" aria-label="Map of posts with exact coordinates"
               data-latitude="{{latitude}}" data-longitude="{{longitude}}" style="height: 24rem"></div>
        % else:
          <p>None of these posts has exact coordinates to plot.</p>
        % end
        <ul>
          % for post in posts:
            % if post.coordinates is not None:
              <li data-post-latitude="{{post.coordinates[0]}}" data-post-longitude="{{post.coordinates[1]}}">
            % else:
              <li>
            % end
              <a href="https://x.com/i/web/status/{{post.id}}">{{"@" + post.username if post.username else "View on X"}}</a>:
              {{post.text}}
            </li>
          % end
        </ul>
      % else:
        <p>No recent posts were found near those coordinates.</p>
      % end
    % end
  </main>
</body>
</html>
