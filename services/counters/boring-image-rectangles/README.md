# Boring Image Rectangles

**Why:** Counters may share hashing of stored file bytes and a pixel rectangle copy. They must not share mark classification or an image codec. Scanner JPEG becomes PNG in capture. This library does not decode JPEG. LCD was a bad name. SHA-256 is CommonCrypto on Darwin and libcrypto on Linux.

`--sha256` prints SHA-256 of the file as stored.

`--copy-rect PATH WIDTH X Y W H` treats PATH as packed 8-bit grayscale rows of WIDTH bytes and writes a P5 PGM of the rectangle. It does not look at ovals.

```
./build.sh
./build/zte-boring-rects --sha256 path.png
./build/zte-boring-rects --copy-rect raster.bin 4 1 1 2 2
```

Harness: `pytest tests/harness/test_boring_image_rectangles.py`.
