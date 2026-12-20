"""Validate the editable project against downloaded Microsoft schemas."""

import json
from jsonschema import validators
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT7
from powerbi.build import PRIVATE, PROJECT, BASE


def verify():
    docs = [
        json.loads(f.read_bytes())
        for f in PRIVATE.glob("*.json")
        if f.name != "main.json"
    ]
    registry = Registry().with_resources(
        (d["$id"], Resource.from_contents(d, default_specification=DRAFT7))
        for d in docs
        if "$id" in d
    )
    byid = {d["$id"]: d for d in docs if "$id" in d}
    theme = json.loads((PRIVATE / "main.json").read_bytes())
    paths = [
        *PROJECT.rglob("*.json"),
        *PROJECT.glob("*.pbip"),
        *PROJECT.glob("*/*.pbir"),
        *PROJECT.glob("*/*.pbism"),
        BASE / "themes/ReviewNexus.json",
    ]
    count = 0
    for p in paths:
        if ".pbi" in p.parts or p.name.startswith("."):
            continue
        j = json.loads(p.read_bytes())
        sch = theme if p.name == "ReviewNexus.json" else byid[j["$schema"]]
        v = validators.validator_for(sch)(sch, registry=registry)
        for error in v.iter_errors(j):
            print(p.name, error.json_path, error.message[:300])
            raise ValueError(p.name)
        count += 1
    print("Schemas passed", count)


if __name__ == "__main__":
    verify()
