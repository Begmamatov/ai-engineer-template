---
name: node-check
description: JavaScript ESM kodi uchun ishlating.
---
# JavaScript ESM kodi
Kirish manbasi — joriy spec, loyiha profili va tegishli diff.
Joriy vazifa bilan cheklaning. Rejalashda kod yozmang.
checks/*.test.mjs ichida node:test va node:assert/strict ishlating. Asinxron chaqiruvlarni kuting.

Misol — Promise bajariladi, xatoda assert.rejects ishlaydi.

Natijada mezon, dalil va tekshirilmagan qismlarni yozing.
Koddan oldin python3 tools/engine.py ready, keyin python3 tools/engine.py verify.
