# Encryption and keys

Everything that geethdb writes is encrypted: the database on its drive, the [backups](backups.md), and every connection
to another computer. This page is about the database and its key.

## The key

`geethdb init` makes a key and shows it. **Write it down and keep it somewhere else.** Without it nobody can read
the database, not even you.

You do not need it every day. This computer keeps it for your user, **outside of the folder of the database**: in
`%LOCALAPPDATA%\geethdb\keys` on Windows and in `~/.local/share/geethdb/keys` elsewhere. On Windows, it is encrypted
once more, so that only your user on this computer can open it. So whoever copies the folder of the database, steals the
drive or finds an old one has nothing but noise.

| Command | |
|---|---|
| `geethdb key` | show the key |
| `geethdb key add KEY` | let this computer keep the key of a database that comes from elsewhere. `KEY` can be a file with it |
| `geethdb key forget` | keep it no more. It is shown a last time |

After `key forget`, the variable `GEETHDB_KEY` has to have the key, or name a file with it, for example on a USB
stick. Then the database only opens while the stick is there. The option `--keys FOLDER` in front of a command, or the
variable `GEETHDB_KEYS`, names another folder for the keys.

## A password for the key

Without a password, whoever can use your user on this computer can open the database, because the computer keeps the key
for that user. To change that, stop the server, and then:

```
geethdb key password
```

It asks for a new password of at least 12 characters. From then on, `geethdb serve` asks for it when it starts, and so
does every other command while no server runs. Nothing on the computer opens the database without it. **The password is
stored nowhere.** If you forget it, only the key helps, so make sure that you have written that down.

- **For a server that starts by itself,** the variable `GEETHDB_PASSWORD` can have the password. Whoever can see this
  variable can then open the database again, so set it from a place that others cannot read.
- **Programs on the same computer** cannot use the token in the file `SERVER` any more, because it is not there. They
  need that of a [user](users.md), like programs elsewhere.
- **A new password:** run the same command again. `geethdb key password --remove` goes back to one without it.
- If somebody could have copied the key before you set the password, `geethdb encrypt` makes a new key. The password
  stays.

Four words that have nothing to do with each other are easy to remember and hard to guess.

## An older copy of the database

Somebody who can write to the folder of the database could put an earlier copy in its place, for example to bring back a
user that you have removed. geethdb notices that, because it writes down how far the database was, next to the
key. It then refuses to open it and says why. The same goes for another database in this folder, and for one that is
suddenly not encrypted.

If you have put the copy there yourself:

```
geethdb trust
```

From then on, the database counts as it is now. If it was not you, restore a [backup](backups.md), and find out who can
write to the folder. To go back to an earlier moment on purpose, [restoring a backup](backups.md#undo-a-mistake) is the
better way, because it needs no `trust`.

Three others notice it, too, even if somebody has also changed what is next to the key:

- **[A witness](witness.md),** a geethdb server on another computer that remembers how far the database was.
- **[Backups](backups.md)** that have changes which the database does not have. `geethdb backups` then shows a warning.
- **[Replicas](replicas.md).** The primary knows what each member has confirmed. `geethdb members` then says that
  it has lost data.

## A database that is not encrypted yet

Databases from earlier versions are not encrypted and go on like that. Stop the server, and then:

```
geethdb encrypt
```

This makes an encrypted copy next to the old one, compares every file, puts it in the place of the old one and deletes
that. It needs the space of the database a second time. If it is interrupted, run it again. The same command gives a
database that is encrypted already a **new key**, for example if somebody has seen the old one.

A drive can keep traces of deleted files for a while. If that matters, use a new drive, or one that is encrypted as a
whole.

To make a database without encryption, use `geethdb init --unencrypted`.

## Replicas, clusters and backups

- **Each server has a key of its own.** A new member of a replica set makes one when it joins, and shows it. So write
  down one key for each server.
- **Backups have another key,** which `geethdb backups key` shows. Each of the two keys only opens its own part.
- **`geethdb backup FOLDER`,** the single copy, is encrypted with the key of the database, unless you name another one.

## How much it costs

Reading and writing go through the same steps either way, and processors have special instructions for this kind of
encryption. The [method](storage-format.md#encrypted-folders) is AES-256-GCM. It also notices every change that somebody
without the key makes to a file.

## Limits

- **While the server runs, programs of the same user can read everything,** also with a password, because they can look
  into its memory or replace the program. Encryption protects the files, not a computer that somebody else controls. If
  others use the computer, or if you do not trust every program on it, let the server run as
  [a user of its own](service.md).
- Names, sizes and times of the files can be seen. So can the address of the server and, without a password,
  the token of its owner in the file `SERVER`, which only works on the computer itself.
- How far the database was is written down every second. A copy from the last second or two goes unnoticed. So does
  any older copy if somebody can also change the folder of the keys, and there is no witness, no backup and no replica.
  Databases that are not encrypted are not checked.
- What geethdb has in memory is not encrypted, and Windows can write memory to the drive when it runs out of it.
