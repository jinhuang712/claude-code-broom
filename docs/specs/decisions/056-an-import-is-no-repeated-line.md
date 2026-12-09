# 056. An import declaration is no line of a repeated block

Decided: 2026-12-09

---

## The problem

A clone's size counted every code line in its span, import declarations among them. Two modules that use the same helpers import them alike, and a formatter that puts one name per line makes a long import out of a short list. A TypeScript repo met it on 0.32.3: a change moved a constant, the formatter joined an import onto one line, and the import tails of two modules lined up as a repeated block past the limit. The commit was blocked, though no statement besides an import repeated.

Merging the two modules would have undone a split made for file length. Re-exporting the constant from its old place would have kept a second door open only to hold the count down.

---

## The choice

A clone's size counts the code lines of its span that no import declaration spans. The import lines come from the file's syntax tree, as they do for a file's growth (decision 007): Python's from `ast`, Swift's from SourceKit's tokens, and Go's, TS/JS's, Rust's and CSS's from ast-grep's rules `*-imports.yml`.

The clone finder computes the lines it counts in one place, so every reader of a clone's size gets the same count: `duplicate_lines` and the counter of duplicate test blocks.

---

## Not chosen

- **Skip import tokens in jscpd with `--ignore-pattern`**: The pattern is a regex over the text, and a multi-line import, an `export … from` and a `require` each need their own. broom reads code from a syntax tree, never from a pattern of its text (decision 038).
- **Leave it to an accepted finding**: Every module split for length would ask the user again.

---

## Consequences

A block of imports alone is no clone. A block of imports and code counts its code: two modules that repeat 14 lines of a function under 33 lines of imports get a hint for 14 lines, where before they were blocked for 47.

Since 2026-12-09 Rust's `use` and `extern crate` and CSS's `@import` are read as imports too, so they count neither for a repeated block nor for a file's growth. SCSS's `@use` and `@forward` still count: the CSS grammar reads them as an error, and no node holds them.

Without ast-grep the imports of Go, TS/JS, Rust and CSS can't be read, nor Swift's without SourceKit. They count then, as the comments of those files do.
