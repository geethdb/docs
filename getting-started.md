# Getting started

## Install

There is no installer yet, so you build geethdb from its source. You need [Git](https://git-scm.com) and
[Rust](https://rustup.rs), and on Windows the C++ build tools of Visual Studio, which the Rust installer offers.
[Node.js](https://nodejs.org) 24 or 26 is only for geeth navigator.

```
git clone https://github.com/geethdb/geethdb-mini.git
cd geethdb-mini
```

Build geeth navigator first, because it becomes a part of the program. Without this step, everything else works just the
same:

```
cd navigator
npm ci
npm run build
cd ..
```

Then build the program:

```
cargo build --release
```

It is one file: `target\release\geethdb.exe` on Windows, `target/release/geethdb` elsewhere. Put its folder on your
`PATH`, or type the whole path instead of `geethdb`.

## Make a database

```
geethdb init
```

This makes a database in the folder `geethdb-data`. It is encrypted, and the command shows its key. **Write the key
down.** This computer keeps it as well, so you do not have to type it, but if the computer is gone, nobody can read
the database without it. [Encryption and keys](encryption.md) tells more.

For another folder, put `--data FOLDER` in front of every command, or set the variable `GEETHDB_DATA`.

## Ask in SQL

Type one command after the other in the shell:

```
geethdb shell
```

```sql
CREATE TABLE users (id INT PRIMARY KEY, name TEXT, balance DECIMAL(10, 2));
INSERT INTO users VALUES (1, 'Ada', 4.20), (2, 'Bob', 10);
SELECT name, balance FROM users WHERE balance > 5;
```

Decimals are exact, down to the last digit.

## Ask for documents

The same shell takes queries in the style of MongoDB. Both kinds work on the same data:

```js
db.notes.insertMany([{_id: 1, text: 'Copy the data', tags: ['work']}, {_id: 2, text: 'Buy apples'}])
db.notes.find({tags: 'work'})
db.users.find({balance: {$gt: 5}})
```

Outside of the shell, put a query in quotes: `geethdb query "SELECT * FROM users"`. In PowerShell and bash, a `$` inside
of double quotes disappears, so use the shell for queries with operators such as `$gt`.

Data that you have already can come from a JSON or CSV file:

```
geethdb import people.csv --key mail
```

[Import and export](files.md) tells more.

## Open geeth navigator

```
geethdb serve
```

This shows an address. Open it in a browser to look through the records, change them, run queries and see what is slow.
While it runs, your programs can use the database, too, and so can all other `geethdb` commands.
`geethdb stop` ends it.

## Switch the backups on

```
geethdb backups to E:\safe
```

Use a folder on another drive. From then on, the server saves every change within a minute, and you can go back to any
moment. The backups have a key of their own, which you should write down, too. See [Backups](backups.md).

Before you rely on a drive, find out whether it keeps its word: [Testing a drive](drive-test.md).

Until geethdb has proven itself, keep a copy that does not need it, too: `geethdb export E:\plain`. These files are
not encrypted.

## Go on

- Let your programs in: [The server](server.md)
- Let other people in: [Users and their rights](users.md)
- Reach it from anywhere: [Connecting over the internet](devices.md)
- Survive the loss of a computer: [Replicas](replicas.md)

`geethdb help` shows every command.
