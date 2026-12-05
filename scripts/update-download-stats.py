import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen


# Match published binaries and packages so verification files and metadata stay out.
PACKAGE_NAME = re.compile(
    r"bgit-(?P<desktop>desktop-)?(?:linux|darwin|windows)-"
    r"(?:amd64|arm64|386|arm|universal)(?:-installer)?"
    r"(?:\.(?:exe|msi|deb|appimage|dmg|zip|tar\.gz))?",
    re.IGNORECASE,
)


def list_items(url, headers):
    while url:
        with urlopen(Request(url, headers=headers), timeout=30) as response:
            items = json.load(response)
            if not isinstance(items, list):
                raise ValueError(f"Expected a list from {url}")
            yield from items
            next_page = re.search(r'<([^>]+)>;\s*rel="next"', response.headers.get("Link", ""))
            url = next_page.group(1) if next_page else None


def collect_downloads(api_url, repository, token):
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    releases_url = f"{api_url}/repos/{repository}/releases"
    cli_downloads = desktop_downloads = 0
    for release in list_items(f"{releases_url}?per_page=100", headers):
        if release["draft"]:
            continue
        assets_url = f"{releases_url}/{release['id']}/assets?per_page=100"
        for asset in list_items(assets_url, headers):
            package = PACKAGE_NAME.fullmatch(asset["name"])
            if package is None:
                continue
            if package["desktop"]:
                desktop_downloads += asset["download_count"]
            else:
                cli_downloads += asset["download_count"]
    return cli_downloads, desktop_downloads


def main(output_path):
    cli_downloads, desktop_downloads = collect_downloads(
        os.environ.get("GITHUB_API_URL", "https://api.github.com"),
        os.environ["GITHUB_REPOSITORY"],
        os.environ.get("GITHUB_TOKEN"),
    )
    stats = {
        "cli_downloads": cli_downloads,
        "desktop_downloads": desktop_downloads,
        "total_downloads": cli_downloads + desktop_downloads,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    output_path.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
