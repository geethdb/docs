# Users and their rights

Whoever uses a database from another computer needs a user: each person and each program one of its own. Then each of
them can only do what it has to, and you can shut one out without the others noticing.

## Let someone in

```
geethdb users add ada write shop.*
geethdb users add reports read --days 90
```

The first line makes a user `ada` who can change the records of the database `shop`. The second one makes a user for a
program that reads everything, whose token ends after 90 days. Each command shows a line like this:

```
geethdb://TOKEN@HOST:8401/FINGERPRINT
```

It goes into programs, into `geethdb --server` and into the sign-in page of geeth navigator. **Copy it at once and send
it like a password.** The database only keeps a hash of the token, so nobody can show it again.

In Navigator, admins do all of this under Users.

## What the levels allow

| Level | Allows |
|---|---|
| `read` | reading records, searching, asking, running jobs |
| `write` | also adding, changing and deleting records |
| `manage` | also creating, changing and dropping collections, tables, indexes and caches, and saving the results of jobs |
| `admin` | everything, also users, members and groups |

Behind the level come the collections it is for:

| Written as | Meaning |
|---|---|
| nothing | all collections |
| `users` | the collection `users` |
| `shop.*` | all collections of the database `shop`, also those to come |

A user can have several rights. If more than one fits, the highest counts. `admin` is always for everything.

What someone may not read does not turn up for them: not in lists, and errors do not say whether it exists.

## Change it

| Command | |
|---|---|
| `geethdb users` | show the users, what they may do and until when their tokens are valid |
| `geethdb users grant ada read reports` | give another right, or change the level of one |
| `geethdb users revoke ada reports` | take this right away; without a collection, all of them |
| `geethdb users token ada` | make a new token; the old one ends at once |
| `geethdb users token ada --keep` | make another one, while the old ones stay valid. A user can have 8 |
| `geethdb users remove ada` | shut the user out |

To change the token of a program without a break, make a new one with `--keep`, put it into the program, and make a
last one without `--keep` later, or let the old one end by itself with `--days`.

## The owner

Whoever can read the file `SERVER` in the folder of the database is its owner and can do everything. This only works on
the computer of the server, so keep that folder private. If the key has a
[password](encryption.md#a-password-for-the-key), the file is not enough: the owner is whoever knows the password.
`geethdb` commands for the folder work this way, and need no user. `backup`, `stop` and changing the
[backups](backups.md) are only possible there, even for admins.

## Who has done what

```
geethdb journal
geethdb journal 100 --user ada
```

The first line shows the latest 20 requests that changed something or were turned away, the second one the latest 100
of `ada`. Each has the time, the user, the address and what it was about. Requests of an invited
[device](devices.md) also show its name. Only admins can see the journal.

- **What people have written into the database is not in it.** A query appears with its shape only, such as
  `UPDATE users SET mail = ? WHERE id = ?`, and the keys of records are left out, too. `geethdb serve --record-values`
  keeps them, if you need to know exactly what was changed. Tokens and keys never appear.
- **Reading is not in it,** unless the server was started with `geethdb serve --record-reads`. What somebody was not
  allowed to read always is.
- **Nobody can change it unnoticed who only has the folder.** In an [encrypted database](encryption.md), each line is
  encrypted and builds on the one before it. If lines were removed or changed, or if the end was cut off,
  `geethdb journal` says which are missing.
- **Wrong tokens** are counted and written down once a minute at most.
- **Each server has its own,** in the files `JOURNAL` and `JOURNAL.1` to `JOURNAL.7` in the folder of the database. The
  one that does the work writes the line, so with replicas that is mostly the primary. The oldest file goes
  when there are eight of 32 MB.
- **It is not proof against the owner,** who has the key and can use `geethdb` without a server, which writes nothing
  down. Somebody who can put back older copies of both the database folder and the folder of the keys can hide what came
  after them, unless [a witness, backups or replicas](encryption.md#an-older-copy-of-the-database) show it. For more
  than that, copy the journal to another computer regularly.
- After a power cut, the last moments can be missing, and that shows as a gap, too.

## With replicas, clusters and backups

- **All members** of a replica set know the same users and [devices](devices.md). They come with the data.
- **In a cluster,** the users of group 1 count for all groups. When a group joins, its own users end. A change
  reaches the other groups at once, or as soon as they can be reached again.
- **Backups** have the users in them. Restoring an old one brings back users that were removed since, and tokens that
  were replaced. The same goes for devices. Look at `geethdb users` and `geethdb devices` afterwards. `geethdb load`
  only takes the records.

## Limits

- Rights are for whole collections, not for single records or fields.
- A query that has begun goes on if the right is taken away meanwhile. The next one is refused.
- `geethdb load` is only for admins, because it does not look at the rules of a table. Sending measurements needs
  `write`.
- A member that is cut off from the others does not hear that somebody was removed. Until it is back in touch, it may
  still answer that user from its own copy.
