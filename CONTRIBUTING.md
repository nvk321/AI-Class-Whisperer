# Contributing to AI Class Whisperer

Thanks for your interest in improving AI Class Whisperer! 🎓✨

## Ways to Contribute
- Open issues for bugs or feature requests
- Improve documentation and examples
- Submit PRs for fixes or new features

## Development Setup
```powershell
npm install
copy .env.example .env.local
# Fill in the required environment variables
npm run dev
```

## Branching & PRs
- Fork the repo and create a feature branch: `feat/scope-name` or `fix/issue-number`
- Keep PRs focused and small when possible
- Link related issues in the PR description
- Include a brief summary of changes and testing steps

## Coding Guidelines
- TypeScript + ESLint (run `npm run lint`)
- Prefer small, composable components and utilities
- Handle errors gracefully in API routes and surface useful messages to UI

## Commit Messages
Use clear, conventional messages:
- `feat: add flashcard modal pagination`
- `fix: handle empty OCR output gracefully`
- `docs: update README with env vars`
- `refactor: simplify llama API wrapper`

## Testing
- Use the app manually and the provided script: `npm run test:api`
- For new APIs, include minimal test stubs under `scripts/` or add examples to README

## Security & Secrets
- Never commit real keys or service account JSON files
- Use `.env.local` and `.env.example`

## License
By contributing, you agree that your contributions will be licensed under the MIT License.
