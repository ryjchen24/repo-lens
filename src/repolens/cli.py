import typer

app = typer.Typer(no_args_is_help=True)

@app.command()
def ingest(repo: str, issues: bool = True, blurbs: bool = False, force: bool = False):
    from .ingest.pipeline import ingest as run
    owner, name = repo.split("/")
    run(owner, name, issues=issues, blurbs=blurbs, force=force)