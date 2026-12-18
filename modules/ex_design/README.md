# EX DESIGN 0.1.1 — EXIR Brand Book / EXIR.BEAUTY pilot

Independent MIT-licensed implementation (repository LICENSE), inspired by the concept of a central design-system reference, not a copy of Zeroheight. No paid dependency. Python 3.10+ standard library; no accounts, credentials, analytics, or real customer data.

## Run
From the repository root:
- `python3 modules/ex_design/ex_design.py serve` then open http://127.0.0.1:8765 (local sandbox; no external bind).
- `python3 modules/ex_design/ex_design.py validate` to check nominated text contrast pairs.
- `python3 -m unittest discover -s modules/ex_design -v` for automated tests.
- `python3 modules/ex_design/ex_design.py mcp` to run a read-only MCP stdio server. Configure your MCP client with command `python3` and args `["/absolute/path/to/modules/ex_design/ex_design.py","mcp"]`. It implements the 2025-06-18 handshake, ping, resource discovery and resource read; no tools or writes. Client-specific interoperability remains to be verified.

## Brand guidelines
The brand color direction is 60% purple, 30% white (#FFFFFF), 10% orange (#F58220) for women's support. FUN purple is #542078; BEAUTY accent is #A45CC4. Other active domain colors are listed in brand.json. The ratio is a composition guideline, not a measured pixel quota on this pilot. Use dark text on orange; the BEAUTY accent is decorative because white and the default ink do not meet the normal-text contrast threshold on it. Spacing, typography, component geometry and the implementation remain candidate defaults pending review. The JSON file is the single source for CSS and machine-readable resources; do not hard-code replacement colors. Use a text label as well as color for state. Native keyboard controls and visible focus are required. Persian is RTL and English is LTR. The 15 design style names are a reference vocabulary, not mandatory themes or a license to copy artwork. No official logo or private assets are included.

## EXIR.BEAUTY
The sample is a digital brand-book pilot, not integration into the live beauty website. It displays searchable styles, component examples, bilingual content and downloadable tokens. UI controls are demonstrations; no customer workflow or personal data is collected. Deploy only after the four governance approvals and independent review; no production host, purchase, or external credentials are configured.

## Change control
Submit a PR for changes, increment brand.json version, rerun tests and review branding, accessibility, privacy, and RTL. Do not merge/activate without required approval. Published source contains only public/general design concepts and synthetic examples. Proposed future public entry: exir.fun/exdesign. Pilot destination: EXIR.BEAUTY.
