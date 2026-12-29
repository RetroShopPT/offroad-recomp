"""Lint a signed Sparkle delta catalogue against a reviewed release matrix, offline."""
import argparse
import base64
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

NS = "{http://www.andymatuschak.org/xml-namespaces/sparkle}"
TRAILER = re.compile(rb"<!-- sparkle-signatures:\s+edSignature: (\S+)\s+length: (\d+)\s+-->\s*\Z")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def one(node, tag):
    children = node.findall(tag)
    require(len(children) == 1, f"expected one {tag}")
    return children[0]


def check_signature(value):
    # Only the shape is checked. Sparkle must authenticate both feed and payload.
    require(len(base64.b64decode(value, validate=True)) == 64, "invalid signature metadata")


def check(data, policy, sizes=None):
    trailer = TRAILER.search(data)
    require(trailer is not None, "missing signed catalogue trailer")
    require(trailer.start() == int(trailer[2]), "signed catalogue byte count changed")
    check_signature(trailer[1])
    root = ET.fromstring(data)
    require(root.tag == "rss", "expected RSS catalogue")
    channel = one(root, "channel")
    require(one(channel, NS + "bundleIdentifier").text == policy["bundle"], "wrong app")
    pending = {entry["build"]: entry for entry in policy["releases"]}
    require(len(pending) == len(policy["releases"]) > 0, "invalid release matrix")
    files = {}

    def enclosure(node, name):
        require(node.get("url") == name, f"expected payload {name}")
        length = int(node.get("length", "0"))
        signature = node.get(NS + "edSignature", "")
        check_signature(signature)
        require(length > 0, f"missing payload length for {name}")
        if sizes is not None:
            require(sizes.get(name) == length, f"missing or incorrect payload size for {name}")
        record = (length, signature)
        require(files.setdefault(name, record) == record, f"conflicting metadata for {name}")

    for item in channel.findall("item"):
        build = one(item, NS + "version").text
        require(build in pending, f"unexpected or duplicate build {build}")
        release = pending.pop(build)
        channels = [c.text for c in item.findall(NS + "channel")]
        expected = release["channel"]
        require(channels == ([expected] if expected else []), f"wrong channel for {build}")
        deltas = dict(release["deltas"])
        require(deltas and all(0 < int(src) < int(build) for src in deltas), "invalid source build")
        for tag, value in [("shortVersionString", release["version"]),
                           ("minimumSystemVersion", release["minimumOS"]),
                           ("minimumUpdateVersion", min(deltas, key=int))]:
            require(one(item, NS + tag).text == value, f"incorrect {tag} for {build}")
        main = one(item, "enclosure")
        require(NS + "deltaFrom" not in main.attrib, "unexpected source on primary enclosure")
        enclosure(main, release["primary"])
        for patch in one(item, NS + "deltas").findall("enclosure"):
            source = patch.get(NS + "deltaFrom")
            require(source in deltas, f"unexpected or duplicate source {source} for {build}")
            enclosure(patch, deltas.pop(source))
        require(not deltas, f"missing source builds for {build}: {sorted(deltas)}")
    require(not pending, f"missing builds: {sorted(pending)}")
    return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--policy", type=Path, default=Path(__file__).with_name("offroad.json"))
    parser.add_argument("--tree", type=Path, help="Local GitHub Git tree JSON for the same revision")
    args = parser.parse_args()
    try:
        sizes = None
        if args.tree:
            tree = json.loads(args.tree.read_bytes())
            require(not tree.get("truncated"), "incomplete Git tree")
            sizes = {e["path"]: e["size"] for e in tree["tree"] if e["type"] == "blob"}
        policy = json.loads(args.policy.read_bytes())
        count = check(args.catalog.read_bytes(), policy, sizes)
    except (OSError, ValueError, ET.ParseError, KeyError, TypeError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print(f"PASS: {len(policy['releases'])} releases, {count} payloads"
          + (", sizes matched" if sizes is not None else "") + ". Signatures not authenticated.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
