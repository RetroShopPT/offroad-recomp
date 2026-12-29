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

The check rejects missing, duplicate or unreviewed builds, channel changes, wrong minimum versions, unexpected payload names and malformed signature metadata. It does not authenticate signatures or establish installability. Both primary enclosures here point to patches. Test installation from each supported source on a disposable copy with Sparkle before release. Check unsupported source builds, interrupted downloads and rollback separately.
