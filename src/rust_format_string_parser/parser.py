import construct
import enum
import io

from construct import (
    Bitwise,
    Byte,
    Bytes,
    Computed,
    ExprValidator,
    Flag,
    Struct,
    BitsInteger,
    Bytewise,
    Int32ul,
    If,
    IfThenElse,
    Int16ul,
    this,
    Peek,
    Switch,
    RepeatUntil,
    BitStruct,
)

construct.setGlobalPrintFullStrings(enabled=True)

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
        "template_piece_type" / Computed(TemplatePieceType.StringLiteral),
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


def formatting_option_flags() -> BitStruct:
    """
    https://github.com/rust-lang/rust/blob/cfbdc2c36d002ed80dbc1cd918d84f6c18e901be/library/core/src/fmt/mod.rs#L288
    ```
    /// Options for formatting.
    ///
    /// `FormattingOptions` is a [`Formatter`] without an attached [`Write`] trait.
    /// It is mainly used to construct `Formatter` instances.
    #[derive(Copy, Clone, Debug, PartialEq, Eq)]
    #[unstable(feature = "formatting_options", issue = "118117")]
    pub struct FormattingOptions {
        /// Flags, with the following bit fields:
        ///
        /// ```text
        ///   31  30  29  28  27  26  25  24  23  22  21  20                              0
        /// ┌───┬───────┬───┬───┬───┬───┬───┬───┬───┬───┬──────────────────────────────────┐
        /// │ 0 │ align │ p │ w │ X?│ x?│'0'│ # │ - │ + │               fill               │
        /// └───┴───────┴───┴───┴───┴───┴───┴───┴───┴───┴──────────────────────────────────┘
        ///   │     │     │   │  └─┬───────────────────┘ └─┬──────────────────────────────┘
        ///   │     │     │   │    │                       └─ The fill character (21 bits char).
        ///   │     │     │   │    └─ The debug upper/lower hex, zero pad, alternate, and plus/minus flags.
        ///   │     │     │   └─ Whether a width is set. (The value is stored separately.)
        ///   │     │     └─ Whether a precision is set. (The value is stored separately.)
        ///   │     ├─ 0: Align left. (<)
        ///   │     ├─ 1: Align right. (>)
        ///   │     ├─ 2: Align center. (^)
        ///   │     └─ 3: Alignment not set. (default)
        ///   └─ Always zero.
        /// ```
        // Note: This could use a pattern type with range 0x0000_0000..=0x7dd0ffff.
        // It's unclear if that's useful, though.
        flags: u32,
        /// Width if width flag (bit 27) above is set. Otherwise, always 0.
        width: u16,
        /// Precision if precision flag (bit 28) above is set. Otherwise, always 0.
        precision: u16,
    }
    ```
    """
    return BitStruct(
        "signature" / Flag,
        "alignment" / BitsInteger(2), # Corresponds to the '<', '>', '^' formatting parameters, for specifying alignment, as documented in https://doc.rust-lang.org/std/fmt/#fillalignment
        "precision_present" / Flag,
        "width_present" / Flag,
        "debug_upper_hex" / Flag,  # Corresponds to the 'X?' formatting parameter, for specifying Debug with upper-case hexadecimal integers, as documented in https://doc.rust-lang.org/std/fmt/#formatting-traits
        "debug_lower_hex" / Flag,  # Corresponds to the 'x?' formatting parameter, for specifying Debug with lower-case hexadecimal integers, as documented in https://doc.rust-lang.org/std/fmt/#formatting-traits
        "zero_pad" / Flag,  # Corresponds to the '0' formatting parameter, for specifying zero-padding, as documented in https://doc.rust-lang.org/std/fmt/#sign0
        "alternate" / Flag,  # Corresponds to the '#' formatting parameter, for specifying the "alternate" form of printing, as documented in https://doc.rust-lang.org/std/fmt/#sign0
        "minus" / Flag,  # Corresponds to the '-' formatting parameter, which is currently unused, as documented in https://doc.rust-lang.org/std/fmt/#sign0
        "plus" / Flag,  # Corresponds to the '+' formatting parameter, for specifying that the sign should always be printed, as documented in https://doc.rust-lang.org/std/fmt/#sign0
        "fill" / BitsInteger(21), # Corresponds to the [fill] formatting parameter, for specifying the fill character to use when printing with alignment, as documented in https://doc.rust-lang.org/std/fmt/#fillalignment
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
        "template_piece_type" / Computed(TemplatePieceType.Placeholder),
        "field_flags"
        / Bitwise(
            Struct(
                "placeholder_signature"
                / ExprValidator(BitsInteger(2), lambda obj, _ctx: obj == 0b11),
                "precision_indirect" / Flag,
                "width_indirect" / Flag,
                "arg_index_present" / Flag,
                "precision_present" / Flag,
                "width_present" / Flag,
                "flags_present" / Flag,
            )
        ),
        "flags"
        / Bytewise(
            If(this.field_flags.flags_present is True, formatting_option_flags())
        ),
        "width" / Bytewise(If(this.field_flags.width_present is True, Int16ul)),
        "precision" / Bytewise(If(this.field_flags.width_present is True, Int16ul)),
        "arg_index" / Bytewise(If(this.field_flags.arg_index_present is True, Int16ul)),
    )


