from pathlib import Path
import requests, concurrent.futures

root = "https://developer.microsoft.com/json-schemas/fabric/item/"
paths = [
    "report/definition/" + s
    for s in [
        "visualContainer/2.1.0",
        "report/2.1.0",
        "page/2.0.0",
        "pagesMetadata/1.0.0",
        "versionMetadata/1.0.0",
    ]
] + ["report/definitionProperties/2.0.0", "semanticModel/definitionProperties/1.0.0"]
urls = [root + p + "/schema.json" for p in paths] + [
    "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
    "https://raw.githubusercontent.com/microsoft/powerbi-desktop-samples/main/Report%20Theme%20JSON%20Schema/reportThemeSchema-2.152.json",
]
Path("reports/phase3").mkdir(parents=True, exist_ok=True)


def get(url):
    try:
        r = requests.get(url, timeout=25)
        print(r.status_code, url.split("/")[-3], flush=True)
        if r.ok:
            j = r.json()
            Path(
                "reports/phase3/"
                + url.split("/")[-3]
                + ("-sm" if "semanticModel" in url else "")
                + ".json"
            ).write_bytes(r.content)
    except requests.RequestException:
        raise


with concurrent.futures.ThreadPoolExecutor(6) as pool:
    list(pool.map(get, urls))
from pathlib import Path
import re, requests, concurrent.futures, json
from urllib.parse import urljoin

folder = Path("reports/phase3")


def refs():
    d = {}
    for f in folder.glob("*.json"):
        j = json.loads(f.read_bytes())
        if "$id" in j:
            d[j["$id"]] = j
    return d


def get(url):
    assert url.startswith("https://developer.microsoft.com/json-schemas/fabric/")
    r = requests.get(url, timeout=30)
    print(url, r.status_code)
    r.raise_for_status()
    j = r.json()
    j["$id"] = url
    (folder / ("-".join(url.split("/")[-3:]))).write_text(json.dumps(j))


for i in range(5):
    d = refs()
    todo = {
        urljoin(k, s)
        for k, v in d.items()
        for s in re.findall('"\\$ref": "([^"#]+)', json.dumps(v))
    } - set(d)
    if not todo:
        break
    with concurrent.futures.ThreadPoolExecutor(5) as pool:
        list(pool.map(get, todo))
