# Changelog

## [0.6.1](https://github.com/lawther/claude_status_line/compare/claude_status_line-v0.6.0...claude_status_line-v0.6.1) (2026-12-29)


### Bug Fixes

* **release:** run the Windows build and upload steps in bash ([49219ee](https://github.com/lawther/claude_status_line/commit/49219ee5b17425d9e49b764ccf11562f421655ad))

## [0.6.0](https://github.com/lawther/claude_status_line/compare/claude_status_line-v0.5.0...claude_status_line-v0.6.0) (2026-12-29)


### Features

* notify when the prompt cache is about to expire ([cffe0be](https://github.com/lawther/claude_status_line/commit/cffe0beb9ae1b11962da98b88f3142035e623ad3))


### Bug Fixes

* **core:** pin fleet-managed files to LF in .gitattributes ([425348a](https://github.com/lawther/claude_status_line/commit/425348ab8a4e808fac210ccc020b988fa0411025))
* **ctx:** show tokens in context instead of the model's full window ([d7dbe84](https://github.com/lawther/claude_status_line/commit/d7dbe84da8649079afbca9bca2a8eff5e07edb32))
* **justfile:** print captured output when precommit fails ([6a8caee](https://github.com/lawther/claude_status_line/commit/6a8caee27c3f33e76f286c6d12c13a0aac86175c))
* **precommit:** fail the gate when lint fails ([86c1f1f](https://github.com/lawther/claude_status_line/commit/86c1f1f6dca7850fc5eea3ef971315732fb553ed))

## [0.5.0](https://github.com/lawther/claude_status_line/compare/claude_status_line-v0.4.0...claude_status_line-v0.5.0) (2026-09-22)


### Features

* show cache expiry time instead of computed hit rate ([89739a8](https://github.com/lawther/claude_status_line/commit/89739a80b857275d9fcfaec5d41d70522d16fa05))

## [0.4.0](https://github.com/lawther/claude_status_line/compare/claude_status_line-v0.3.2...claude_status_line-v0.4.0) (2026-09-16)


### Features

* colour-code cache hit rate by threshold ([41e16fb](https://github.com/lawther/claude_status_line/commit/41e16fb38a3062504e3f3a55609e0486c93b1c3b))


### Bug Fixes

* run clippy against test code in lint ([61d2bdb](https://github.com/lawther/claude_status_line/commit/61d2bdb63933f8914afe0f656e2b4adf43121648))

## [0.3.2](https://github.com/lawther/claude_status_line/compare/claude_status_line-v0.3.1...claude_status_line-v0.3.2) (2026-07-09)


### Bug Fixes

* calculate cache hit rate using cache read and cache creation tokens ([a4ef3f0](https://github.com/lawther/claude_status_line/commit/a4ef3f028af46ea2b6fd712d1676e4d6dde68cc0))

## [0.3.1](https://github.com/lawther/claude_status_line/compare/claude_status_line-v0.3.0...claude_status_line-v0.3.1) (2026-07-07)


### Bug Fixes

* correct homebrew release formula parsing and artefact names ([893c74d](https://github.com/lawther/claude_status_line/commit/893c74d2b9d38184880654ee5fd9ace90f94f399))

## [0.3.0](https://github.com/lawther/claude_status_line/compare/claude_status_line-v0.2.3...claude_status_line-v0.3.0) (2026-07-07)


### Features

* add macOS Homebrew distribution and path-linking behaviour ([238f313](https://github.com/lawther/claude_status_line/commit/238f313c3420b8075698befe642078b458cc80e1))

## [0.2.3](https://github.com/lawther/claude_status_line/compare/claude_status_line-v0.2.2...claude_status_line-v0.2.3) (2026-06-30)


### Bug Fixes

* pass --repo to gh commands so no checkout is needed ([dd94f09](https://github.com/lawther/claude_status_line/commit/dd94f094a7da7bde2cf60a50136be4f45a69dd41))

## [0.2.2](https://github.com/lawther/claude_status_line/compare/claude_status_line-v0.2.1...claude_status_line-v0.2.2) (2026-06-30)


### Bug Fixes

* add checkout step required by release-please-action@v5 ([e7955d8](https://github.com/lawther/claude_status_line/commit/e7955d87104c977dda8f8fb9dbff810bd9138f3f))

## [0.2.1](https://github.com/lawther/claude_status_line/compare/claude_status_line-v0.2.0...claude_status_line-v0.2.1) (2026-06-30)


### Bug Fixes

* trigger release-please PR ([dcb6f97](https://github.com/lawther/claude_status_line/commit/dcb6f97b4327ddc6817ae8a4fecf83e33cc52b84))

## [0.2.0](https://github.com/lawther/claude_status_line/compare/claude_status_line-v0.1.0...claude_status_line-v0.2.0) (2026-06-30)


### Features

* add --install and --help flags, drop jq dependency ([946ef3a](https://github.com/lawther/claude_status_line/commit/946ef3ab8cd3f0210ca9f256d1b09758f9f56bd8))
* add -q/--quiet flag to --install ([5811427](https://github.com/lawther/claude_status_line/commit/581142736a06fbdccccbff126c693119e93696d4))
* add dynamic bar width (15→5 cells) to compression sequence ([88f2e4f](https://github.com/lawther/claude_status_line/commit/88f2e4f27006116385991d681aaa14edd61440f6))
* replace binary compact mode with dynamic compression levels ([be6511c](https://github.com/lawther/claude_status_line/commit/be6511c1aa4eef735eafc4a9de0b77587bd75b59))
* show 5h quota times as absolute clock times ([15b1978](https://github.com/lawther/claude_status_line/commit/15b19781f79176684c9e1a293ea9bf53b3537378))
* update pace symbols and add bars to quota displays ([d51f866](https://github.com/lawther/claude_status_line/commit/d51f8669a03d1f053917ce495b83b32da73a5cea))


### Bug Fixes

* account for Claude Code's 4-space padding and font-missing chars ([c2a9315](https://github.com/lawther/claude_status_line/commit/c2a93155c78012dfaf76c0ef6a22dc8b97cff2f1))
* count U+FE0F emoji presentation selector as 1 column wide ([d1cfe3c](https://github.com/lawther/claude_status_line/commit/d1cfe3c8eed5e4039680db1648d3353ce5b6dbeb))
* restore pace symbols and widen COLUMNS safety margin to 9 ([b7ad0f1](https://github.com/lawther/claude_status_line/commit/b7ad0f1f8623ef1d99656ec8aea24c8da4943bc7))
* update yellow zone to 90% ([9097b78](https://github.com/lawther/claude_status_line/commit/9097b785b1d6b52d76bb8abda8f3223073e75caf))
