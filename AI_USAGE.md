# AI Usage Disclosure

This document outlines how AI tools were used during the development of the EventBook project.

## Tools Used

- **ChatGPT:** Used for technical guidance, architectural explanations, debugging assistance, and prompt preparation.
- **Google Antigravity:** Used for AI-assisted code implementation and modifications across the backend, frontend, tests, and documentation.

## Division of Work & Verification

- **AI-Assisted Output:** Portions of the backend routes, services, schemas, `pytest` test cases, React components, CSS styling, and project documentation were generated or modified with AI assistance.
- **Developer Review & Verification:** All AI-generated code was reviewed, executed locally, and verified by the developer through `pytest` runs, Vite production builds (`npm.cmd run build`), and local inspection. Not every line was written independently from scratch by the developer.

## Known Limitations

- Real payment gateway integration is not implemented.
- SQLite is used for local development and testing, which has database-level write locking under concurrent writes.
- Live browser UI testing was not automated in the test suite.

## Conversation History

Raw AI conversation exports are intended to be stored in `prompts/chatgpt/` and `prompts/antigravity/`. See the README files in those directories for export status.
