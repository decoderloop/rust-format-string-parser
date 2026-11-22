from rust_format_string_helper import parser
from construct import Container, ListContainer


def test_string_literal_parsing():
    assert parser.string_literal().parse(b"\x06hello ") == Container(
        literal_data=Container(len=6, bytes=b"hello ")
    )
    assert parser.string_literal().parse(b"\x80\x10\x00hello world!!!!!") == Container(
        literal_data=Container(len=16, bytes=b"hello world!!!!!")
    )


def test_placeholder_parsing():
    assert parser.placeholder().parse(b"\xc0") == Container(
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
        template_piece=Container(literal_data=Container(len=6, bytes=b"hello "))
    )
    assert parser.template_piece().parse(b"\x80\x10\x00hello world!!!!!") == Container(
        template_piece=Container(
            literal_data=Container(len=16, bytes=b"hello world!!!!!")
        )
    )
    assert parser.template_piece().parse(b"\xc0") == Container(
        template_piece=Container(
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
    assert parser.template_piece().parse(b"\x00") == Container(template_piece=False)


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
            Container(template_piece=False),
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
                    literal_data=Container(len=16, bytes=b"hello world!!!!!")
                )
            ),
            Container(
                template_piece=Container(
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
            Container(template_piece=False),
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
                    literal_data=Container(len=0x11, bytes=b"Captured stdout: ")
                )
            ),
            Container(
                template_piece=Container(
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
                template_piece=Container(literal_data=Container(len=0x1, bytes=b"\n"))
            ),
            Container(template_piece=False),
        ]
    )
