"""Confluence access for Cloud (REST v2), Data Center (REST v1) and a demo mode."""
from dataclasses import dataclass
from urllib.parse import urlsplit


@dataclass
class Page:
    page_id: str
    title: str
    space: str
    url: str
    version: int
    updated_at: str
    html: str


class ConfluenceClient:
    def __init__(self, kind: str, base_url: str, email: str, token: str, http=None):
        self.kind = kind
        self.base_url = base_url.rstrip("/")
        if http is None:
            import httpx

            http = httpx.Client(timeout=30)
        self.http = http
        self.email = email
        self.token = token

    def _get(self, path: str, email: str, token: str, params=None):
        # Never send credentials to a host other than the configured one.
        if path.startswith("http"):
            if urlsplit(path).netloc != urlsplit(self.base_url).netloc:
                raise ValueError(f"Refusing to follow link to another host: {path}")
            url = path
        else:
            context = urlsplit(self.base_url).path
            if context and path.startswith(context + "/"):
                path = path[len(context):]
            url = self.base_url + path

        headers = {"Accept": "application/json"}
        kwargs = {"params": params, "headers": headers}
        if self.kind == "cloud":
            kwargs["auth"] = (email, token)
        else:
            headers["Authorization"] = f"Bearer {token}"
        return self.http.get(url, **kwargs)

    def _json(self, path: str, params=None) -> dict:
        response = self._get(path, self.email, self.token, params)
        response.raise_for_status()
        return response.json()

    def _paginate(self, path: str, params: dict):
        while path:
            data = self._json(path, params)
            yield from data.get("results", [])
            # The "next" link already contains the query string.
            path, params = data.get("_links", {}).get("next"), None

    def iter_pages(self, space_key: str):
        """Yield every current page of a space. Raises if any request fails."""
        if self.kind == "cloud":
            spaces = self._json("/wiki/api/v2/spaces", {"keys": space_key}).get("results", [])
            if not spaces:
                raise ValueError(f"Space not found or not visible: {space_key}")
            path = f"/wiki/api/v2/spaces/{spaces[0]['id']}/pages"
            params = {"body-format": "storage", "status": "current", "limit": 50}
            web_base = self.base_url + "/wiki"
        else:
            path = "/rest/api/content"
            params = {"spaceKey": space_key, "type": "page",
                      "expand": "body.storage,version", "limit": 50}
            web_base = self.base_url

        for raw in self._paginate(path, params):
            version = raw.get("version", {})
            yield Page(
                page_id=str(raw["id"]),
                title=raw["title"],
                space=space_key,
                url=web_base + raw.get("_links", {}).get("webui", ""),
                version=int(version.get("number", 0)),
                updated_at=version.get("createdAt") or version.get("when") or "",
                html=raw.get("body", {}).get("storage", {}).get("value", ""),
            )

    def can_read(self, page_id: str, email: str, token: str) -> bool:
        """Ask Confluence whether THIS user can read the page. Fails closed."""
        prefix = "/wiki/api/v2/pages/" if self.kind == "cloud" else "/rest/api/content/"
        try:
            response = self._get(prefix + page_id, email, token)
            return response.status_code == 200 and str(response.json().get("id")) == page_id
        except Exception:
            return False


class DemoClient:
    """Lets you try the whole pipeline without a Confluence account."""

    def iter_pages(self, space_key: str):
        html = (
            "<h1>Introduction</h1><p>EDHv3 is the new data platform.</p>"
            "<h1>Migration Steps</h1><ol><li>Validate the datasets.</li>"
            "<li>Configure the ODBC connection.</li><li>Test the cubes.</li>"
            "<li>Validate the production jobs.</li></ol>"
            "<h1>Troubleshooting</h1>"
            "<p>If the ODBC connection fails, check the database permissions.</p>"
        )
        yield Page("123456", "EDHv3 Migration Guide", space_key,
                   "https://example.invalid/wiki/pages/123456", 1, "2026-12-20", html)

    def can_read(self, page_id: str, email: str, token: str) -> bool:
        return True