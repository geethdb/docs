# Cluster

A cluster spreads one database over several computers, for more data than one of them can hold. Each part is a
**group**: a single server, or a [replica set](replicas.md) whose members all hold the same part. Every record
belongs to one group, which its key decides.

Your programs notice nothing of this. They connect to any group and see the whole database: queries, joins,
changes and indexes work across all groups.

## Start one

Start a server with a new database on the second computer, and make an invitation there:

```
geethdb init
geethdb serve --listen 0.0.0.0
geethdb cluster invite
```

On the first computer, whose database can already be full, the server also needs `--listen 0.0.0.0`. Then add the
second one with the line that the invitation shows:

```
geethdb cluster add geethdb-join://...
```

Only the owner and [root](users.md#root-and-the-admins) can invite and add a group. An invitation works once and ends
after an hour. A part of the records moves over right away, while everything can be
used. `geethdb cluster` shows how far it is. geeth navigator does the same under Cluster.

To try it on one computer, give the second server two ports of its own:

```
geethdb --data one init
geethdb --data one serve
geethdb --data two init
geethdb --data two serve --port 8411 --navigator-port 8410
geethdb --data two cluster invite
geethdb --data one cluster add geethdb-join://...
```

## If a computer fails

A group that is a single server has the only copy of its records. While it is away, queries that need them fail
with "group 2 cannot be reached", and everything else goes on. **A cluster you rely on needs three members in each
group.** Then another member takes over within seconds, and moving records goes on as well.

Make a replica set out of each server first, as [Replicas](replicas.md) describes, and add it to the cluster with
`geethdb cluster invite` on one of its members. The invitation names all of them.

| What is away | What does not work |
|---|---|
| group 1 | creating, changing and removing collections and indexes; caches; changing users; adding and removing groups |
| any group | queries and changes that need its records, or cannot rule out that they do |
| one of three members | nothing |

## What you can rely on

- **A statement counts completely or not at all**, also when it changes records in several groups.
- **A confirmed change is on the drives** of every group it concerns.
- **No query sees half of a change**, and none misses a record or sees it twice because it is moving.
- **Moving records is checked.** A group gives records away only after the other one has compared them with its own.

One thing is different from a single server: if two programs change records in different groups at the same instant,
a query that runs at that very moment can see the second change without the first. Each change is still whole. A
program always sees its own confirmed changes and everything confirmed before its query started.

## Change it

| Command | |
|---|---|
| `geethdb cluster` | show the groups, what they hold and what is moving |
| `geethdb cluster invite` | on a server or replica set with an empty database: let it be added within an hour |
| `geethdb cluster add geethdb-join://...` | add a server or a replica set with an empty database |
| `geethdb cluster remove 3` | give the records of group 3 to the others; then it leaves |

Before you remove a group, let your programs use the address of another one. Keep its server running until
`geethdb cluster` does not show it any more. Afterwards its database is empty and belongs to no cluster.

A group must have the same version of geethdb as all others. To update, stop all servers, replace the program and
start them again.

If the address of a server changes, start it as before. It tells the others where it is now.

## How it is protected

The groups talk over TCP with TLS 1.3 and prove to each other who they are, as
[How servers talk to each other](server.md#how-servers-talk-to-each-other) describes. The [users](users.md) of group 1
are those of the whole cluster, and each group checks their rights itself. The same goes for
[devices](devices.md). Each server encrypts its part of the data with a [key](encryption.md) of its own.

Clusters from versions in which the groups used tokens go on by themselves, in the same way as
[replica sets](replicas.md#how-they-are-protected). Stop all servers, replace the program on all of them and
start them as before.

## How fast it is

Records are spread by their keys. A query is fast if it only needs one group, or if the groups can do most of the
work by themselves:

- One record by its key asks only the group that has it.
- [Jobs](jobs.md) group and join in all groups together. Each row goes straight to the group that works on its key.
- Filters, indexes, `count`, `sum`, `GROUP BY` and `LIMIT` run in all groups at the same time, and only the results
  are sent.
- **Joins with small tables** run in all groups, too. Each gets a copy of the small table, up to 32 MB of what the
  query needs from it, and joins its own records with it.
- **Joins of large tables** are quick if records that belong together are in the same group. Then nothing has to be sent.
  This is so if the join is about the key of one table, and the other one has `SHARD BY` with the same column in its key:

```sql
CREATE TABLE lines (order_id INT, n INT, sku TEXT, PRIMARY KEY (order_id, n)) SHARD BY (order_id);

SELECT o.city, count(*) FROM orders o JOIN lines l ON l.order_id = o.id GROUP BY o.city;
```

- Other joins of large tables fetch their records from the groups, and need enough memory. Use a [job](jobs.md) for them.

`EXPLAIN` shows what a query does: `in the same group` and `give what was found to every group` are the two quick ways.

Three groups on one computer, each with 8 cores, an order table with 1,000,000 records, 2,000,000 lines and 50,000
customers:

| | Now | Before |
|---|---|---|
| Sum for each of 7 cities | 0.06 s | 0.33 s |
| Sum for each of 50,000 customers | 0.29 s | 1.6 s |
| Orders with their customers, sum for each country | 0.18 s | 1.7 s |
| Orders of 10 customers, found by their country | 0.05 s | 0.5 s |
| Orders with their lines, sum for each city | 0.24 s | not enough memory |
| All three tables together | 0.40 s | not enough memory |

**Before** is geethdb until December 30, 2026. On several computers, the network adds to this.

## Backups

One command switches them on for all groups and their members:

```
geethdb backups to \\nas\safe --everywhere
```

From then on, every change is saved within a minute, encrypted, and you can go back to any moment:

```
geethdb --data old restore \\nas\safe --at '10m ago' --key KEY
```

This makes one database out of all groups as they were at that moment. The groups agree on the time, so a change in
several groups is in it completely or not at all. [Backups](backups.md#replicas-and-clusters) tells more,
also what to do if the servers have no folder in common or one computer is too small for everything.

`geethdb backup FOLDER` still saves a single copy of the group that is asked. Copies of several groups made that way are
not from the same moment, so a change in several groups may be only partly in them.

## Limits

- Group 1 keeps the list of groups and the caches. It cannot be removed.
- A unique index has to include the columns after `SHARD BY`, or the whole key if there is none.
- If a group is gone for good, its records are gone with it unless it has replicas or backups. No more records can
  move then. Start a new cluster and load the [backups](backups.md#replicas-and-clusters) of all groups.
- `status`, `verify`, `backup`, `backups`, `checkpoint`, `split`, `history`, `journal` and `apm` are about the group
  that is asked.
- All of this was tested in a simulator, and with real programs on one computer, but not yet on several real
  computers.
