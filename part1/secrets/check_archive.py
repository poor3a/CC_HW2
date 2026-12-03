"""Check both saved images from the assignment against the supplied demo marker."""

import argparse
import json
import tarfile
from pathlib import Path


def check(archive, marker):
    hits = []
    with tarfile.open(archive, "r:*") as saved:
        manifest = json.load(saved.extractfile("manifest.json"))
        for image in manifest:
            config = image["Config"]
            if marker in saved.extractfile(config).read():
                hits.append(("config", config))
            for index, layer_name in enumerate(image["Layers"], start=1):
                with tarfile.open(fileobj=saved.extractfile(layer_name), mode="r|*") as layer:
                    for member in layer:
                        if member.isfile() and marker in layer.extractfile(member).read():
                            hits.append((f"layer {index} ({layer_name})", member.name))
        for name in ("manifest.json", "index.json"):
            if name in saved.getnames() and marker in saved.extractfile(name).read():
                hits.append(("manifest", name))
    return hits


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive")
    parser.add_argument("--expect", choices=("present", "absent"), required=True)
    args = parser.parse_args()
    marker = Path("secret.txt").read_bytes().strip()
    if not marker:
        raise SystemExit("The assignment demo marker is empty")
    matches = check(args.archive, marker)
    print(f"{args.archive}: demo marker matches = {len(matches)}")
    for location, member in matches:
        print(f"{location}: {member} -> {marker.decode('utf-8')}")
    return 0 if bool(matches) == (args.expect == "present") else 1


if __name__ == "__main__":
    raise SystemExit(main())
