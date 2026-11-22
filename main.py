from construct import (
    Bitwise,
    Byte,
    Bytes,
    Computed,
    Flag,
    Struct,
    BitsInteger,
    Bytewise,
    Int32ul,
    If,
    IfThenElse,
    Int16ul,
    this,
)


def string_literal() -> Struct:
    """
    https://github.com/rust-lang/rust/blob/cfbdc2c36d002ed80dbc1cd918d84f6c18e901be/library/core/src/fmt/mod.rs#L644
    ```
    - Literal string piece:
          Pieces that must be formatted verbatim (e.g. "hello " and "\n" in "hello {name}\n")
          appear literally in the template byte sequence, prefixed by their length.

          For pieces of up to 127 bytes, these are  represented as a single byte containing the
          length followed directly by the bytes of the string:
          ┌───┬────────────────────────────┐
          │len│    `len` bytes (utf-8)     │ (e.g. b"\x06hello ")
          └───┴────────────────────────────┘

          For larger pieces up to u16::MAX bytes, these are  represented as a 0x80 followed by
          their length in 16-bit little endian, followed by the bytes of the string:
          ┌────┬─────────┬───────────────────────────┐
          │0x80│   len   │   `len` bytes (utf-8)     │ (e.g. b"\x80\x00\x01hello … ")
          └────┴─────────┴───────────────────────────┘

          Longer pieces are split into multiple pieces of max u16::MAX bytes (at utf-8 boundaries).
    ```
    """
    return Struct(
        "_len_indicator" / Byte,
        "literal_data"
        / IfThenElse(
            this._len_indicator != 0x80,
            Struct(
                "len" / Computed(lambda ctx: ctx._._len_indicator),
                "bytes" / Bytes(lambda ctx: ctx._._len_indicator),
            ),
            Struct("len" / Int16ul, "bytes" / Bytes(this.len)),
        ),
    )


def placeholder() -> Struct:
    """
    https://github.com/rust-lang/rust/blob/cfbdc2c36d002ed80dbc1cd918d84f6c18e901be/library/core/src/fmt/mod.rs#L662
    ```
    - Placeholder:
          Placeholders (e.g. `{name}` in "hello {name}") are represented as a byte with the highest
          two bits set, followed by zero or more fields depending on the flags in the first byte:
          ┌──────────┬┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┬┄┄┄┄┄┄┄┄┄┄┄┬┄┄┄┄┄┄┄┄┄┄┄┬┄┄┄┄┄┄┄┄┄┄┄┐
          │0b11______│       flags       ┊   width   ┊ precision ┊ arg_index ┊ (e.g. b"\xc2\x05\0")
          └────││││││┴┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┄┴┄┄┄┄┄┄┄┄┄┄┄┴┄┄┄┄┄┄┄┄┄┄┄┴┄┄┄┄┄┄┄┄┄┄┄┘
               ││││││        32 bit          16 bit      16 bit      16 bit
               │││││└─ flags present
               ││││└─ width present
               │││└─ precision present
               ││└─ arg_index present
               │└─ width indirect
               └─ precision indirect

          All fields other than the first byte are optional and only present when their
          corresponding flag is set in the first byte.

          So, a fully default placeholder without any options is just a single byte:
          ┌──────────┐
          │0b11000000│ (b"\xc0")
          └──────────┘

          The fields are stored as little endian.

          The `flags` fields corresponds to the `flags` field of `FormattingOptions`.
          See doc comment of `FormattingOptions::flags` for details.

          The `width` and `precision` fields correspond to their respective fields in
          `FormattingOptions`. However, if their "indirect" flag is set, the field contains the
          index in the `args` array where the dynamic width or precision is stored, rather than the
          value directly.

          The `arg_index` field is the index into the `args` array for the argument to be
          formatted.

          If omitted, the flags, width and precision of the default FormattingOptions::new() are
          used.

          If the `arg_index` is omitted, the next argument in the `args` array is used (starting
          at 0).
    ```
    """
    return Struct(
        "field_flags"
        / Bitwise(
            Struct(
                "placeholder_signature" / BitsInteger(2),
                "precision_indirect" / Flag,
                "width_indirect" / Flag,
                "arg_index_present" / Flag,
                "precision_present" / Flag,
                "width_present" / Flag,
                "flags_present" / Flag,
            )
        ),
        "flags" / Bytewise(If(this.field_flags.flags_present is True, Int32ul)),
        "width" / Bytewise(If(this.field_flags.width_present is True, Int16ul)),
        "precision" / Bytewise(If(this.field_flags.width_present is True, Int16ul)),
        "arg_index" / Bytewise(If(this.field_flags.arg_index_present is True, Int16ul)),
    )


def main():
    print(string_literal().parse(b"\x06hello "))
    print(string_literal().parse(b"\x80\x10\x00hello world!!!!!"))
    print(placeholder().parse(b"\xc0"))


if __name__ == "__main__":
    main()
