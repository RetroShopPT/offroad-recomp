# Check the Sparkle release matrix

Run from the repository root with Python 3.9 or later and GitHub CLI. Only the three GitHub CLI calls access the network. They fetch metadata at one pinned revision without downloading patches.

```sh
tmp=$(mktemp -d)
repo=repos/RetroShopPT/offroad-recomp
rev=$(gh api "$repo/git/ref/heads/sparkle" --jq .object.sha)
gh api "$repo/contents/appcast.xml?ref=$rev" -H 'Accept: application/vnd.github.raw+json' > "$tmp/appcast.xml"
gh api "$repo/git/trees/$rev" > "$tmp/tree.json"
python3 -B tools/sparkle/check_catalog.py "$tmp/appcast.xml" --tree "$tmp/tree.json"
python3 -B -m unittest discover -s tools/sparkle
```

Keep these snapshots out of commits. With a local catalogue alone, omit `--tree` to skip the file size comparison. For another port with this signed, delta-only format, supply an independently reviewed JSON matrix with `--policy`. The empty channel denotes the stable item. Keep the primary filename distinct from the per-build delta list where applicable.

The metadata check rejects missing, duplicate or unreviewed builds, channel changes, wrong minimum versions, unexpected payload names and malformed signature metadata. Use the additional checks below to authenticate the contents.

## Verify signatures offline

With Node.js 18+ on the PATH, point `--verify-bundle` at a trusted, previously installed app. The checker reads the bundle identifier and Sparkle public key from its Info.plist. It uses Node’s built-in Ed25519 verifier on the exact signed bytes. No private key, updater launch or network connection is needed.

```sh
app="/Applications/Super Off Road Ultimate Mac Edition.app"
python3 -B tools/sparkle/check_catalog.py "$tmp/appcast.xml" --verify-bundle "$app"
python3 -B tools/sparkle/check_catalog.py "$tmp/appcast.xml" --verify-bundle "$app" --payload "$patches/190-181.delta" --payload "$patches/190-189.delta"
python3 -B tools/sparkle/check_catalog.py "$tmp/appcast.xml" --verify-bundle "$app" --payload-dir "$patches" --tree "$tmp/tree.json"
```

Set `patches` to your local delta folder. The first command verifies the catalogue only. Repeat `--payload` to verify selected files from different folders. For a release check use `--payload-dir`, which requires every listed file. Read the verified count in the output. This matrix has nine unique files. The stable release uses six deltas and a separate primary enclosure. The beta uses two deltas and reuses the 181 → 190 delta as its primary enclosure. A missing, truncated or altered file fails the full check.

Run `python3 -B -m unittest discover -s tools/sparkle -v` to include synthetic signed fixtures. The signature tests are skipped if Node.js is unavailable. Signature verification still requires independent installation tests on disposable copies, especially for unsupported source builds, interrupted downloads and rollback.
