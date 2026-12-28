from typing import Annotated

import typer
from sqlalchemy import text

from bank.db import SessionLocal, engine
from bank.models import Account
from bank.reports import payment_report
from bank.rules import BankError
from bank.services.pay import pay
from bank.services.transfer import transfer
from scripts.run_workers import run_workers

app = typer.Typer(no_args_is_help=True)
Positive = Annotated[int, typer.Argument(min=1, max=2**31 - 1)]
Amount = Annotated[int, typer.Argument(min=1, max=2**63 - 1)]


@app.command("create-account")
def create_account(
    owner: str,
    balance: Annotated[int, typer.Option(min=0, max=2**63 - 1)] = 0,
):
    owner = owner.strip()
    if not 1 <= len(owner) <= 100:
        raise typer.BadParameter("owner must contain 1 to 100 characters", param_hint="OWNER")
    with SessionLocal.begin() as session:
        account = Account(owner=owner, balance=balance)
        session.add(account)
        session.flush()
        account_id = account.id
    typer.echo(account_id)


@app.command("transfer")
def transfer_command(from_id: Positive, to_id: Positive, amount: Amount):
    try:
        typer.echo(transfer(from_id, to_id, amount))
    except BankError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@app.command("pay")
def pay_command(account_id: Positive, amount: Amount):
    try:
        typer.echo(pay(account_id, amount))
    except BankError as error:
        typer.echo(str(error), err=True)
        raise typer.Exit(1) from error


@app.command()
def report(account_id: Positive, channel: str | None = None, tag: str | None = None):
    with SessionLocal() as session:
        if session.get(Account, account_id) is None:
            typer.echo("account missing", err=True)
            raise typer.Exit(1)
        typer.echo("id	created_at	amount	running_total")
        for row in session.execute(payment_report(account_id, channel=channel, tag=tag)):
            typer.echo(f"{row.id}	{row.created_at.isoformat()}	{row.amount}	{row.running_total}")


@app.command("run-workers")
def workers(count: Annotated[int, typer.Option(min=1, max=32)] = 3):
    typer.echo(f"done: {len(run_workers(count))}")


@app.command()
def diagnose():
    with engine.connect() as conn:
        locks = conn.execute(text("""
            SELECT mode, granted, count(*) FROM pg_locks
            WHERE database IS NULL OR database = (SELECT oid FROM pg_database WHERE datname = current_database())
            GROUP BY mode, granted ORDER BY granted, mode
        """)).all()
        waits = conn.execute(text("""
            SELECT pid, wait_event, pg_blocking_pids(pid) AS blocking_pids
            FROM pg_stat_activity
            WHERE datname = current_database() AND wait_event_type = 'Lock'
        """)).all()
        typer.echo(engine.pool.status())
        typer.echo(f"locks: {locks}")
        typer.echo(f"waiting: {waits}")


if __name__ == "__main__":
    app()
