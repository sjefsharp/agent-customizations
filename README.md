# Personal agent skills

`skills/` is the native Hermes skill root. The `skills/architecture/` category groups `archi`, `archimate`, and `architecture-elicitation`. Each remains discoverable by its existing skill name. Each `SKILL.md` describes the skill and its supporting resources. See [AGENTS.md](AGENTS.md) for the Git and validation workflow.

Profiles that use this working tree can set native `skills.create_dir` to the absolute path of this checkout's `skills/` directory, not the repository root; check for higher-precedence project or profile copies. Create and refine skills in place with Hermes, then follow the Git workflow in AGENTS.md. No installation copy, synchronization script, or package manager is required. Git commits identify content revisions. The native ArchiMate model, not this repository, remains authoritative for architecture data.
