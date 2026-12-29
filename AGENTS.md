# Obsidian note guidelines

Apply these rules when creating or revising knowledge notes in this vault. Keep edits within the requested scope. Project READMEs and source files under `Code_examples/` follow their own conventions.

## Note filenames

Use English filenames for new notes and explicitly requested renames. Separate words with a single underscore (`_`). Capitalize each ordinary word and preserve conventional spelling for names and acronyms such as `gRPC`, `SQLAlchemy`, and `HTTP`. Avoid spaces, hyphens, and repeated underscores.

| Note type | Pattern | Example |
| --- | --- | --- |
| Standalone note | `Subject_Topic.md` | `MongoDB_Optimistic_Locking.md` |
| Series index | `00_Subject_Index.md` | `00_Docker_Index.md` |
| Ordered lesson | `NN_Subject_Topic.md` | `07_Docker_Container_Runtime.md` |
| Companion note | `NN_Subject_Topic_Role.md` | `07_Docker_Container_Runtime_Exercises.md` |

- Start with the technology or subject. Omit the topic if the subject alone identifies the note, as in `MapReduce.md`.
- Use a two-digit prefix starting at `01` for ordered lessons. Reserve `00` for the index. Keep the same prefix and base name for companion notes ending in `_Theory`, `_Exercises`, or `_Answers`.
- Use spaces in visible titles and link labels, as in `[[MongoDB_Optimistic_Locking|Optimistic locking in MongoDB]]`.
- Before renaming a note, check for filename collisions and update all affected links and embeds as part of the same change.

## Obsidian properties

Every knowledge note must start with YAML frontmatter containing **exactly three keys, each appearing once in this order: `title`, `aliases`, `tags`**. This rule applies to every note type, including lessons and indexes. Never add or retain other properties when creating, translating, or revising a note. Put each `---` delimiter on its own line, starting on line 1. Leave one blank line before the note body.

```yaml
---
title: "Types of API Testing"
aliases:
  - "API Testing Types"
  - "API Testing"
tags:
  - api
  - testing
  - api-testing
---
```

- `title` — Use the English display title with spaces. Match the first `#` heading when present.
- `aliases` — List useful alternative names, acronyms, or earlier titles. Preserve existing aliases. Use `aliases: []` if there is no useful alternative.
- `tags` — Include at least one topic tag. Reuse existing vault tags. Write new tags in lowercase English with hyphens between words and no leading `#`.
- Keep `aliases` and `tags` as YAML lists, even for one item. Use one entry per line for nonempty lists.
- Use double quotes for the title and each alias. Keep values specific to the note. Follow the example's indentation and list format.
- Remove extra keys such as `created`, `status`, `reading-time`, `course`, `module`, and `lesson`. Preserve useful course context and source attribution in the note body.
- Before finishing, verify the exact key count, names, order, and value types. The title must be a string. Both lists must contain only strings.

## Writing style

- Write titles, headings, explanations, captions, and exercises in natural English. Use the same technical term throughout a note. Expand unfamiliar abbreviations on first use.
- Give each note one central question, concept, or task. Open with the answer, definition, or learning goal in one or two sentences. Skip greetings, commentary about the draft, and offers to continue.
- Use short paragraphs. Explain what happens, why it happens, and what the reader can observe. Use direct instructions for hands-on steps.
- Introduce a small, concrete example early. Reuse its names and values as the explanation develops. Show the result and explain which detail matters.
- Keep qualifications close to the claims they limit. Name the relevant implementation, version, or assumption when behavior varies.

## Default structure

Use this outline for the body of an explanatory note after the properties block. Replace the prompts with content and choose headings that describe the topic. Omit sections that add nothing. A short definition and one example can stand alone.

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
- Use **bold** for a definition or decisive point and inline code for identifiers, commands, paths, and literal values. Use bullets for independent facts and numbered lists for sequences.
- Label fenced code blocks with their language. Use `text` for output, directory trees, and arrow diagrams. Keep input and output distinct. Use `$...$` for inline math and `$$...$$` for displayed equations. Define symbols near first use.
- Reserve callouts such as `> [!abstract]` and `> [!warning]` for a central idea or an easily missed constraint.
- Link related notes where they help the reader using `[[Note]]` or `[[Note|display text]]`. Keep embeds such as `![[diagram.png]]` near the explanation. Use descriptive Markdown links for external sources, inline or in a short **Sources** section.

## Translating and reviewing existing notes

1. Preserve technical meaning, examples, caveats, source attribution, and the distinction between original material and later commentary. Keep code behavior, literal output, formulas, and quoted source text intact. Translate explanatory comments where safe.
2. Apply the three-property rule above. Keep filenames, paths, shared tags, block IDs, and link targets stable unless the task includes migrating them. Translate human-readable titles and link labels. For a non-English filename, use `[[Existing filename|English label]]`.
3. Check incoming heading links and embeds before translating a heading. Update references together when in scope. Otherwise retain the targeted heading and flag it for a coordinated rename.
4. Review the rendered structure, code fences, math, links, and navigation. Check that the example still supports the takeaway and that no unrelated files changed.
