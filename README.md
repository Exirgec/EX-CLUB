# EX CLUB by EXIR



**Don't touch me, just hug me.**



**The AI Orchestra Conductor** — Product role.

Version 0.1.0 sandbox. EX CLUB coordinates independent AI agents through registered skills, an explicit execution score and durable SQLite receipts. Its local demo uses mock handlers, not live AI services.

Run with Python 3: python ex_club.py

## Our open-source philosophy

EXIR believes that lasting competitive advantage comes from creativity and continuous innovation, not fear of imitation. EX CLUB is open source for companies and communities that welcome collaboration, develop every day, and are not afraid of others learning from or copying their code. We share the code; we keep creating.

Integration roadmap: OpenAI/Codex, Google Gemini, Anthropic Claude, xAI Grok, Microsoft Copilot, DeepSeek, Mistral, local models, Goose, Berd, Block Agent Skills, MCP tools and ACP/A2A agents. The register interface accepts Python callbacks today; network adapters and protocol bridges are not yet implemented or connected. Never place API keys in source. Provider usage may incur charges. Production execution requires explicit authorization.

MIT license. Built by EXIR.

## EX MENTOR — Sherpa

EX MENTOR — Coming Soon.

## EX REAL ESTATE — property marketing skill

[Source module](ex_real_estate.py) — MIT; synthetic-only v0.1 sandbox. Related capability groups: EX Branding (listing and landing-page data), EX CRM (consented demo lead and assigned agent), EX Design (social, print and newsletter draft data), EX Automate (search and map points), EX M2M (follow-up task draft). Outputs are data, not deployed websites or published advertising. No live MLS/IDX feed, outbound communications or production customer processing; feed access requires an authorized adapter and license.

Run local acceptance checks: `python ex_real_estate.py --test`.

Use the existing Conductor interface:

```python
from ex_club import Conductor
from ex_real_estate import register_real_estate
c = Conductor()
register_real_estate(c)
print(c.conduct({"mode": "SYNTHETIC_ONLY", "op": "search"}, ["ex-real-estate"]))
c.close()
```

The module was checked locally against the repository Conductor with 12 passing tests; not a production deployment or a licensed data integration.

## EX CLUB — December 19 local integration

[Integrated operations, module mapping, launch commands, and limits](EX-CLUB-2026-12-19.md). [Local acceptance output](EX-CLUB-2026-12-19-tests.txt). 78 selected tests passed locally. This release is a local operator candidate, not a hosted or production-authorized service.
