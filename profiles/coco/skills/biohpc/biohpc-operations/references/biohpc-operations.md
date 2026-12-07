Session notes (this session):
- Created umbrella skill: biohpc-operations (CLASS-LEVEL) to codify biohpc usage patterns.
- Included mounting, data lifecycle, and backup guidance for Xenium-related data across /home2, /work, /project.
- Provided example mount commands and validation steps.
- Next steps: populate with session-specific patterns, inventory scripts, and concrete policies.

Commands used in this session:
- Created umbrella skill biohpc-operations with SKILL.md content.
- No runtime data moved; all actions are policy and guidance oriented.

Known pitfalls captured:
- Network mount failures (e.g., No route to host) require network readiness.
- Credentials must be stored in /home/USER/.credentials/biohpc and not kept in memory.
- /project is not ideal for a large number of small files; prefer /work or /home2 for small files

For reference, the main mount patterns (example, to be tailored):
- /work: //lamella.biohpc.swmed.edu/work
- /project: //lamella.biohpc.swmed.edu/project
- /home2: local home area mounted if needed
