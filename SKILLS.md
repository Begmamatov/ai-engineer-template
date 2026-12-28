# Skill selection

The source is catalog/. During initialization, the engine copies four skills to both .agents/skills and .claude/skills.

- Use feature-delivery for features and debug-regression for bugs.
- Choose api-design, cli-design or web-design for the project type.
- Use python-check for Python or node-check for JavaScript.

Read only the skills relevant to your task. When editing an installed skill, update its source and both copies together.

- For Java Spring Boot APIs use spring-check and api-design.
- For React TypeScript apps use react-check and web-design.
- Fullstack: use fullstack-check with spring-check, react-check, api-design and web-design.
