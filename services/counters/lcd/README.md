# C++ LCD

**Why:** Counters may share hashing of stored file bytes and a pixel rectangle copy. They must not share mark classification or an image codec. Scanner JPEG becomes PNG in capture. The LCD does not decode JPEG.

`--sha256` prints SHA-256 of the file as stored.

`--copy-rect PATH WIDTH X Y W H` treats PATH as packed 8-bit grayscale rows of WIDTH bytes and writes a P5 PGM of the rectangle. It does not look at ovals.

```
./build.sh
./build/zte-lcd --sha256 path.png
./build/zte-lcd --copy-rect raster.bin 4 1 1 2 2
```

Harness: `pytest tests/harness/test_lcd_sha256.py`.
