"""Offline signature checks with tiny synthetic releases and transient test keys."""
import base64
import json
from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile
import unittest

from check_catalog import TRAILER, check, trusted_key
from test_catalog import BETA, POLICY, SIG, SIZES, STABLE, feed

# Sign two dummy payloads, then the XML containing their signatures. Only
# the public key and signed XML leave the process.
FIXTURE = """
const { generateKeyPairSync, sign } = require("node:crypto");
const { privateKey, publicKey } = generateKeyPairSync("ed25519");
const encode = data => sign(null, data, privateKey).toString("base64");
let body = require("node:fs").readFileSync(0, "utf8");
for (const length of [25, 35]) {
  const value = encode(Buffer.alloc(length));
  body = body.replace(process.argv[1], value).replace(process.argv[1], value);
}
const key = Buffer.from(publicKey.export({format: "jwk"}).x, "base64url").toString("base64");
console.log(JSON.stringify({key, body, signature: encode(Buffer.from(body))}));
"""


@unittest.skipUnless(shutil.which("node"), "requires Node.js 18+")
class Verified(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        xml = feed(STABLE + BETA)
        tail = TRAILER.search(xml)
        fixture = json.loads(subprocess.check_output(
            ["node", "-e", FIXTURE, "--", SIG], input=xml[:tail.start()], timeout=30))
        cls.key = fixture["key"]
        cls.xml = fixture["body"].encode() + tail[0].replace(SIG.encode(), fixture["signature"].encode())

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        for name, length in SIZES.items():
            (self.directory / name).write_bytes(bytes(length))

    def test_complete(self):
        app = self.directory / "Demo.app"
        (app / "Contents").mkdir(parents=True)
        info = {"CFBundleIdentifier": POLICY["bundle"], "SUPublicEDKey": self.key}
        (app / "Contents/Info.plist").write_bytes(plistlib.dumps(info))
        key = trusted_key(app, POLICY)
        self.assertEqual(check(self.xml, POLICY, SIZES, key=key, directory=self.directory), 2)
        with self.assertRaisesRegex(ValueError, "unexpected trusted app"):
            trusted_key(app, {"bundle": "org.example.other"})

    def test_broken_catalogue(self):
        with self.assertRaisesRegex(ValueError, "invalid Ed25519"):
            check(self.xml.replace(b"Vers", b"Text"), POLICY, key=self.key)

    def test_wrong_trust_anchor(self):
        with self.assertRaisesRegex(ValueError, "invalid Ed25519"):
            check(self.xml, POLICY, key=base64.b64encode(bytes(range(32))).decode())

    def test_corrupted_payload(self):
        path = self.directory / "test.delta"
        path.write_bytes(b"X" * SIZES[path.name])
        with self.assertRaisesRegex(ValueError, "invalid Ed25519 signature for test.delta"):
            check(self.xml, POLICY, key=self.key, payloads=[path])

    def test_partial_and_complete(self):
        (self.directory / "test.delta").unlink()
        selected = self.directory / "stable.delta"
        self.assertEqual(check(self.xml, POLICY, key=self.key, payloads=[selected]), 2)
        with self.assertRaisesRegex(ValueError, "expected regular file"):
            check(self.xml, POLICY, key=self.key, directory=self.directory)
        with self.assertRaisesRegex(ValueError, "duplicate payload"):
            check(self.xml, POLICY, key=self.key, payloads=[selected, selected])

    def test_no_trust_anchor(self):
        with self.assertRaisesRegex(ValueError, "requires --verify-bundle"):
            check(self.xml, POLICY, directory=self.directory)


if __name__ == "__main__":
    unittest.main()
