from rust_format_string_helper import parser


def main():
    print(parser.string_literal().parse(b"\x06hello "))
    print(parser.string_literal().parse(b"\x80\x10\x00hello world!!!!!"))
    print(parser.placeholder().parse(b"\xc0"))

    print(parser.template_piece().parse(b"\x06hello "))
    print(parser.template_piece().parse(b"\x80\x10\x00hello world!!!!!"))
    print(parser.template_piece().parse(b"\xc0"))
    print(parser.template_piece().parse(b"\x00"))

    print(parser.template().parse(b"\x80\x10\x00hello world!!!!!\xc0\x00"))

    print(
        parser.template().parse(
            bytes.fromhex("114361707475726564207374646f75743a20c0010a00")
        )
    )


if __name__ == "__main__":
    main()
