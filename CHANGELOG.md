## [1.7.1](https://github.com/Data-Biz-AI-Consultancy/InShort/compare/v1.7.0...v1.7.1) (2026-12-23)


### Bug Fixes

* publish GHCR images only from the Release workflow ([928011c](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/928011c1619ec68e9130b0f4ff249986d2f39137))

# [1.7.0](https://github.com/Data-Biz-AI-Consultancy/InShort/compare/v1.6.0...v1.7.0) (2026-12-06)


### Bug Fixes

* enforce single agent key auth and hard delete ([137f4e2](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/137f4e21f0c0c48ec95bc633eb730c4f45d3dc53))


### Features

* add API key rotation functionality and enhance integration view ([78ff308](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/78ff308c1bd1c08ca3b3f2195c8b0031cc4edfee))
* enhance API key management and integration in the InShort application ([eff1468](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/eff146855d3c7c0de6390ac8fb2c2b53d0d5fffd))
* enhance Ollama Cloud integration with new API key testing functionality ([5da97cb](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/5da97cbb844b6d11d1809f1ded31cc7f823c3b3c))

# [1.6.0](https://github.com/Data-Biz-AI-Consultancy/InShort/compare/v1.5.1...v1.6.0) (2026-12-06)


### Features

* Hermes queue rank, triage summary, and Overview home ([#19](https://github.com/Data-Biz-AI-Consultancy/InShort/issues/19)) ([b600c07](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/b600c07a961f9d429beac04b8353f0d3f802c85e)), closes [hi#level](https://github.com/hi/issues/level)

## [1.5.1](https://github.com/Data-Biz-AI-Consultancy/InShort/compare/v1.5.0...v1.5.1) (2026-12-06)


### Bug Fixes

* preflight UI basic auth before TLS Release deploy ([#18](https://github.com/Data-Biz-AI-Consultancy/InShort/issues/18)) ([6e533d3](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/6e533d3f168c643b41e997880e01e5d65c46e9e8))
* sync article_preference enum after upgrades and prod clones ([#17](https://github.com/Data-Biz-AI-Consultancy/InShort/issues/17)) ([2da107c](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/2da107c4d569983cf22b6a4a8d991ad7e8b0f1e8))

# [1.5.0](https://github.com/Data-Biz-AI-Consultancy/InShort/compare/v1.4.0...v1.5.0) (2026-12-06)


### Bug Fixes

* correct quoting in pg_dump command for mixed-case schema ([#16](https://github.com/Data-Biz-AI-Consultancy/InShort/issues/16)) ([809b3ba](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/809b3ba6f550c321946e9d324c06719dfb0fe6d6))


### Features

* add gold preference tier and filtered vault export for API v0.5.0 ([9b67164](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/9b67164652b8654dc84ee947ce1219208f2bb054))
* enhance production setup with UI basic auth and Next.js integration ([98b6760](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/98b6760cf030bff739900d2ea83556c071434b53))

# [1.4.0](https://github.com/Data-Biz-AI-Consultancy/InShort/compare/v1.3.0...v1.4.0) (2026-12-06)


### Features

* add triage feed and vault stats for API v0.4.0 ([#14](https://github.com/Data-Biz-AI-Consultancy/InShort/issues/14)) ([fdd3176](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/fdd31766eb20102a7d51aee98e90a3a8763af78f))

# [1.3.0](https://github.com/Data-Biz-AI-Consultancy/InShort/compare/v1.2.0...v1.3.0) (2026-12-06)


### Features

* add API v0.3.0 bulk triage, filters, and selective refresh ([#13](https://github.com/Data-Biz-AI-Consultancy/InShort/issues/13)) ([c91eba5](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/c91eba5747cd1adaf370e49c084349be22271e27))

# [1.2.0](https://github.com/Data-Biz-AI-Consultancy/InShort/compare/v1.1.0...v1.2.0) (2026-12-06)


### Bug Fixes

* retry deploy health check after container recreate ([#11](https://github.com/Data-Biz-AI-Consultancy/InShort/issues/11)) ([03f20ae](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/03f20aef12d82f97aabd6d57da875f4c904fbb4b))


### Features

* add DELETE /api/articles/{id} for dropping queue items ([#12](https://github.com/Data-Biz-AI-Consultancy/InShort/issues/12)) ([bd83cee](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/bd83cee36fb7c958014606258aee8031cdbb340a))

# [1.1.0](https://github.com/Data-Biz-AI-Consultancy/InShort/compare/v1.0.0...v1.1.0) (2026-12-06)


### Bug Fixes

* deploy TLS only when domain is set and document pilot URL ([#10](https://github.com/Data-Biz-AI-Consultancy/InShort/issues/10)) ([6d5ae9f](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/6d5ae9fb8889a37c588553b8c65ef0611106f245))


### Features

* deploy Hetzner pilot from the manual Release workflow ([#8](https://github.com/Data-Biz-AI-Consultancy/InShort/issues/8)) ([70ca11b](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/70ca11bebcf01b564f4de861d805a2e6f7abe87f))
* harden pilot security and default to HTTPS ([#9](https://github.com/Data-Biz-AI-Consultancy/InShort/issues/9)) ([69fe9cd](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/69fe9cd1056b89a7438cee9ce71b749435b9a6e9))

# 1.0.0 (2026-12-06)


### Bug Fixes

* resolve config root in Docker image layout ([c646177](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/c6461775978a17b1fbcc384f15e2e6c83f55461d))


### Features

* agent-first API MVP for Hermes on Hetzner ([#4](https://github.com/Data-Biz-AI-Consultancy/InShort/issues/4)) ([8d98fb9](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/8d98fb9b5721a0ed505447cf1438d45e269b4e1b))
* enhance API token management and documentation ([#7](https://github.com/Data-Biz-AI-Consultancy/InShort/issues/7)) ([2774d58](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/2774d588cf3b98d14eee537df8834222d6966322))
* Refactor project structure to use 'src' directory for backend and frontend, add initial FastAPI backend with database models and configuration, and set up Next.js frontend with basic layout and routing. ([2fab5ba](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/2fab5baffc56721eedddc402487bc86803b01e2e))
* Update README.md with project overview, local setup instructions, and layout details for InShort newsletter workbench. ([750b5de](https://github.com/Data-Biz-AI-Consultancy/InShort/commit/750b5de7e8a4093890b57768f494743b4107fd8f))