def end_indicator():
    return Struct(
        "template_piece_type" / Computed(TemplatePieceType.EndIndicator),
    )


class TemplatePieceType(enum.Enum):
    EndIndicator = enum.auto()
    Placeholder = enum.auto()
    StringLiteral = enum.auto()


def template_piece() -> Struct:
    """
    https://github.com/rust-lang/rust/blob/cfbdc2c36d002ed80dbc1cd918d84f6c18e901be/library/core/src/fmt/mod.rs#L626
    ```
    2) Placeholders representation (e.g. format_args!("hello {name}\n"))
                ┌────────────────────────────────┐
      template: │           *const u8            │ ─▷ b"\x06hello \x80\x01\n\x00"
                ├────────────────────────────────┤
      args:     │     &'a [Argument<'a>; _]     0│ (lower bit is 0 due to alignment of Argument type)
                └────────────────────────────────┘
      In this representation, the template is a byte sequence encoding both the literal string pieces
      and the placeholders (including their options/flags).

      The `args` pointer points to an array of `fmt::Argument<'a>` values, of sufficient length to
      match the placeholders in the template.

      `fmt::Arguments::new()` constructs this representation from a template byte slice and a slice
      of arguments. This function is unsafe, as the template is assumed to be valid and the args
      slice is assumed to have elements matching the template.

      The template byte sequence is the concatenation of parts of the following types:
      - Literal string piece: Pieces that must be formatted verbatim (e.g. "hello " and "\n" in "hello {name}\n") appear literally in the template byte sequence, prefixed by their length. [...]
      - Placeholder: Placeholders (e.g. `{name}` in "hello {name}") are represented as a byte with the highest two bits set [...]
      - End:
            A single zero byte marks the end of the template:
            ┌───┐
            │ 0 │ ("\0")
            └───┘

            (Note that a zero byte may also occur naturally as part of the string pieces or flags,
            width, precision and arg_index fields above. That is, the template byte sequence ends
            with a 0 byte, but isn't terminated by the first 0 byte.)
    ```
    """

    def determine_piece_type(piece_type_indicator_byte: int) -> TemplatePieceType:
        if piece_type_indicator_byte == 0:
            return TemplatePieceType.EndIndicator
        if piece_type_indicator_byte & 0b_1100_0000 == 0b_1100_0000:
            return TemplatePieceType.Placeholder
        else:
            return TemplatePieceType.StringLiteral

    return Struct(
        "_piece_type_indicator" / Peek(Byte),
        "template_piece"
        / Switch(
            lambda ctx: determine_piece_type(ctx._piece_type_indicator),
            {
                TemplatePieceType.EndIndicator: end_indicator(),
                TemplatePieceType.Placeholder: placeholder(),
                TemplatePieceType.StringLiteral: string_literal(),
            },
        ),
    )


def template():
    return RepeatUntil(
        lambda obj, parsed_element_list, context: parsed_element_list[-1].template_piece.template_piece_type == TemplatePieceType.EndIndicator,
        "template_piece" / template_piece(),
    )


def parse_template(data: bytes):
    parsed = template().parse(data)
    # Post-process to get arg indices
    # TODO: What happens when we have a placeholder field where
    # arg_index_present is True, with a set value of say 17,
    # followed by a field where
    # arg_index_present is False, with no set value?
    # What should the value of arg_index be for the second field?
    # Should it increment from where the "last" arg_index_present was,
    # i.e. should it have a value of 18?
    current_arg_idx = 0
    for item in parsed:
        if item.template_piece.template_piece_type is TemplatePieceType.Placeholder:
            if item.template_piece.field_flags.arg_index_present:
                pass
            else:
                item.template_piece.arg_index = current_arg_idx
                current_arg_idx += 1
    return parsed

def parse_template_from_stream(stream: io.BytesIO):
    parsed = template().parse_stream(stream)
    # Post-process to get arg indices
    # TODO: What happens when we have a placeholder field where
    # arg_index_present is True, with a set value of say 17,
    # followed by a field where
    # arg_index_present is False, with no set value?
    # What should the value of arg_index be for the second field?
    # Should it increment from where the "last" arg_index_present was,
    # i.e. should it have a value of 18?
    current_arg_idx = 0
    for item in parsed:
        if item.template_piece.template_piece_type is TemplatePieceType.Placeholder:
            if item.template_piece.field_flags.arg_index_present:
                pass
            else:
                item.template_piece.arg_index = current_arg_idx
                current_arg_idx += 1
    return parsed
