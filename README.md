# monet-skills

Skills for [Code Monet](https://github.com/iaa2005). Each folder under `skills/`
holds one skill: a `SKILL.md` describing when it applies and what to do, plus any
files it ships.

Install them from the app: **Settings → Skills → Store**.

## Writing a skill

`SKILL.md` starts with frontmatter the store reads:

```markdown
---
name: my-skill
description: One line — this is what the agent matches on, so say WHEN it applies.
---

Body: what to do, in the order to do it.
```

Keep the body short and imperative. A skill is loaded into a live context, so
every paragraph costs tokens on the turn it is used.

## License

MIT — see LICENSE.
