# Getting started

## Install

geethdb is one program for Windows, Linux and Mac, and needs nothing else. Take the file for your computer:

| System | Processor | Download |
|---|---|---|
| Windows 10 and 11 | 64 bit | [geethdb-windows-x64.zip](https://github.com/geethdb/docs/releases/latest/download/geethdb-windows-x64.zip) |
| Linux | Intel and AMD, 64 bit | [geethdb-linux-x64.tar.gz](https://github.com/geethdb/docs/releases/latest/download/geethdb-linux-x64.tar.gz) |
| Linux | ARM, 64 bit | [geethdb-linux-arm64.tar.gz](https://github.com/geethdb/docs/releases/latest/download/geethdb-linux-arm64.tar.gz) |
| Mac, from macOS 12 | Apple chip, from M1 | [geethdb-mac-arm64.tar.gz](https://github.com/geethdb/docs/releases/latest/download/geethdb-mac-arm64.tar.gz) |
| Mac, from macOS 12 | Intel chip | [geethdb-mac-x64.tar.gz](https://github.com/geethdb/docs/releases/latest/download/geethdb-mac-x64.tar.gz) |

On Windows, in PowerShell:

```
curl.exe -LO https://github.com/geethdb/docs/releases/latest/download/geethdb-windows-x64.zip
Expand-Archive geethdb-windows-x64.zip .
```

On Linux and Mac, with the name of your file:

```
curl -LO https://github.com/geethdb/docs/releases/latest/download/geethdb-linux-x64.tar.gz
tar -xzf geethdb-linux-x64.tar.gz
```

This makes a folder such as `geethdb-0.1.0` with the program in it. Put the folder where it can stay, and add it to your
`PATH`. Until then, type `.\geethdb.exe` on Windows and `./geethdb` elsewhere in that folder, instead of `geethdb`.

- **Windows does not know the publisher yet.** If it says that it protected your PC, choose *More info* and then *Run
  anyway*.
- **A Mac refuses files from the browser** if Apple does not know them. `xattr -d com.apple.quarantine geethdb` in the
  folder allows this one. Files that `curl` has loaded do not need it.
- **Linux** needs glibc 2.28 or later, which every common one has had since 2019. Alpine Linux does not have it.
- **To be sure of a file,** compare its SHA-256 with the one in
  [SHA256SUMS](https://github.com/geethdb/docs/releases/latest/download/SHA256SUMS). `Get-FileHash FILE` shows it on
  Windows, `sha256sum FILE` on Linux and `shasum -a 256 FILE` on a Mac.

**For a new version,** stop the server, put the new program in the place of the old one, and start it again. The database
stays where it is. Make a [backup](backups.md) first.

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

Use a folder on another drive, which has a name such as `/mnt/safe` on Linux and `/Volumes/safe` on a Mac. From then on, the server saves every change within a minute, and you can go back to any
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
