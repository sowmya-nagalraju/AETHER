# AETHER Frontend

The frontend for AETHER, a virtual experimentation platform.

## Technology Stack

- React
- TypeScript
- Vite
- CSS

## Development Setup

From the project root:

```powershell
cd frontend
npm install
npm run dev
```

The Vite development server will display its local URL in the terminal.

## Available Commands

| Command | Purpose |
|---|---|
| `npm run dev` | Start development server |
| `npm run build` | Type-check and create production build |
| `npm run lint` | Run ESLint |
| `npm run preview` | Preview production build |

## Project Structure

- `src/` — Application source code
- `src/components/` — Reusable UI components (as introduced)
- `src/styles/` — Design tokens and styling
- `public/` — Static public assets

## Backend Integration

The frontend communicates with the AETHER FastAPI backend.

Backend development and API configuration are documented in the main project README and architecture documentation.

## Design Principles

- Professional, accessible interface
- Responsive layouts
- Consistent design tokens
- Clear loading, empty, and error states
- Real backend data rather than fabricated metrics