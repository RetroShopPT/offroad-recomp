"""Lint a signed Sparkle delta catalogue against a reviewed release matrix, offline."""
import argparse
import base64
import json
from pathlib import Path
import plistlib
import re
import subprocess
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
    require(len(base64.b64decode(value, validate=True)) == 64, "invalid signature metadata")


def trusted_key(bundle, policy):
    info = plistlib.loads((bundle / "Contents" / "Info.plist").read_bytes())
    require(info["CFBundleIdentifier"] == policy["bundle"], "unexpected trusted app")
    key = info["SUPublicEDKey"]
    require(isinstance(key, str) and len(base64.b64decode(key, validate=True)) == 32,
            "invalid Sparkle public key")
    return key


# Node's built-in Ed25519 verifier reads the exact bytes from stdin. No
# external packages, archive extraction, private keys or network required.
VERIFY = """
const { createPublicKey, verify } = require("node:crypto");
const { readFileSync } = require("node:fs");
const key = createPublicKey({
  format: "jwk",
  key: { kty: "OKP", crv: "Ed25519", x: Buffer.from(process.argv[1], "base64").toString("base64url") }
});
if (!verify(null, readFileSync(0), key, Buffer.from(process.argv[2], "base64"))) process.exit(2);
"""


def authenticate(key, data, signature, label):
    result = subprocess.run(["node", "-e", VERIFY, "--", key, signature],
                            input=data, capture_output=True, timeout=30)
    require(result.returncode in (0, 2), "Ed25519 verifier failed (requires Node.js 18+)")
    require(result.returncode == 0, f"invalid Ed25519 signature for {label}")


def check(data, policy, sizes=None, *, key=None, payloads=(), directory=None):
    require(not (payloads and directory), "use selected payloads or a complete directory")
    require(key or not (payloads or directory), "payload verification requires --verify-bundle")
    trailer = TRAILER.search(data)
    require(trailer is not None, "missing signed catalogue trailer")
    require(trailer.start() == int(trailer[2]), "signed catalogue byte count changed")
    check_signature(trailer[1])
    if key is not None:
        authenticate(key, data[:trailer.start()], trailer[1].decode("ascii"), "catalogue")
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
    if directory is not None:
        for name in files:
            require(re.fullmatch(r"[a-zA-Z0-9_-]+[.]delta", name), "unsafe payload name")
        payloads = [directory / name for name in files]
    seen = set()
    for path in payloads:
        name = path.name
        require(name in files and name not in seen, f"unexpected or duplicate payload {name}")
        seen.add(name)
        length, signature = files[name]
        require(not path.is_symlink() and path.is_file(), f"expected regular file {name}")
        require(path.stat().st_size == length, f"wrong size for {name}")
        content = path.read_bytes()
        require(len(content) == length, f"changed size for {name}")
        authenticate(key, content, signature, name)
    return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--policy", type=Path, default=Path(__file__).with_name("offroad.json"))
    parser.add_argument("--tree", type=Path, help="Local GitHub Git tree JSON for the same revision")
    parser.add_argument("--verify-bundle", type=Path, help="Trusted local app with SUPublicEDKey")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--payload", type=Path, action="append", default=[],
                      help="Authenticate a local delta (repeatable)")
    mode.add_argument("--payload-dir", type=Path, help="Require every listed file in this directory")
    args = parser.parse_args()
    try:
        sizes = None
        if args.tree:
            tree = json.loads(args.tree.read_bytes())
            require(not tree.get("truncated"), "incomplete Git tree")
            sizes = {e["path"]: e["size"] for e in tree["tree"] if e["type"] == "blob"}
        policy = json.loads(args.policy.read_bytes())
        key = trusted_key(args.verify_bundle, policy) if args.verify_bundle else None
        count = check(args.catalog.read_bytes(), policy, sizes, key=key,
                      payloads=args.payload, directory=args.payload_dir)
    except (OSError, ValueError, ET.ParseError, KeyError, TypeError,
            plistlib.InvalidFileException, subprocess.TimeoutExpired) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    verified = count if args.payload_dir else len(args.payload)
    status = (f"Ed25519 verified: catalogue and {verified}/{count} payloads."
              if key else "Signatures not authenticated.")
    print(f"PASS: {len(policy['releases'])} releases, {count} payloads"
          + (", sizes matched" if sizes is not None else "") + ". " + status)
    return 0


if __name__ == "__main__":
    sys.exit(main())
