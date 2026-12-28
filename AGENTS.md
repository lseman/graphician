# Graphician Agent Instructions

- Start exploration with `graphician --db /home/seman/llm/graphician/graphician.db tool minimal_context --params '{"target":"...","mode":"review"}'`.
- For code review, run `graphician --db /home/seman/llm/graphician/graphician.db tool detect_changes --params '{"base":"HEAD~1"}'` before reading files.
- Use `impact`, `traverse`, and `review_context` to gather bounded context before broad grep/read.
- Use `gaps`, `bridge_nodes`, and `large_functions` to find risky areas and review questions.
- Fall back to direct file reads only after Graphician identifies the relevant files or symbols.
- After each autoimprove run, merge accepted and verified changes into the local default branch (currently `master`) and rerun the gates there. Push only when explicitly requested.
