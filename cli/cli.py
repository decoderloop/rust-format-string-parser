from rust_format_string_parser import parser
import click


@click.command()
@click.argument("hex_bytes", help="Hex-encoded bytes to parse")
def cli(hex_bytes):
    click.echo(parser.parse_template(bytes.fromhex(hex_bytes)))


if __name__ == "__main__":
    cli()
