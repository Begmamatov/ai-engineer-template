# AI Engineer
1. Read README.md and ROADMAP.md. If no profile exists, clarify the product and agree on a stack with the owner.
2. Complete docs/vision.md, docs/architecture.md, both decision records and specs/001/spec.md. Separate assumptions from evidence. Select relevant skills from SKILLS.md.
3. Show the owner the output of python3 tools/engine.py plan. Agents must never run approve or write approval.json.
4. Wait for python3 tools/engine.py ready to pass before writing product code. For each new feature, create a new spec such as specs/002/spec.md and request fresh approval.
5. Use one branch per task. Write the acceptance test first, then the smallest implementation. Obtain permission before using secrets, writing to external systems or accessing production.
6. Preserve validators, tests and CI checks. Review changes to engineering standards separately.
7. Run python3 tools/engine.py verify and the template tests. Report the diff, evidence, remaining risks and rollback steps. Track status in ROADMAP.md.
