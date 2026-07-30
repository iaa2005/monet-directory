# monet-directory

Everything **Code Monet** (the desktop app at
[iaa2005/monet](https://github.com/iaa2005/monet)) fetches at runtime, in one
place: connectors, skills, and the catalogs pointing at other people's
repositories. The app reads this repository directly — merging a PR here ships
to every user, no app update involved.

It replaces `monet-connectors` and `monet-skills`. Both histories were merged
into it, so their commits live on here.

```
index.json                      ← connector catalog the app lists
connectors/<id>/manifest.json   ← connector manifests (data, never code)
connectors/<id>/icon.svg        ← optional
skills/<name>/SKILL.md          ← the skills themselves
skill-sources.json              ← where else to look for skills
schema.json                     ← JSON Schema for a connector manifest
```

## Skills (`skills/`)

Each folder under `skills/` is one skill: a `SKILL.md` saying when it applies
and what to do, plus any files it ships. Installed from **Directory → Skills**.

`SKILL.md` starts with frontmatter the store reads:

```markdown
---
name: my-skill
description: One line — this is what the agent matches on, so say WHEN it applies.
---

Body: what to do, in the order to do it.
```

Keep it short and imperative. A skill is loaded into a live context, so every
paragraph costs tokens on the turn it is used.

## How it works

A connector here is a **manifest — data, never code**. The app validates it
and builds the integration from its own built-in protocol engines
(IMAP/SMTP, WebDAV, CalDAV/CardDAV, local MCP, remote MCP with OAuth 2.1).
Installing a manifest cannot execute JavaScript from this repo.

```
index.json                     ← the catalog the app lists
connectors/<id>/manifest.json  ← the full manifest
connectors/<id>/icon.svg       ← optional (inline SVG, viewBox, no scripts)
```

The app fetches `raw.githubusercontent.com/iaa2005/monet-directory/main/…`.

## Adding a connector (PR checklist)

1. **Pick a stable id** — kebab-case, `[a-z0-9-]`, 2–41 chars. It can never
   change once shipped (user accounts reference it), and it must not collide
   with a built-in service id (`gmail`, `google-calendar`, `google-contacts`,
   `google-drive`, `yandex-mail`, `yandex-disk`, `yandex-calendar`,
   `yandex-contacts`, `telegram`, `telegram-bot`, `github`, `notion`,
   `slack`, `linear`, `sentry`).
2. **Create `connectors/<id>/manifest.json`** following `schema.json`
   (schema version `1`). See `connectors/mailru/` for a password example,
   `connectors/dropbox/` for a remote OAuth MCP example.
3. **Verify every endpoint against the real server before submitting.**
   Never copy hosts from a blog post. Prove them:
   - mail: `openssl s_client -connect imap.example.com:993` (TLS must
     succeed and the certificate must belong to the provider);
   - webdav/caldav/carddav: `curl -i -X PROPFIND https://… -u probe:probe`
     — a `401` with a `WWW-Authenticate` header proves the protocol lives
     there (note: a `Basic realm` challenge alone does NOT prove that a
     password will be accepted — some providers advertise it and refuse);
   - mcp (local): `npm view <package> name version` — the package must exist,
     be the provider's official server, and run with `npx`/`uvx`;
   - mcp (remote): `curl -i https://mcp.example.com/mcp` — a `401` with a
     `WWW-Authenticate` header (RFC 9728) proves the server is live and
     speaks OAuth 2.1.
   Put the verification commands and their output in the PR description.
4. **Add one entry to `index.json`** (id, name, company, description,
   version, capabilities).
5. **Write honest copy.** `note` and `setupSteps` must state the sharp
   edges: app-password activation delays, "share pages with the integration
   first", scopes to enable, and so on. The error hints (`authHint`) are
   what a user sees on a 401 — make them name what is actually checkable.

## Skill sources (`skill-sources.json`)

The same repository also carries the **skill source catalog** the app shows
under **Directory → Skills → Suggested sources**. Adding a source for every
user is an edit here and a merge — no app update.

A source is a *place to look for skills*, not code. Installing from one still
downloads a skill folder through the app's ordinary path, and the app only
offers these — it never adds one on its own.

```json
[
  { "id": "monet-skills", "kind": "github", "name": "Monet Skills",
    "repo": "iaa2005/monet-directory/skills", "description": "…" },
  { "id": "skillsdirectory", "kind": "registry", "name": "Skills Directory",
    "api": "https://www.skillsdirectory.com/api/registry",
    "homepage": "https://www.skillsdirectory.com", "description": "…" }
]
```

- `id` — kebab-case, same rules as a connector id, stable once shipped.
- `kind: "github"` — needs `repo` as `owner/name`. The app lists every folder
  in it containing a `SKILL.md`.
- `kind: "registry"` — needs an **https** `api`. A registry indexes other
  people's repositories and is paged, not listed; only
  `skillsdirectory.com` is understood today.

The app drops any row it could not use — a `github` entry without a `repo`,
a `registry` entry whose `api` is missing or plain `http` — rather than
showing a source that fails the moment it is clicked. One bad row does not
discard the rest.

Verify a source before adding it, the same way endpoints are verified above:
the repo must exist and actually contain `SKILL.md` files.

## MCP registries (`mcp-sources.json`)

Where **Directory → MCP** looks for servers. The official registry used to be
a constant in the app; it is a row here now, so another registry is a JSON
edit and a merge.

```json
[
  { "id": "modelcontextprotocol", "name": "MCP Registry",
    "api": "https://registry.modelcontextprotocol.io/v0/servers",
    "format": "mcp-registry-v0",
    "homepage": "https://registry.modelcontextprotocol.io" }
]
```

- `api` — the full endpoint, **https** only. The app queries it and turns the
  answers into command lines shown to the user.
- `format` — which response schema it speaks. Only **`mcp-registry-v0`** is
  understood: the official registry's `/v0/servers` shape, which any
  self-hosted instance of that project also serves. A registry with its own
  schema needs app code first; listed here before that exists, it would be a
  source that fails on its first search, so unknown formats are dropped.

Nothing is installed from a registry. The app hands the suggestion to the
ordinary Add-connector form, where the command line is read and the user
supplies their own secrets.

The official registry is searched whether or not this file lists it — a
catalog that is missing, empty or malformed must not turn MCP search off.

## Agent folders (`agent-folders.json`)

Repositories increasingly ship the same skill once per agent.
`pbakaus/impeccable` publishes **fifteen** copies — `.agents/`, `.claude/`,
`.cursor/`, `.gemini/`, `.github/`, `.grok/`, `.kiro/`, `.opencode/`, `.pi/`,
`.qoder/`, `.rovodev/`, `.trae/`, `.trae-cn/`, `.vibe/`, `plugin/` — and they are
not duplicates: fourteen distinct files, each writing its own folder into the
instructions (`node .cursor/skills/impeccable/scripts/context.mjs`).

This file says which folder belongs to which agent, so the app can show
"Trae CN" instead of `.trae-cn`, with that project's mark. Six of those fifteen
appear on no published list of coding agents, and more will come — hence a file
rather than a release.

```json
{ "id": "qwen-code", "label": "Qwen Code", "dir": ".qwen" }
```

`dir` is one top-level dot-folder, not a path. `id` also picks the icon; an id
the app has no mark for falls back to the label's first letter, which is fine.

The app ships its own list and this **adds** to it. An entry for a folder the app
already knows is dropped, and every entry here ranks **below** every built-in — so
nothing published can make the app prefer another agent's copy of a skill over
the one that actually runs here.

## Audit rules (`skill-audit-rules.json`)

Before a skill is installed, the app reads its files and checks them: `curl`
piped into a shell, a credential going to a network endpoint, text telling the
model to keep something from the user. The built-in rules live in the app and
work offline. This file **adds** to them, so a new attack pattern does not need
an app release.

It cannot take anything away. There is no field that disables a built-in rule,
so the worst a mistake here can do is make the audit noisier — never blinder.

Rules match **literal strings, not regular expressions**, and that is a hard
limit rather than a simplification. A JavaScript regex cannot be interrupted once
it starts matching, so there is no way to time out a hostile pattern arriving
from this file: measured, `^(?:[a-z]|[a-z][a-z])+z$` against forty characters
spent **15 seconds** inside a single call, with the app frozen for all of it.
Literal scanning is linear — sixty rules over five thousand long lines take
90 ms. A rule carrying `pattern` or `regex` is rejected and says why.

```json
{
  "id": "npx-from-url",
  "category": "remote_code_execution",
  "severity": "high",
  "allOf": ["npx", "http"],
  "noneOf": ["github.com"],
  "detail": "Runs a package fetched from a URL rather than from a registry"
}
```

`allOf` — every literal must appear on the **same line**, case-insensitively.
A line is the unit; two literals on two lines do not match.
`noneOf` — if any of these is on the line, the rule stays quiet. This is how a
rule carves out the innocent case it would otherwise hit.
`notWhenQuoted` — skip the match when it sits inside quotes or backticks. For
phrase rules: of the skills flagged for prompt injection across 224 real ones,
the ones that were false positives were *defending* against injection and quoting
the phrase they reject. A quoted phrase is being named, not said.

`severity: "high"` costs the user an extra confirmation click before installing.
Spend it on something you would stop for yourself — a rule that fires often is
one people learn to click past, which is worse than no rule.

## Schemas

Every catalog in this repository has a JSON Schema beside it, so the shape is
written down once, here, rather than described in prose in three places:

```
schema.json                     ← a connector manifest
skill-sources.schema.json       ← skill-sources.json
mcp-sources.schema.json         ← mcp-sources.json
directory-config.schema.json    ← directory-config.json
skill-audit-rules.schema.json   ← skill-audit-rules.json
agent-folders.schema.json       ← agent-folders.json
```

`skill-sources.json` and `mcp-sources.json` are top-level arrays, which cannot
carry an inline `$schema` key, so `.vscode/settings.json` binds them — an editor
validates them as they are typed.

What a schema here does **not** do: replace the app's own checks. The app reads
these files over the network and must validate what arrives; it cannot take the
schema's word for it when the schema comes from the same place as the data. The
schema is for whoever edits the file. The app's parsing is the boundary.

Nor can a schema teach the app a new dialect. `format` is an enum of the
response schemas the app implements — adding a value here does not make the code
able to read that registry, and a source the app cannot read is dropped rather
than queried.

## What a manifest can and cannot do

| can | cannot |
|---|---|
| IMAP/SMTP mail (TLS only) | plaintext ports (`secure` must be `true`) |
| WebDAV files, CalDAV calendar, CardDAV contacts (https only) | http endpoints, URLs with embedded credentials |
| a local MCP server via `npx` / `uvx` | any other command — no `bash`, no binaries, no scripts |
| a remote MCP server via `url` (https only) with OAuth 2.1 | non-https MCP URLs |
| `password` / `token` auth forms | OAuth flows other than remote MCP (Google, Telegram — those need app code) |
| `oauth-mcp` auth (remote MCP: browser sign-in, DCR, PKCE) | manual client-id/secret entry for OAuth |

## Security model (why these rules exist)

- The user's credential goes to the hosts the manifest names. That is the
  attack surface: a malicious manifest is a **phishing form**. Mitigations:
  https/TLS-only, no credential-bearing URLs, and the app shows the user
  every endpoint before install — but the review here is the real gate.
  **Reviewers: check the hosts belong to the named provider.**
- A local MCP entry IS code execution (a package runs on the user's machine).
  That's why `command` is allowlisted to package runners and reviewers must
  confirm the package is the provider's official server.
- A remote MCP entry (`oauth-mcp`) does NOT execute code from this repo —
  the server runs on the provider's infrastructure. The risk is the same as
  any OAuth flow: the user trusts the server with their data. The app's MCP
  SDK handles discovery (RFC 9728), dynamic client registration (RFC 7591),
  and PKCE — no pre-registration, no shared secrets.
- `version` bumps ship updates; keep them semver-ish and describe changes in
  the PR.

## Manifest reference

See [`schema.json`](schema.json) for the machine-checkable contract. Field
notes beyond the schema:

- `name` — compact CompanyProduct style (`MailruMail`), used by the model
  and routines; the app derives the spaced display name from `company`.
- `company` — groups services in Settings (a company with 2+ services gets
  its own header). `""` for none.
- `auth.fields[].key` — `"username"` goes to the account's login; any other
  key lands in the encrypted secret store.
- `auth.kind: "oauth-mcp"` — for remote MCP servers only. No fields: the
  app runs the OAuth 2.1 flow (browser → DCR → PKCE → tokens). The `url`
  in `capabilities.mcp` must be `https://`.
- `capabilities.mail.authHint` — appended to authentication failures; write
  the sentence that actually unblocks the user.
- `promptHint` — one sentence of guidance injected into the agent's tool
  prompt when this connector is connected.

Permissions are not declared here: every action gets the app's standard
matrix (reads allow, writes ask, destructive ask) and the user tunes it in
Settings.

## License

MIT — see LICENSE.
