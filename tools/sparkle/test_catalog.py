"""Synthetic catalogue metadata only. No signing material or game files."""
import base64
import unittest
from check_catalog import check

SIG = base64.b64encode(bytes(64)).decode()
POLICY = {"bundle": "org.example.game", "releases": [
    dict(channel="", build="12", version="1", minimumOS="13.0",
         primary="stable.delta", deltas={"11": "stable.delta"}),
    dict(channel="beta", build="13", version="2b", minimumOS="13.0",
         primary="test.delta", deltas={"12": "test.delta"}),
]}
SIZES = {"stable.delta": 25, "test.delta": 35}


def item(build, version, name, beta=False):
    channel = "<s:channel>beta</s:channel>" if beta else ""
    payload = f'url="{name}" length="{SIZES[name]}" s:edSignature="{SIG}"'
    return f"""<item>{channel}<s:version>{build}</s:version>
    <s:shortVersionString>{version}</s:shortVersionString>
    <s:minimumSystemVersion>13.0</s:minimumSystemVersion>
    <s:minimumUpdateVersion>{build-1}</s:minimumUpdateVersion>
    <enclosure {payload}/><s:deltas>
    <enclosure s:deltaFrom="{build-1}" {payload}/></s:deltas></item>"""


STABLE = item(12, "1", "stable.delta")
BETA = item(13, "2b", "test.delta", True)


def feed(body):
    xml = f"""<rss xmlns:s="http://www.andymatuschak.org/xml-namespaces/sparkle"><channel>
    <title>Versão</title><s:bundleIdentifier>org.example.game</s:bundleIdentifier>
    {body}</channel></rss>""".encode()
    return xml + f"<!-- sparkle-signatures:\nedSignature: {SIG}\nlength: {len(xml)}\n-->".encode()


class Catalog(unittest.TestCase):
    def test_both_orders(self):
        for body in [STABLE+BETA, BETA+STABLE]:
            self.assertEqual(check(feed(body), POLICY, SIZES), 2)

    def test_regressions(self):
        for body in [STABLE, BETA, STABLE+BETA+BETA,
                     STABLE+BETA.replace("<s:channel>beta</s:channel>", ""),
                     STABLE+BETA.replace("beta", "preview"),
                     STABLE+BETA.replace("13.0", "14.0"),
                     STABLE+BETA.replace('deltaFrom="12"', 'deltaFrom="11"'),
                     STABLE+BETA.replace("test.delta", "other.delta"),
                     STABLE+BETA.replace(SIG, "AA=="),
                     STABLE+BETA.replace('length="35"', 'length="36"', 1),
                     STABLE+BETA.replace("2b", "2c")]:
            with self.subTest(body=body), self.assertRaises(ValueError):
                check(feed(body), POLICY)

    def test_catalogue(self):
        data = feed(STABLE+BETA)
        for malformed in [b" "+data, data.replace(b"org.example", b"com.example"),
                          data.split(b"<!--")[0]]:
            with self.assertRaises(ValueError):
                check(malformed, POLICY)

    def test_missing_or_changed_payload(self):
        for sizes in [{}, dict(SIZES, **{"test.delta": 36})]:
            with self.assertRaises(ValueError):
                check(feed(STABLE+BETA), POLICY, sizes)


if __name__ == "__main__":
    unittest.main()
