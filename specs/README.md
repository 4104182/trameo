# Specifications

What Trameo must be, and why: the decisions that are costly to go back on. The documentation of what exists is in [`docs/`](../docs/).

| Path           | Content                                                             |
| -------------- | ------------------------------------------------------------------- |
| [`adr/`](adr/) | Architecture decision records (ADRs), numbered in order of decision |

A new ADR takes the next number and the format of the others.

## Licence

The specifications and the documentation are under the same licence as the code, the [BSD 3-Clause](../LICENSE) ([ADR 0004](adr/0004-bsd-3-clause-license.md)).

## Languages

The specifications, the development documentation and the code are in English. The user documentation is in English and French, kept aligned ([conventions](../docs/users/CONTRIBUTING.md)); so is the interface ([ADR 0027](adr/0027-internationalization.md)).

## Layout of the repository

| Path                             | Content                                                        | Why there                                                                          |
| -------------------------------- | -------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| `specs/`                         | Specifications                                                 | Decisions, kept apart from the documentation                                       |
| `docs/`                          | Architecture, technical guides, release notes, API description | Describes the code of the same commit                                              |
| `docs/users/`                    | User documentation                                             | Changes in the same pull request as what it describes; published in the wiki       |
| `server/`                        | The server, a Python package                                   | One package split into modules ([ADR 0002](adr/0002-modular-monolith.md))          |
| `apps/`                          | What people run: the web app, the Windows and Android clients  | The native clients wrap the web app ([ADR 0041](adr/0041-native-clients.md))       |
| `packages/`                      | TypeScript shared by the apps and the extensions               | Blocks and tree do not depend on an app ([ADR 0005](adr/0005-block-modules.md))    |
| `extensions/`                    | Extension modules, each with its server and web parts          | Built like a third party's, on the public API ([ADR 0048](adr/0048-module-api.md)) |
| `fixtures/`                      | Cases checked by both the server and the web app               | The same rules exist in Python and in TypeScript                                   |
| `deploy/`, `docker-compose*.yml` | How an instance is deployed                                    | Compose files at the root, where `docker compose` looks for them                   |
| `scripts/`                       | Tools of the repository and its CI, end-to-end scenarios       | They concern several of the folders above                                          |

The code stays in `apps/`, `server/`, `packages/` and `extensions/`: there is no `src/` at the root.
