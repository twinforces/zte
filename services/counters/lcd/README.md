# C++ LCD

**Why:** Counters may share hashing of stored file bytes. They must not share mark classification.

This binary prints SHA-256 of the file as stored. It does not look at ovals.

```
./build.sh
./build/zte-lcd --sha256 path.png
```

Harness: `pytest tests/harness/test_lcd_sha256.py`.
