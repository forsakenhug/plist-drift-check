# Plist Drift Check

Compare two local XML or binary property lists with a dictionary at the root. See separately whether their raw bytes changed and which parsed top-level values changed, including nested types. Useful when an editor or generator rewrites a file with a different XML spelling, or when an edit is expected to touch only specific keys.

```sh
python plist_drift_check.py before.plist after.plist --allow-key CFBundleDisplayName
python -m unittest -v
```

No dependencies or file changes. Exit 0 means no unexpected parsed key changes, even when bytes differ. Exit 1 means an unexpected key changed, and exit 2 means invalid input. The zero-based byte offset is informational and detects even an appended line break. Repeat `--allow-key` as needed; permitted changes still appear in `changed_keys`.

This checks property-list values as seen by Python's plist parser, not full XML or byte preservation outside selected keys. Use original files and a byte-level diff for that stronger requirement. It doesn't run the target editor or rewrite an input to make it pass.
