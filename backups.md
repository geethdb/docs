# Backups

A server can save every change in a second place by itself, and you can go back to any moment: to the newest one after
a drive has broken, or to the one before a mistake.

## Switch them on

```
geethdb backups to E:\safe
```

This makes a complete copy of the database in `E:\safe`, reads it back and checks it. From then on, `geethdb serve` adds
every change within a minute. Use a folder on another drive, or on another computer. If both are on the same drive and
it breaks, both are gone. The folder cannot be inside of the database.

**The backups are encrypted, and the command shows the key.** Without it, nobody can read them, not even you. Write it
down and keep it somewhere else: neither on this computer nor with the backups. As long as the database is there,
`geethdb backups key` shows it again.

If a server is running, the command goes to it. This only works on the computer of the server.

| Command | What it does |
|---|---|
| `geethdb backups` | shows how they are doing: when everything was saved last, how far back they reach, and any trouble |
| `geethdb backups now` | saves what is new right away, for example before something risky |
| `geethdb backups to FOLDER --keep 30d` | keeps every moment of the last 30 days. Without `--keep`, it is 14 days, and at least one hour is needed |
| `geethdb backups to FOLDER --key KEY` | uses a key that you have already. A file with the key in it works, too |
| `geethdb backups to FOLDER --unencrypted` | lets everybody read them who can read the folder. This needs a new folder |
| `geethdb backups to FOLDER --everywhere` | switches them on for [all servers](#replicas-and-clusters) of a replica set or cluster |
| `geethdb backups key` | shows the key again |
| `geethdb backups off` | makes no more of them. Those that are there stay, and `backups to` with the same folder goes on with them |

Backups that were begun by an earlier version of geethdb are not encrypted, and go on like that. To change it, use a new
folder: `geethdb backups to E:\safe2`.

Without a server, nothing runs every minute. `geethdb backups now` then saves what is new.

geeth navigator has the page **Backups**: it switches them on and off, saves right away, shows the key and says how to
bring something back. It has to be open on the computer of the server for that. Its overview warns if the latest round
has failed. `geethdb serve` says so when it starts without any backups, or with backups on the drive of the database.

If the backups have changes that the database does not have, there is a warning as well, also from `backups now`:
somebody has put back an [older copy](encryption.md#an-older-copy-of-the-database) of the database, or its drive has
lost something. The server goes on and makes a new copy, and the older ones stay for the time to keep. After you have
looked at it, stop the server and use `geethdb trust` to end the warning.

What was there before somebody put back the older copy is not lost: `restore --at` with a moment before that brings it
back.

## Undo a mistake

Somebody has removed the table `orders`. `restore` needs the key: put it behind `--key` as here, or name a file that has
it, or set the variable `GEETHDB_BACKUP_KEY`. First look what can be brought back:

```
geethdb restore E:\safe --list --key KEY
```

This shows from when until when you can choose any moment, and which collections were removed, each with the last
moment that still has it. Make a second database from that moment, and take the table from there. The one in use can
go on meanwhile:

```
geethdb --data old restore E:\safe --at 2026-12-27T10:14:03.201337Z --key KEY
geethdb load old --only orders
```

`--only shop.*` takes the whole database `shop`. `load` adds the collections with their indexes and records. It never
replaces a record that is there. So if only some records were changed by mistake, compare first: `geethdb --data old
query "SELECT ..."` asks the older database.

A moment can be written in three ways:

- `2026-12-27T10:14:03.201337Z`, as `--list` shows it, or with an offset such as `+05:30` instead of the `Z`
- `'2026-12-27 10:14'`, in UTC
- `'10m ago'`, also with `s`, `h` and `d`

Every change up to that moment is in the new database, and none after it. A transaction is in it completely or not at
all.

## After a drive has broken

```
geethdb --data new restore E:\safe --key KEY
```

Without `--at`, you get the newest moment. At most the last minute before the failure is missing, as long as the
latest round has succeeded. `restore` never overwrites anything: the new folder has to be empty or not there yet. If
it is interrupted, remove the new folder and start again. An incomplete one cannot be opened by mistake.

The new database is another one, with an id of its own. It makes no backups until you switch them on, and it needs a
folder of its own for them. The [users](users.md) are those of that moment. Look at `geethdb users`, because someone
you have removed since may be back.

## Replicas and clusters

Replicas help when a computer fails. They do not help against a mistake, because it reaches all members within
moments. Use both. One command switches the backups on for all servers, whichever of them you ask:

```
geethdb backups to \\nas\safe --everywhere
```

Each server makes its own, in a folder such as `group-1` or `group-1-member-2` below this one, and all of them use
the same key. So if one server is gone for good, others go on. The path has to mean something on every server: a network
folder that all of them can reach, or a folder such as `E:\safe` that each of them has. Servers that join later take
part by themselves. `geethdb backups off --everywhere` ends it for all.

`geethdb backups` and the overview of Navigator show how the server that was asked is doing. Look at each of them now
and then.

To go back, name the folder, or all folders if each server has its own:

```
geethdb --data old restore \\nas\safe --at '2026-12-27 10:14' --key KEY
```

This makes **one database out of all groups**, as they were at the same moment. The groups agree on the time with every
message they send, so a change in several groups is in it completely or not at all. For each group, geethdb takes the
backups of the server that has them best. If records were moving from one group to another at that moment, it says so
and names the last moment before. Without `--at`, it chooses such a moment itself.

Then take single tables from it with `load`, or start again with it: `geethdb serve` for one server,
`geethdb serve --replicas` for a new replica set that the others [join](replicas.md) with empty folders, or
[add groups](cluster.md) to spread the records again.

The whole database has to fit on this one computer for that, and needs about twice its space for a while. If it does
not fit, restore the folders of the groups one by one with the same `--at`, and load them one after the other into a new
cluster:

```
geethdb --data old1 restore \\nas\safe\group-1 --at '2026-12-27 10:14' --key KEY
geethdb --data old2 restore \\nas\safe\group-2 --at '2026-12-27 10:14' --key KEY
geethdb load old1
geethdb load old2
```

`load` takes collections, indexes and records, but not the users, caches and measurements.

Without `--everywhere`, `geethdb backups to FOLDER` is only for the server that is asked. Then each needs a folder of
its own.

## A single copy

```
geethdb backup D:\backups\monday
geethdb --data restored restore D:\backups\monday
```

`backup` copies the whole database as it is now, for example to take it with you. The copy is an ordinary
database, so `geethdb --data D:\backups\monday status` works, too.

The copy of an encrypted database has the same [key](encryption.md) as the database, so this computer can open it, and
elsewhere it takes `--key KEY`. `backup FOLDER --key KEY` encrypts it with another key, and `--unencrypted` lets
everybody read it who has the folder. For a database that is not encrypted, `--encrypt` makes a key and shows it.

## How it works

- **Copies and changes.** The folder has a complete copy, and after it all changes in the order in which they happened.
  A new copy is made when half of the time to keep has passed, or when the changes have become larger than the copy. A
  copy is only removed when a newer one reaches back far enough. Plan for three to four times the space of the
  database, and more if a lot is changed.
- **Encryption** is AES-256-GCM. Each file has a key of its own that follows from yours, and every change to a file is
  noticed when it is read.
- **Everything is checked.** Copies are read back. After each round, a checksum of the whole database is written
  next to the changes, and `restore` has to arrive at the same one. Damage is reported, never passed over.
- **If the folder cannot be reached,** the database keeps working and the rounds are tried again every minute. The
  database keeps the changes for them, up to 1 GB per shard, or half of its size if that is more. If that is not
  enough, the next round makes a new copy. Nothing in the database is lost then, but you cannot go back to a moment in
  this gap. `restore` says so if you try.

[How geethdb stores data](storage-format.md#backups) describes the files.

## Limits

- Backups can only be read with geethdb. For a copy without it, there is [`geethdb export`](files.md).
- **The key is also in the folder of the database,** because the server needs it every minute. If the
  [database is encrypted](encryption.md), nobody can read it there. Otherwise, whoever has that folder can read the
  backups, too.
- Who can see the folder still sees the names, sizes and times of the files. Who can write to it can remove files. If
  the newest ones are missing, `restore` cannot tell that from a server that stopped then, so look at the moment that
  `--list` shows.
- If the drive breaks, changes since the latest round are lost. Three [replicas](replicas.md) close this gap.
- geethdb writes to folders. To have backups in another building, use a network folder there, or copy the
  whole folder with another program.
- It cannot go back in place. You always get a new database.
- This was tested in a simulator that stops at every step and damages files, and with real programs on one computer. It
  has not been through a power cut of a real computer or a drive that really broke. Try a restore of your own now and
  then, and [test the drive](drive-test.md).
