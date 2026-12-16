# Factory Spec

A **factory spec** is a plugin that declares a factory: a named group of
automations that are installed, updated, and deleted together. You point the
automation service at a git repository, and it reads the plugin, checks it, and
creates the factory and every member automation in one step.

This example ships a small factory, [`pr-triage-factory/`](./pr-triage-factory/),
and a script, [`install_factory.py`](./install_factory.py), that installs it from
any git ref, including a branch that is not merged yet.

## How It Works

```mermaid
sequenceDiagram
    participant U as You
    participant S as install_factory.py
    participant A as Automation service
    participant G as Git repository
    U->>S: --ref my-branch --repository owner/repo
    S->>A: POST /factory-spec/preflight
    A->>G: fetch the factory plugin at my-branch
    A-->>S: valid, resolved commit, rendered members
    S->>A: POST /factory-spec
    A-->>S: 201 factory + member automations
```

The factory plugin's `.plugin/plugin.json` has a `factory` block:

```json factory-spec/pr-triage-factory/.plugin/plugin.json excerpt
```

- `inputs_schema` describes what the installer must supply. Defaults are applied.
- Each entry in `automations` names a member plugin. `{"repo_path": ...}` with no
  `source` means a member in the same repository and at the same commit as the
  factory.
- `config_template` fills each member's config from the inputs with
  `{{ inputs.name }}`.
- A `Factory.MD` next to `plugin.json` becomes the factory's description.

Each member is an ordinary plugin-spec automation. These members use the `script`
runner, so they run Python and use no LLM.

## Prerequisites

- An automation service. The local Agent Canvas stack (`npm run dev`) runs one, on
  a build that includes the factory-spec routes.
- A session key or API key, in `OH_API_KEY`.
- `pip install requests`

> [!NOTE]
> A local path as `--source` works only on a local automation service, and the
> service ignores `--ref` for it. Use a GitHub source to get a resolved commit.

## Run It

Check the factory without creating anything:

```bash
export OH_AUTOMATION_URL=http://localhost:8000
export OH_API_KEY=YOUR_KEY
python install_factory.py --ref factory-spec-example --repository OpenHands/enterprise-cookbook --preflight-only
```

```text
Preflight ok at 38c5f11a210aaa95a657841847878a45a2f646e9
  stale-prs: {'type': 'cron', 'schedule': '0 9 * * 1-5', 'timezone': 'UTC'}
  new-pr-digest: {'type': 'cron', 'schedule': '0 */4 * * *', 'timezone': 'UTC'}
```

Install it:

```bash
python install_factory.py --ref factory-spec-example --repository OpenHands/enterprise-cookbook
```

```text
Installed factory 9bc3c8d4-d0c8-4dd3-b42f-64e061ed4f7c
  new-pr-digest (70591f8c-c14e-4f53-ab86-ac23d5822874)
  stale-prs (636765e1-a112-407e-bcda-f41d10c1edce)
```

Run it again with the same `--identifier` and commit, and the service answers
`200` with the same factory. If the branch has moved to a new commit, the service
answers `409` and points you at the update route.

## Installing From the QA Page

Agent Canvas has a hidden QA page at `/automations/factory-spec-qa`. Enter
`github:OpenHands/enterprise-cookbook`, the repo path
`factory-spec/pr-triage-factory`, and your branch as the ref. Then run preflight
and install.

## APIs Used

| Endpoint | Purpose |
|---|---|
| `POST /api/automation/v1/factory-spec/preflight` | Validate the plugin and preview the members, with no writes |
| `POST /api/automation/v1/factory-spec` | Install the factory and its members |

## Related

<!-- docs:cards -->

- [`plugin-with-script`](../plugin-with-script/) - Bundle a script in a plugin
- [`load-plugin`](../load-plugin/) - Load a plugin into a conversation

<!-- /docs:cards -->
