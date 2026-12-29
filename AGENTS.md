# Obsidian note guidelines

Apply these rules when creating or revising knowledge notes in this vault. Keep edits within the requested scope. Project READMEs and source files under `Code_examples/` follow their own conventions.

## Writing style

- Write titles, headings, explanations, captions, and exercises in natural English. Use the same technical term throughout a note. Expand unfamiliar abbreviations on first use.
- Give each note one central question, concept, or task. Open with the answer, definition, or learning goal in one or two sentences. Skip greetings, commentary about the draft, and offers to continue.
- Use short paragraphs. Explain what happens, why it happens, and what the reader can observe. Use direct instructions for hands-on steps.
- Introduce a small, concrete example early. Reuse its names and values as the explanation develops. Show the result and explain which detail matters.
- Keep qualifications close to the claims they limit. Name the relevant implementation, version, or assumption when behavior varies.

## Default structure

Use this outline for an explanatory note. Replace the prompts with content and choose headings that describe the topic. Omit sections that add nothing. A short definition and one example can stand alone.

```markdown
# Topic

**Term** is … It matters when …

## How it works

Explain the mechanism in the order it happens.

## Worked example

Show the starting state, the operation, and the observable result.
Explain why the result follows.

## Limitations

Describe a case where the behavior changes and its practical consequence.

## Key takeaways

- State the rule the reader should remember.
- Give a decision the reader can make using that rule.
```

For example, a note on TCP could open with “TCP delivers an ordered stream of bytes.” Under “Why two writes can arrive in one read,” show a sender writing `HELLO` and `WORLD` separately and a receiver reading `HELLOWORLD` at once. End with the practical rule that the application protocol must define message boundaries.

## Adapt the outline to the note

- **Course lesson** — Keep the lesson number and navigation. Start with a goal, explain the model, demonstrate it, then give a practice task and a way to check the result. Keep separate theory, exercise, and answer notes linked and their numbering aligned.
- **Procedure or troubleshooting guide** — State the desired outcome and prerequisites. Give ordered steps with commands and checks. Explain likely failures beside the relevant step. Flag destructive actions before the command.
- **Comparison or cheat sheet** — Use the same criteria for each option. Put syntax and use cases side by side in a table when useful. End with a selection rule if the choice is subtle.
- **Index or hub** — Group links in reading order. Add a brief orientation only when the grouping needs explanation.

## Obsidian formatting

- Use the filename as the title when it already reads well in Obsidian. Use one `#` heading for an explicit title, especially for numbered lessons or abbreviated filenames. Use `##` for sections and `###` for subsections. Number sections when order matters.
- Keep YAML frontmatter optional. Follow neighboring notes in the same series. Reuse existing tags, aliases, and course fields such as `lesson` and `module`. Keep source metadata. Omit empty fields.
- Use **bold** for a definition or decisive point and inline code for identifiers, commands, paths, and literal values. Use bullets for independent facts and numbered lists for sequences.
- Label fenced code blocks with their language. Use `text` for output, directory trees, and arrow diagrams. Keep input and output distinct. Use `$...$` for inline math and `$$...$$` for displayed equations. Define symbols near first use.
- Reserve callouts such as `> [!abstract]` and `> [!warning]` for a central idea or an easily missed constraint.
- Link related notes where they help the reader using `[[Note]]` or `[[Note|display text]]`. Keep embeds such as `![[diagram.png]]` near the explanation. Use descriptive Markdown links for external sources, inline or in a short **Sources** section.

## Translating and reviewing existing notes

1. Preserve technical meaning, examples, caveats, source attribution, and the distinction between original material and later commentary. Keep code behavior, literal output, formulas, and quoted source text intact. Translate explanatory comments where safe.
2. Keep filenames, paths, property keys, shared tags, block IDs, and link targets stable unless the task includes migrating them. Translate human-readable titles and link labels. For a non-English filename, use `[[Existing filename|English label]]`.
3. Check incoming heading links and embeds before translating a heading. Update references together when in scope. Otherwise retain the targeted heading and flag it for a coordinated rename.
4. Review the rendered structure, code fences, math, links, and navigation. Check that the example still supports the takeaway and that no unrelated files changed.
