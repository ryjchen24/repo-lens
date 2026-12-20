import typer

app = typer.Typer(no_args_is_help=True)

@app.command()
def ingest(repo: str, issues: bool = True, blurbs: bool = False, force: bool = False):
    from .db import parse_repo
    from .ingest.pipeline import ingest as run
    owner, name = parse_repo(repo)
    run(owner, name, issues=issues, blurbs=blurbs, force=force)

@app.command()
def ask(question: str, repo: str = typer.Option(..., "--repo", "-r")):
    from .db import connect, get_repo_ids
    from .generation.answer import answer
    conn = connect()
    a = answer(question, get_repo_ids(conn, repo), conn=conn)
    typer.echo(a.text)
    typer.echo("\nSources:")
    for c in a.chunks:
        typer.echo(f"  [{c.label}]")
    if a.bad_citations:
        typer.echo(f"\nWARNING invalid citations: {a.bad_citations}")