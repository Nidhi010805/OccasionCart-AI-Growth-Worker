# Learning note: connection poolers and prepared statements

## The unfamiliar concept

Before this assignment, I treated the database URL as one setting: paste it
into `.env` and the app connects. Running the Growth Worker against Supabase
taught me there is a **connection pooler** between my app and PostgreSQL, and
that the kind of pooler changes what the database driver is allowed to do.

Supabase offers two pooler modes:

* **Session mode** (port 5432): my app keeps the same database connection for
  as long as it is connected.
* **Transaction mode** (port 6543): after every transaction, the pooler may
  hand my next query to a *different* database connection, so many clients
  can share a few connections.

The second concept was **prepared statements**. When psycopg 3 (my PostgreSQL
driver) sees the same query run several times (5 by default), it asks the
server to *prepare* it: parse and plan it once, then reuse it by name, such as
`_pg3_0`. That name belongs to one server connection.

## What I attempted

I ran the backend on my laptop against Supabase through the transaction pooler
(port 6543). The older pages of the app worked. Then I clicked **Start run** on
the Growth Worker, which checks every customer and runs the same queries for
each of them.

## What failed

The request returned `500 Internal Server Error`, and the log showed:

```
psycopg.errors.DuplicatePreparedStatement: prepared statement "_pg3_0" already exists
```

It only appeared once a query had repeated enough times to be prepared, which
is why the rest of the app had seemed fine. psycopg prepared `_pg3_0` on one
connection, the transaction pooler moved me to another connection, and
psycopg's bookkeeping no longer matched what the server had. The failure was
caused by the environment, not by the worker's logic, and the same code had
passed every test on a direct local PostgreSQL connection.

The interrupted runs also left drafted tasks behind, and the next run skipped
those customers with `ACTIVE_TASK_EXISTS`. That confused me at first, but it
showed the duplicate protection working even after a crash.

## What changed

* In `backend/app/core/database.py` I set `prepare_threshold=None` in the
  connection arguments, so psycopg never prepares statements. The tests'
  database engine got the same setting.
* The alternative is the session pooler (port 5432), which keeps one
  connection per client. Prepared statements work there, but it supports
  fewer simultaneous clients.
* After the fix, all 214 tests and 9 evaluation scenarios passed against
  Supabase from my Windows machine.

## What I took away

The same code can be correct on one setup and fail on another, so "it passes
the tests" depends on *where* the tests run. Before deploying anything for a
real merchant, I would now ask which connection path the app uses (direct,
session pooler or transaction pooler) and run at least one test there. This
matters for Eko's setting too, where connections may be unreliable and
infrastructure is shared.