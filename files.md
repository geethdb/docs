# Import and export

geethdb writes your records to JSON and CSV files, and reads such files, also those of other programs. So you can move
data from MongoDB or a spreadsheet to geethdb, give it to other programs, and **keep a copy that you can read without
geethdb**.

## Write everything to files

```
geethdb export E:\plain
```

The folder has to be new or empty. Each collection gets a file of its own, such as `users.jsonl` with one record on each
line. The file `geethdb.json` says which columns and indexes they have, so that everything can be made again:

```
geethdb --data new init
geethdb --data new import E:\plain
```

| Option | |
|---|---|
| `--only users,shop.orders` | only these collections. `shop.*` stands for the whole database `shop` |
| `--format csv` | CSV for spreadsheets in place of JSON |

**The files are not encrypted.** Whoever can read the folder can read your data, so put it in a safe place, or delete it
when you do not need it any more. For a copy that is encrypted, use [backups](backups.md). They are also faster, and
save every change by themselves.

## Read a file

```
geethdb import people.json
geethdb import list.csv --into shop.customers --key mail
```

The records go to the collection with the name of the file, or to the one after `--into`. If there is none, geethdb
makes one without columns. To get a table, make it before with `CREATE TABLE`. Then every value has to fit its column.

| Option | |
|---|---|
| `--into NAME` | the collection |
| `--key FIELD,FIELD` | the fields that make up the key of a collection without columns. Otherwise it is `_id`, and a record without one gets a new one |
| `--replace` | a record in the file takes the place of one with the same key |
| `--format json` or `csv` | what is in the file, if its name does not end in `.csv` or `.tsv` and it is not JSON |

Without `--replace`, records that are there already stay as they are, and the command says how many in the file were
different. So you can run it again after it was interrupted: what is there already does no harm, except that records
without a key would come twice.

If something is wrong with the file, the command names the line. Everything before that is saved.

**To look into a file without importing it,** let a [job](jobs.md#files) read it:
`geethdb query "FROM FILES 'list.csv' | REDUCE count(*) AS n BY city"`.

**From a program,** [`load`](api.md#many-records-at-once) takes any number of records as quickly, without a file.

## In geeth navigator

A collection has the buttons **Export…** and **Import…** above its records. They do the same with one file, also on
another computer, and with the rights of whoever is signed in. Exporting needs the right to `read`, importing that to
`write`, and to make new collections `manage`.

## JSON

Use JSON to get every value back exactly as it was. geethdb reads one record after the other, on lines of their own or
not, and also a list in `[ ]`. What JSON does not have is written as in MongoDB:

| In the file | Value |
|---|---|
| `42`, `4.20` | whole number, exact decimal |
| `4.2e0` | float |
| `{"$date": "2026-12-27T10:00:00Z"}` | a moment |
| `{"$uuid": "…"}`, `{"$binary": {"base64": "…", "subType": "00"}}` | an id, bytes |
| `{"$vector": [0.5, 1.0]}` | a vector. The form of MongoDB, `$binary` with the type `09`, works as well |
| `{"$numberDecimal": "5"}`, `{"$numberDouble": "NaN"}` | a decimal or a float that would look like something else |

Files from `mongoexport` work as they are. An `ObjectId` becomes a text. In a program that reads the files, take care of
long numbers: many JSON readers round them.

## CSV

The first line has the names of the fields. The separator can be a comma, a semicolon or a tab; geethdb finds out which.
Files are in UTF-8.

- **A table** comes back as it was, because its columns say what each value is. Columns of the type `ANY` are the
  exception.
- **A collection without columns** loses something. Lists and objects become text, and so do moments and ids. When
  reading, `42` is a number and `"42"` in quotes a text.
- **Nothing between two separators** means that there is no value. `""` is an empty text.

If a spreadsheet shows strange letters, tell it that the file is in UTF-8 when you open it.

## Limits

- Changes that are made while an export runs may be in it or not. For one single moment of the whole database, stop the
  programs that write, or restore a [backup](backups.md) and export that.
- Caches, users, devices and measurements are not exported, only your collections.
- One record can have 60 MB in the file, or 128 MB if no server runs. That only matters for records of many megabytes
  that are full of control characters. CSV can have 1000 different fields if there are no columns.
- Importing a folder is for admins, because it makes tables and indexes. Its files can be imported one by one by others.
- The [journal](users.md) says who has imported something and into which collection, with one line for every
  piece of the file (1 to 8 MB), and never what was in it.
