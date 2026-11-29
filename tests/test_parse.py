from rust_format_string_helper import parser
from construct import Container, ListContainer


def test_string_literal_parsing():
    assert parser.string_literal().parse(b"\x06hello ") == Container(
        template_piece_type=parser.TemplatePieceType.StringLiteral,
        literal_data=Container(len=6, bytes=b"hello "),
    )
    assert parser.string_literal().parse(b"\x80\x10\x00hello world!!!!!") == Container(
        template_piece_type=parser.TemplatePieceType.StringLiteral,
        literal_data=Container(len=16, bytes=b"hello world!!!!!"),
    )


def test_placeholder_parsing():
    assert parser.placeholder().parse(b"\xc0") == Container(
        template_piece_type=parser.TemplatePieceType.Placeholder,
        field_flags=Container(
            placeholder_signature=3,
            precision_indirect=False,
            width_indirect=False,
            arg_index_present=False,
            precision_present=False,
            width_present=False,
            flags_present=False,
        ),
        flags=None,
        width=None,
        precision=None,
        arg_index=None,
    )


def test_template_piece_parsing():
    assert parser.template_piece().parse(b"\x06hello ") == Container(
        template_piece=Container(
            template_piece_type=parser.TemplatePieceType.StringLiteral,
            literal_data=Container(len=6, bytes=b"hello "),
        )
    )
    assert parser.template_piece().parse(b"\x80\x10\x00hello world!!!!!") == Container(
        template_piece=Container(
            template_piece_type=parser.TemplatePieceType.StringLiteral,
            literal_data=Container(len=16, bytes=b"hello world!!!!!"),
        )
    )
    assert parser.template_piece().parse(b"\xc0") == Container(
        template_piece=Container(
            template_piece_type=parser.TemplatePieceType.Placeholder,
            field_flags=Container(
                placeholder_signature=3,
                precision_indirect=False,
                width_indirect=False,
                arg_index_present=False,
                precision_present=False,
                width_present=False,
                flags_present=False,
            ),
            flags=None,
            width=None,
            precision=None,
            arg_index=None,
        )
    )
    assert parser.template_piece().parse(b"\x00") == Container(
        template_piece=Container(
            template_piece_type=parser.TemplatePieceType.EndIndicator,
        )
    )


def test_template_parsing_single_placeholder():
    """
    ```rust
    format_args!("{}", var);
    ```
    """
    assert parser.template().parse(b"\xc0\x00") == ListContainer(
        [
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.Placeholder,
                    field_flags=Container(
                        placeholder_signature=3,
                        precision_indirect=False,
                        width_indirect=False,
                        arg_index_present=False,
                        precision_present=False,
                        width_present=False,
                        flags_present=False,
                    ),
                    flags=None,
                    width=None,
                    precision=None,
                    arg_index=None,
                )
            ),
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.EndIndicator,
                )
            ),
        ]
    )


def test_template_parsing_single_string_literal_single_placeholder():
    """
    ```rust
    format_args!("hello world!!!!!{}", var);
    ```
    """
    assert parser.template().parse(
        b"\x80\x10\x00hello world!!!!!\xc0\x00"
    ) == ListContainer(
        [
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.StringLiteral,
                    literal_data=Container(len=16, bytes=b"hello world!!!!!"),
                )
            ),
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.Placeholder,
                    field_flags=Container(
                        placeholder_signature=3,
                        precision_indirect=False,
                        width_indirect=False,
                        arg_index_present=False,
                        precision_present=False,
                        width_present=False,
                        flags_present=False,
                    ),
                    flags=None,
                    width=None,
                    precision=None,
                    arg_index=None,
                )
            ),
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.EndIndicator,
                )
            ),
        ]
    )


def test_template_parsing_multiple_string_literal_single_placeholder():
    """
    ```rust
    println!("Captured stdout: {}", var);
    ```
    """
    assert parser.template().parse(
        bytes.fromhex("114361707475726564207374646f75743a20c0010a00")
    ) == ListContainer(
        [
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.StringLiteral,
                    literal_data=Container(len=0x11, bytes=b"Captured stdout: "),
                )
            ),
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.Placeholder,
                    field_flags=Container(
                        placeholder_signature=3,
                        precision_indirect=False,
                        width_indirect=False,
                        arg_index_present=False,
                        precision_present=False,
                        width_present=False,
                        flags_present=False,
                    ),
                    flags=None,
                    width=None,
                    precision=None,
                    arg_index=None,
                )
            ),
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.StringLiteral,
                    literal_data=Container(len=0x1, bytes=b"\n"),
                )
            ),
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.EndIndicator,
                )
            ),
        ]
    )


def test_template_parsing_multiple_string_literal_single_placeholder():
    """
    https://github.com/rustls/rustls/blob/4ce60f1a7b8993c5a851b31fa327ff3318a23c52/rustls/src/webpki/anchors.rs#L55
    ```rust
    debug!("add_parsable_certificates processed {valid_count} valid and {invalid_count} invalid certs");
    ```
    """
    assert parser.template().parse(
        bytes.fromhex(
            "246164645f7061727361626c655f6365727469666963617465732070726f63657373656420c00b2076616c696420616e6420c00e20696e76616c696420636572747300"
        )
    ) == ListContainer(
        [
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.StringLiteral,
                    literal_data=Container(
                        len=36, bytes=b"add_parsable_certificates processed "
                    ),
                )
            ),
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.Placeholder,
                    field_flags=Container(
                        placeholder_signature=3,
                        precision_indirect=False,
                        width_indirect=False,
                        arg_index_present=False,
                        precision_present=False,
                        width_present=False,
                        flags_present=False,
                    ),
                    flags=None,
                    width=None,
                    precision=None,
                    arg_index=None,
                )
            ),
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.StringLiteral,
                    literal_data=Container(len=11, bytes=b" valid and "),
                )
            ),
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.Placeholder,
                    field_flags=Container(
                        placeholder_signature=3,
                        precision_indirect=False,
                        width_indirect=False,
                        arg_index_present=False,
                        precision_present=False,
                        width_present=False,
                        flags_present=False,
                    ),
                    flags=None,
                    width=None,
                    precision=None,
                    arg_index=None,
                )
            ),
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.StringLiteral,
                    literal_data=Container(len=14, bytes=b" invalid certs"),
                )
            ),
            Container(
                template_piece=Container(
                    template_piece_type=parser.TemplatePieceType.EndIndicator,
                )
            ),
        ]
    )
