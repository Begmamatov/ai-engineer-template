---
name: next-check
description: Verify the next profile before delivering a feature.
---
Read project.json, the approved spec and its files.txt. Run python3 tools/engine.py ready before editing. Report test counts, build output and any unverified behavior. Run python3 tools/engine.py verify before delivery.
Use strict TypeScript and the App Router in src/app. Keep shared UI in src/components. Prefer server components and add 'use client' only where the browser needs state or events. Never read secrets in a client component or a NEXT_PUBLIC_ variable. Test one success state and one error state in the browser with Playwright in checks/*.spec.ts. Check keyboard navigation manually.
