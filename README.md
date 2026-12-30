# geethdb documentation

geethdb is a database with one engine for many kinds of work: SQL, documents, caching, jobs over large data, search by
words and by meaning, and answers from your own texts. It runs on one computer or on many, keeps everything encrypted,
and comes with geeth navigator, an app in the browser to look at your data and work with it.

## Start here

1. [Getting started](getting-started.md): install it, make a database and ask the first questions
2. [Queries](queries.md): SQL and document queries, indexes, transactions, and the cache

## Work with your data

| Guide | What it is about |
|---|---|
| [Queries](queries.md) | SQL and document queries on the same data |
| [Jobs](jobs.md) | map and reduce over whole tables, page ranking, and learning from data |
| [Search](search.md) | finding texts by their words, by vectors, and by what they are about |
| [Import and export](files.md) | JSON and CSV files, for other programs and from them |
| [Answers from your texts](answers.md) | letting an AI answer questions, with sources |
| [Benchmarks](benchmarks.md) | how fast and how good it is, measured with public data, and how to repeat that |

## Let others use it

| Guide | What it is about |
|---|---|
| [The server](server.md) | geeth navigator, programs in TypeScript, Python and Rust, monitoring, and every request |
| [APIs, sockets and schemas](api.md) | one address, JSON over HTTP, hearing of changes, and types for your programs |
| [Users and their rights](users.md) | who may do what, and the journal of who has done what |
| [Connecting over the internet](devices.md) | letting in only the computers that you have invited |
| [A relay](relay.md) | reaching a server behind a router that you cannot change |

## Keep it safe

| Guide | What it is about |
|---|---|
| [Encryption and keys](encryption.md) | the encrypted database, its key, a password, and older copies |
| [A witness on another computer](witness.md) | noticing an older copy even if somebody controls the whole computer |
| [Another user for the server](service.md) | keeping other programs on the computer away from the database |
| [Backups](backups.md) | every change saved by itself, and going back to any moment |
| [Testing a drive](drive-test.md) | whether your drive keeps what it has saved when the power fails |

## Use several computers

| Guide | What it is about |
|---|---|
| [Replicas](replicas.md) | the same data on several computers, so that one can fail |
| [Cluster](cluster.md) | one database spread over many computers, for more data than one can hold |

## Look inside

[How geethdb stores data](storage-format.md) describes the files, byte by byte, and the rules that keep data safe.
[For security experts](security.md) says what geethdb promises against whom, how, and where it is weakest.

## Before you rely on it

geethdb is young. It is tested in a simulator that stops it at every step, by killing real programs, and by comparing
its answers with those of SQLite. Virtual computers have [lost their power](drive-test.md#what-was-tested-already) while
it was writing. It has not been through a power cut of a real computer, replicas and clusters have not run on several
real computers yet, and no expert from outside has checked its security. **Do not keep the only copy of anything
important in it.** [`geethdb export`](files.md) writes one that you can read without geethdb. Each guide ends with the
limits of its part.

Copyright 2026 Geeth LLC. All rights reserved. MongoDB, Hadoop, Spark, SQLite and other names in these guides are trademarks
of their owners, who have nothing to do with geethdb. [NOTICE.txt](NOTICE.txt) says more.
