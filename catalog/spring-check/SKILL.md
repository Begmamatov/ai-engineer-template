---
name: spring-check
description: Verify the spring profile before delivering a feature.
---
Read project.json, the approved spec and its files.txt. Run python3 tools/engine.py ready before editing. Report test counts, build output and any unverified behavior. Run python3 tools/engine.py verify before delivery.
Use Java 21, Maven and Spring MVC. Place domain, application and adapters packages under the application package. Keep the domain free of Spring imports. Test a successful request and an invalid payload with JUnit. Confirm the application context loads.
