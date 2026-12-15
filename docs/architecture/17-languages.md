# 17 — Languages and native clients

## Why

Triple count only works if the three interpreters do not share a mark-reading library. Mobile in 2026 does not need a cross-compiled UI toolkit. AI assist makes two native UI codebases cheaper than fighting React Native.

## Preference order

1. **C++** as LCD (lowest common denominator) for imaging, SHA-256 of files, selection-region geometry, anything that must be bit-identical across counters and scanners.
2. **Go**
3. **Rust**
4. **Python** (harness, Playwright, synthetic data, Jepsen-style driver tests). Not bound to the triple-language rule.
5. **JavaScript** (web React + Tailwind View and ViewModel).

**Swift** for iOS View (and iOS-specific ViewModel adapters).

## Triple counters

Independent codebases, in order: **C++**, **Go**, **Rust**. They consume the same published image set and emit NIST CVR + ERR hashes. They may call a **shared C++ LCD** only for hashing files and rectangle math if that LCD contains **no mark classification**. Classification stays inside each counter.

## Mobile

Fully native. **No React Native. No Flutter.**

- iOS: Swift UI. M-V-VM. Models still speak CQRS JSON.
- Android: **Kotlin** UI. Same ViewModels-at-the-JSON-edge. C++ LCD via JNI only for shared non-UI (hash, region geometry).

Shared **codebase** in the old RN sense is rejected. Shared **contracts** (OpenAPI, JSON Schema, ViewModel test vectors in Python) are required so the two native apps cannot drift on ACK semantics.

## Web and console

React + Tailwind. Official console may be the same web stack with hardware-key webauthn, or a native sibling later. Not chosen beyond "not Electron wrapping RN."
