# Rust Format String Parser

A library for parsing the Rust fmt::Arguments format string encoding representation, present in Rust binaries produced after Rust 1.93.0.

See [rust-lang/rust: New format_args!() and fmt::Arguments implementation - #148789](https://github.com/rust-lang/rust/pull/148789) for more details on this representation.

This library is a work in progress. For now, a basic CLI tool is provided in `cli/cli.py`.