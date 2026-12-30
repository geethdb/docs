# How geethdb stores data

This describes file format 2: enough to write a program that reads the files, and the rules that keep data
safe when a computer stops at a bad moment. Read it before changing anything in `libs/store`.

## The idea

A database consists of **shards**. Each shard is complete in itself: it has its own state, log and files, and
runs the same loop that Redux does.

1. A write proposes changes. They become an **action**, which holds finished results (these bytes under this
   key), never the request that led to them.
2. The action is added to the **log** and the drive confirms it.
3. The **reducer**, a function without clock, random numbers or disk access, turns the old state and the
   action into the new state. Readers see it from then on, and the writer gets its answer.

The state is a set of sorted trees made of **pages**. From time to time a **checkpoint** writes the pages that
have changed to a new **data file**, so that older logs can be deleted. Pages are read when they are needed, so
the data can be larger than memory. The **manifest** says which files belong to the shard right now.

## Files

```
geethdb-data/
  LOCK                        held while a program has the database open
  ENCRYPTED                   only if it is encrypted, see "Encrypted folders"
  meta/                       shard 0: the catalog
    0000000001.data
    0000000002.log
    0000000003.manifest
  shard-0001/                 the data
  shard-0002/
```

Numbers in file names count up within a folder and are never used twice. Files only grow: what has been
written is never changed, and no file is ever renamed.

Fixed-size numbers are stored lowest byte first. A **varint** has seven bits per byte, lowest first; the high
bit says that another byte follows. Signed varints map 0, -1, 1, -2 to 0, 1, 2, 3. A **byte string** is its
length as a varint, then the bytes. Only the shortest form of a number is accepted. The checksums are XXH3.

### File header

The first 64 bytes of every file:

| Offset | Size | Content |
|---|---|---|
| 0 | 8 | `geethdb` and a line feed |
| 8 | 1 | kind: 1 log, 2 manifest, 3 checkpoint of format 1, 4 data, 5 common log, 6 part of a backup |
| 9 | 1 | format: 2 |
| 10 | 1 | 1 if this log was copied from an older one after a crash |
| 11 | 1 | 0 |
| 12 | 4 | shard |
| 16 | 8 | number of the file |
| 24 | 8 | log: its first action. Checkpoint of format 1: the last action it contains. Otherwise 0 |
| 32 | 8 | salt, a random number |
| 40 | 16 | id of the database, a random number |
| 56 | 8 | XXH3-64 of the 56 bytes before |

The database and shard numbers reveal a file that was copied into the wrong folder. The manifest repeats the
salt of each file it names, so a file that was swapped for another version of itself is noticed too.

### Frames

After the header come frames, one right after the other:

| Offset | Size | Content |
|---|---|---|
| 0 | 8 | checksum: XXH3-64 of the rest of the frame, with the seed *salt xor position of the frame in the file* |
| 8 | 4 | stored length of the content |
| 12 | 4 | length of the content before compression, at most 256 MiB |
| 16 | 1 | kind, never 0; its meaning depends on the file |
| 17 | 1 | 0 not compressed, 1 LZ4 (block format) |
| 18 | 6 | the first 6 bytes of a checksum of this table: XXH3-64 of bytes 8 to 17 and 24 to 47, with the inverted seed. It makes looking for frames in a damaged file quick |
| 24 | 8 | sequence number |
| 32 | 8 | term: which primary wrote it. Only used in the common log, otherwise 0 |
| 40 | 8 | saved: up to here, the file was safely on the drive before this frame was written |
| 48 | | content |

Because salt and position are part of the checksum, bytes that a user stored on purpose, or that are left over
from a deleted file, cannot pass for a frame.

Content of 200 bytes or more is compressed if that saves at least about 6%. The result is unpacked and
compared before it is written.

**What a bad frame means.** If a power cut interrupts a write, the end of a log is garbage, and that is fine:
nobody was told that it had been saved. The same garbage in a part that *was* confirmed means that the drive
lost data. The field `saved` tells the two apart. If any intact frame after the bad one says that the file was
saved beyond the start of the bad one, the file is damaged and geethdb refuses to open it. Otherwise the end is
dropped. The manifest says for each log how much was saved at the time, which is checked in the same way.

One case cannot be told apart: damage to the very last batch of writes, if the database was not closed
properly afterwards. After a proper close the manifest holds the exact end of the log, so that is noticed as
well.

### Log

Every frame has kind 1 and holds one action. Its sequence number is the number of the action; they count up by
one, without gaps, across all logs of the shard. The content is:

- the time as a signed varint, in microseconds since 1970, always later than that of any action before it, in all
  shards;
- the number of changes as a varint, then the changes.

| Tag | Change | Followed by |
|---|---|---|
| 1 | open a collection | collection (varint), number of key parts that decide the shard (1 byte; 0 means the whole key) |
| 2 | drop a collection | collection |
| 3 | put a record | collection, key (byte string), document (byte string) |
| 4 | put a record whose key needs its original form | collection, key, original key (byte string), document |
| 5 | delete a record | collection, key |
| 6 | keep only these slots | first and last slot (varints) |
| 7 | build an index and keep it up to date | collection, index (varints), definition |
| 8 | drop an index | collection, index |

The **definition** of an index is the number of its parts, then for each part: 0, or one more than the number
of the key part to start from; the number of names in its path; the names (byte strings). For a unique index,
the number of parts has 2^32 added, and the name of the index (byte string) comes at the end. For an index of words,
2^33 is added and nothing comes after the parts. For an index of vectors, 2^34 is added, and after the parts come the
name of the measure (byte string), the number of cells (varint), and the center of each as a byte string of 32-bit
floats.

A record's **version** is the number of the action that wrote it.

### Data file

A data file is written once, from front to back. Its frames are numbered from 0 and hold pages, children
before their parents. The last frame is the root of the checkpoint.

| Kind | Frame | Content |
|---|---|---|
| 1 | leaf page | collection, index (varints; 0 for the records themselves), then the entries, sorted by key |
| 2 | branch page | collection, index, then for each child its lowest key (byte string) and its place |
| 3 | root | see below |

A **place** is the number of the data file, the position of the frame in it, and the frame's length (varints).
A page has at most 128 entries and about 16 KiB, unless a single entry is larger. The first child of a branch
also takes keys below its lowest one.

An entry of the records is the key (byte string), 2 for a plain record or 3 for one with an original key, the
version (varint), the original key if there is one, and the document (byte strings).

An entry of an index has as its key the encoded values of the parts, cut off after 1,024 bytes, followed by
the key of the record. Its content is the length of the first piece (varint). There is an entry for each value
that the path leads to: an array counts as a whole and with each of its elements, and a missing field as null.
With several parts there is one for each combination.

An index of words has an entry for each different word of a record, with the word as its value. An index of vectors has
one for each record with a vector, with the number of its cell as its value; 65,535 stands for vectors of another
length than the centers. In both, the length has 2^32 added, and a byte string follows. For a word, it holds how often
the record has it and how many words the record has altogether (varints). For a vector, it holds the lowest number,
the size of a step and the vector multiplied with itself (32-bit floats), and then for each number of the vector how
many steps it is above the lowest (1 byte).

If the definition of an index of vectors has `precise: true`, there is a fourth 32-bit float before these bytes: how
far the vector that they stand for is from the real one, rounded up. Searches need it to be sure that they miss nothing.
Indexes from before December 2026 do not have it. `geethdb serve` and `geethdb shell` make them again by themselves.

The root holds:

- number, term and time of the last action it contains, first and last slot (varints, the time signed), and
  the 16-byte digest;
- for each collection its number (varint), the number of key parts that decide the shard (1 byte), the tree of
  its records, and the number of indexes; then for each index its number, its definition, how many records have
  more than one entry, or for words how many there are altogether (varint), and its tree.

A tree is the number of entries, their size in bytes (varints) and the sum of their checksums (16 bytes). If it
is not empty, the place of its topmost page follows, then the number of data files it uses, and for each the
number of the file and how many bytes of it are in use (varints).

A checkpoint leaves unchanged pages where they are, so a shard usually has several data files. When less than
half of a file is still in use, or there are more than 64 files, the next checkpoint writes the remaining pages
again, and the old file can go.

The **digest** covers the whole state. It is compared after writing a checkpoint and after reading its
root. `geethdb verify` reads every page and calculates it anew. Every record has a checksum:

```
seed   = XXH3-64(key, seed = version)
seed   = XXH3-64(original key, seed = NOT seed)     only if there is an original key
record = XXH3-128(document, seed = seed)
```

The checksums of a collection's records are added up, modulo 2^128. The sum does not depend on their order and
can be kept up to date with every write. The digest is the XXH3-128 of:

- number, term and time of the last action (8 bytes each), first and last slot (2 bytes each);
- for each collection its number (4), the number of key parts that decide the shard (1), the number of records
  (8) and the sum (16);
- after each collection, for each of its indexes the number (4), the definition, the number of entries (8) and
  the sum of the entries' checksums (16). That of an entry is the XXH3-128 of its key plus its content.

### Manifest

A frame of kind 1 holds a complete list as a BSON document. The last good one counts. Frames are numbered from
0.

```
{checkpoint: {number, salt, seq, bytes, root, root_len},
 data: [{number, salt, bytes}],
 logs: [{number, salt, first, saved, end, last}]}
```

`data` names every data file that is needed. The checkpoint's `number` is the one that holds its root, `root`
and
`root_len` say where in it, and `seq` is the last action it contains. `bytes` is the size of a file. For a
log, `first` is its first action and
`saved` how much of it was on the drive when the manifest was written. A log that is no longer written has an
`end` (its size in bytes) and a `last` action. If the last log has them, the shard was closed properly. Each
`salt` is binary data of 8 bytes.

A frame of kind 2 holds the number of the manifest file that replaced this one, in 8 bytes.

## Records

### Documents

A document is a [BSON](https://bsonspec.org) object, everywhere: in memory, in the log and in data files.

| Value | BSON type |
|---|---|
| null, true/false, text, array, object | the same |
| whole number | 32 bits if it fits, otherwise 64 bits |
| floating-point number | double, with all its bits |
| decimal number up to 34 digits | decimal128, with its zeros at the end |
| decimal number of 35 to 39 digits | binary, type 129: number of digits after the point (1 byte), all digits as a 128-bit integer |
| time in whole milliseconds, no offset | UTC datetime |
| any other time | binary, type 128: seconds since 1970 (8 bytes), nanoseconds (4), and if there is one the offset in minutes (2) |
| bytes, UUID | binary, types 0 and 4 |
| vector | binary, type 9, 32-bit floats |

BSON leaves the binary types 128 and up to applications. All others can be read by any BSON tool.

Two equal documents always have the same bytes, and geethdb refuses to read any other form. Field names cannot
contain a zero character, and nothing can be nested more than 100 levels deep.

*Why BSON:* one field can be read without decoding the document, because every value says how long it is, and
other tools can read it. The price is size, because every field name and length is written out: small
documents take 30 to 50% more memory than in a denser format that was tried first. Checkpoints compress well,
since the names repeat.

### Keys

BSON does not sort, so keys have a form of their own. Comparing two encoded keys byte by byte gives the same
answer as comparing their values, part by part. This is also the sort order of geethdb:

| First byte | Value | Followed by |
|---|---|---|
| `05` | null | |
| `10` to `15` | NaN, -infinity, negative number, zero, positive number, infinity | numbers: see below |
| `20` | text | UTF-8 bytes; `00` is written as `00 FF`; ends with `00 01` |
| `28` | object | `01`, name (like text, but without `20`) and value for each field, then `00` |
| `30` | array | `01` and the value for each item, then `00` |
| `38` | vector | length (4 bytes, highest first), then 4 bytes for each float, highest first: 0 for NaN, otherwise its bits (those of 0 for -0) with the sign bit set if it was clear, or with all bits inverted if it was set |
| `40` | bytes | like text |
| `48` | UUID | 16 bytes |
| `50`, `51` | false, true | |
| `58` | time | seconds (8 bytes, highest first, sign bit flipped), nanoseconds (4 bytes, highest first) |

A number is stored as 0.*d1d2d3...* times ten to the *e*, with no zeros at either end: *e* plus 32,768 in two
bytes, highest first, then two digits per byte, plus one, and a `00` at the end. A last single digit is
followed by a zero digit. All these bytes are inverted for negative numbers.

Without an original form (see below), such a number is read as the plainest type that holds it exactly: a whole
number of 64 bits, else a decimal (at most 38 digits after the point, all digits in 128 bits), else a float.

Numbers of equal amount have equal keys: `1`, `1.0` and `1.00` are the same record. If a key would not come
back from these bytes exactly as it was written, its original form is stored next to it as the BSON document
`{key: [...]}`.

### Slots

The highest 16 bits of the XXH3-64 of a key (hash >> 48) are its **slot**, from 0 to 65,535. If the collection
says that only
the first *n* parts of a key decide, only their bytes are hashed. Each shard is responsible for a run of
neighbouring slots. Splitting a shard cuts its run in half.

## The catalog

Shard 0, in the folder `meta`, holds these collections. Their records are ordinary ones. A collection without a
database in its name belongs to `main`; `_apm` holds measurements of geethdb and of other programs, and `_jobs` the jobs in the background.

| Number | Key | Document |
|---|---|---|
| 1 | database, collection | `{id, shard_parts}`, and `note` if a query language described the collection, such as the columns of a table; `indexes: [{id, name, parts: [{path, key_part}]}]` if there are any, with `unique: true` for unique ones, `words: true` for words, and `measure` and `centers` for vectors |
| 2 | shard | `{first, last, ready}`: its slots, and whether it is complete; `since` for one that came from a split: its records were moved there with the action of this number, and its log says what happened afterwards |
| 3 | collection id | `{}`: this collection is being removed |
| 4 | `"collection"`, `"shard"` or `"index"` | `{last}`: the last number given out |
| 4 | `"cluster"` | what a group of a cluster knows: `id`, its own number; `map` with `version`, `groups` and which slots each of them owns; `schema` and `origins`, the state of the collections of group 1 that it goes by; `clean`, whether it holds nothing that belongs to others; `next_group`; and while records move `frozen`, `ticket`, `incoming` and `moving` |

## Changes in several shards

Each shard can have three collections of its own. All but one of the shards *prepare*: they save what is to be done
and lock the records. Then the last one saves its changes together with the decision, and from that moment on
everything counts. The others carry it out and remove their notes. The groups of a cluster do the same.

| Number | Key | Document |
|---|---|---|
| 4,294,967,295 | id of the transaction | `{group, at, changes, locks}`: changes that wait for a decision of that group |
| 4,294,967,294 | record or unique value | `{id}`: nobody else may touch it until then |
| 4,294,967,293 | id of the transaction | `{done, at, groups}`: how it ended, and which other groups took part |

## Replicas

A member of a replica set has one more folder, `replica`, with the **common log**: the actions of all shards in one
order, the same for all members. [Replicas](replicas.md) describes what they do together. A member that has copied
the data from another one keeps it in a folder named `copy-` and a number, inside of its own.

```
geethdb-data/
  replica/
    LOCK                      held while the member runs
    0000000001.replica
  copy-2938475/               a database as described above
```

The files of the common log follow each other. Their frames have these kinds; the sequence number is that of an
entry, and the term counts elections:

| Kind | Frame | Content |
|---|---|---|
| 1 | start of a file | varints: the file this one is a copy of, or 0; number and end of the file before; term and member of the last vote; entry and term of the base; then what the base is about (byte string) |
| 2 | entry | what kind of entry it is (1 byte), then its content |
| 3 | cut | nothing; all entries after this number are no longer in the log |
| 4 | vote | nothing; the term is that of the vote, and the sequence number the member that got it |
| 5 | base | 1 if the log starts anew after it, otherwise 0; then what it is about |
| 6 | next | nothing; another file follows |

The **base** says up to which entry the data contains the log. What it is about: the id of the replica set (16
bytes), the number of this member (varint), the folder of its data (byte string; empty for the folder itself), and
the members at that moment.

| Kind of entry | Content |
|---|---|
| 1 | nothing. A new primary starts with one |
| 2 | the members: the number for the next new one, how many there are, and for each its number (varints), 1 if it votes or 0, its address and its fingerprint (byte strings) |
| 3 | actions of one shard: its number (varint), a checksum of its state before them (16 bytes as a byte string, or an empty one), the number of the first action, how many there are (varints), and each action as in the log of a shard (byte strings) |

The checksum of the state reveals members whose data is not the same, which should never happen.

## Backups

`geethdb backups to FOLDER` fills a folder like this:

```
E:\safe\
  BACKUPS                     a number that says whose backups these are
  copy-0001/
    data/                     a database as described above, as it was at one moment
    0000000001.part           the actions of all shards since then
    0000000002.part
  copy-0002/                  a newer copy, and so on
```

A copy with a file `GONE` is being removed and does not count, and neither does one without a complete part. The frames
of a **part** have these kinds:

| Kind | Frame | Content |
|---|---|---|
| 1 | start | a place (see below), and with it `copied_at`, `bytes`: when the copy was made and how large it is; and from the second part on `part`, `end`: which part comes before and how far it counts. With `instead_of`, `ends`, this part takes the place of another one, whose number that is, as soon as it has as many ends of rounds |
| 2 | action | an action as in the log of a shard. The sequence number is its number in that shard, and the term is the shard |
| 3 | end of a round | a place, and `dropped: [{at, name}]` if collections were removed in this round |

A **place** is `{at, last, shards: [{shard, seq, digest}]}`: every action up to the time `at` is included, the newest
one is from `last`, and this is how far each shard has come and the digest of its state there. The actions of all
shards are in the order of their times. Only what is followed by the end of a round counts.

To go back to a moment, geethdb copies the newest `data` that is not later, applies the actions up to that moment,
and compares the digests at the end of each round that it passes. For transactions of several groups that had not
ended, it looks up to ten minutes ahead for the decision, also in the parts of the next copy. A new database that is
not complete has a file `RESTORING` and cannot be opened.

The times make this possible. Within a database, each action gets a later time than all actions before it, in whatever
shard. The groups of a cluster send their time with every message, and whoever receives one goes on from there if
it is later than its own. So what depends on something else always has the later time.

The database has a file `BACKUPS`, too, with `{folder, keep_seconds, owner, on, encrypted, key}`, and `everywhere` if
they were switched on for all servers. That setting is stored with the users.

The folder can be [encrypted](#encrypted-folders).

## Encrypted folders

The folder of a database or of its backups can be encrypted. It then has a file `ENCRYPTED` with two lines for people,
and then twice the same line that shows whether a key is the right one. All other files look like this, and have what
is described above inside:

```
head    "geethenc" (8), salt (32)
piece   mark (8), position (8), length (4), nonce (12), the encrypted bytes, tag (16)
```

Each file has a key of its own, made with HKDF-SHA256 from the main key, the salt and the name of the file. The pieces
are encrypted with AES-256-GCM, which also protects their mark, position and length. The mark follows from the key of
the file, and helps to find the next piece after a damaged one.

These files in the folder of an encrypted database are different:

| File | |
|---|---|
| `LOCK`, `SERVER`, `SERVER.known`, `SERVER.crt`, `SERVER-pages.crt` | not encrypted. `SERVER` has the address and the token that programs on the same computer read, or the word `password` in place of the token |
| `SERVER.key`, `SERVER-pages.key`, `BACKUPS`, `WITNESS` | encrypted as a whole. One that is not encrypted is refused |
| `JOURNAL`, `JOURNAL.1` to `JOURNAL.7` | encrypted line by line, see below |

A line of the **journal** begins with `line` (4 bytes) and the length of the rest (4). Then come its number (8), the
last 16 bytes of the line before it, and the encrypted text, whose encryption also covers the number and those 16 bytes.
The number and the end of the last line are also in the file `<salt>.journal` in the folder of the keys, encrypted. In a
database that is not encrypted, the journal is plain text with one document in each line.

The **keys** are in a folder of the user and never in that of the database, each in a file `<salt>.key`. The salt is
that in the file `ENCRYPTED`. The first line of the file tells people what it is for, and the second one has the key:
after `windows:`, encrypted by Windows for this user, or after `plain:`, as it is. The files `<server>.device` are for
[`geethdb connect`](devices.md) and look the same.

With a [password](encryption.md#a-password-for-the-key), what is kept is this text instead of the key:

```
password ROUNDS SALT SEALED
```

`ROUNDS` is how often PBKDF2-HMAC-SHA512 goes around, `SALT` has 16 bytes and `SEALED` is the key as a note, both in
hexadecimal. The password gives the key for the note. A **note** is something small that is encrypted at once:
`geethnot` (8), a salt (32), the encrypted bytes and the tag (16). Its key comes from HKDF-SHA256 with the salt and the
name of the note, and is used once.

More files are in the same folder. No number in them gets smaller later on, except with `geethdb trust`:

| File | |
|---|---|
| `<salt>.mark` | a note with one line for each number: `database-ID 1`, `shard-N` with the latest action, and for members `term` and `confirmed`. Or `replaced 1`, once the database has another key |
| `PROTECTED-BY-FOLDER` | keys in this folder are stored as they are, because only one user can open it. `geethdb service` makes it |
| `place-<hash>.mark` | the salt of the database that belongs to a folder. The hash is that of its path |

A database with a [witness](witness.md) also has the line `witness 1`, so that a file `WITNESS` that was removed is
missed. That file has the lines `id`, `name` and `link`, or only `off`. The witness itself keeps the numbers in the
collection `_witness.databases`, with `[user, id]` as the key.

The marks only have what is certain to be on the drive, so a power cut never looks like an older copy.

## Rules that keep data safe

Each of these exists because leaving it out loses data in some crash. Most of them have a planted fault in
`libs/store/src/sabotage.rs` that switches them off, to prove that the tests would notice.

**Writing**

1. Nobody hears about a change before the drive has confirmed it. This is true for the writer, for all readers,
   and for refusals: "this name is taken" also waits until the record it rests on is saved.
2. If the drive reports an error while saving, the shard stops accepting writes for good. It does not try
   again, because after a failed flush the operating system may have thrown away the data and report success the
   next time. Reopening the database reads what is really there.
3. A file counts from the moment a saved manifest names it, and is deleted only when a saved manifest no longer
   does and no reader needs it any more. Before a manifest names a file, the file and its folder have been
   flushed.
4. A checkpoint that cannot be written, for example because the disk is full, harms nothing. The logs stay.

**Opening**

5. The manifest with the highest number that holds a complete list counts. A newer one without a list was never
   finished, unless the older one says that it was replaced: then the newer one is damaged.
6. If the shard was not closed properly, the last log is copied to a new file and a new manifest is started.
   The old files can end in data that exists only in the operating system's memory. It can be read now, and
   would be gone after a power cut, although by then someone has seen it.
7. The same happens if there are files that the manifest does not name. They are signs of an interruption, so
   the manifest itself may not be on the drive yet. Leftover files are deleted only after that.
8. The first change after opening starts a new manifest file, for the same reason.
9. A new shard is left as "not closed", so the first program that opens it saves everything again.
10. A log that no manifest names, but that holds actions, means that the manifest lost an entry. That is
    damage. Copies are exempt: they are filled before a manifest names them.

**Catalog and shards**

11. *Creating a collection:* catalog first, then the shards. *Dropping one:* the catalog notes it as being
    removed, then the shards drop it, then the note goes. Opening the database completes whatever is unfinished.
12. *Splitting:* the catalog announces the new shard; the old one holds back its writers; the new one is filled
    and saved; one action in the catalog makes both official; only then does the old shard let go of its half.
    An unfinished new shard is deleted at the next opening.
13. If it is unclear whether a split became official, the old shard stops accepting writes, because they might
    belong to the new one.

**Indexes and backups**

14. *Creating an index:* the shards build it first, then the catalog names it. *Dropping one:* the catalog
    first, then the shards. Queries only use an index that the catalog names. Opening the database drops what
    the catalog does not name and builds what is missing.
15. Indexes change in the same action as their records, inside the reducer. They can never be ahead or behind.
    Unique indexes are checked before an action is written, against the state it would lead to. What is in a log
    has passed that check, so it is not repeated when the log is read.
16. A copy is a new database with an id of its own. It reports success only after all of it was read back and
    compared.
17. A log stays until the backups have confirmed that they have it on their drive, or until too much has piled up.
    Then the next round notices that a number is missing and makes a new copy. It never goes on across a gap. The
    first round after a start also looks whether the newest action it has is still in the log, and whether all new
    ones are later than the last round. If not, somebody has put back an older copy of the database, and what came
    after that is another history, which needs a copy of its own. That is why the log with that action stays, too.
18. A round holds back all writers for a moment to learn how far each shard has come, so that "everything up to `at`"
    is exact. A copy is removed only when a newer one is complete and reaches back far enough.
    `restore --at` takes the newest copy that begins before the moment. But if an earlier one had seen the database
    later than a change of that copy and without it, the two have different histories, and up to the moment at which
    the newer copy was made, the earlier one counts.

**Replicas**

19. A change counts once a majority of the members that vote have it in their common log, on their drives. The
    primary does not apply or show it before that.
20. A member saves its vote before it sends it. It votes only for a member whose common log has everything that its
    own has.
21. A new primary shows nothing until an entry of its own term is confirmed. Only then does it know which of the
    older ones are.
22. A read on the primary is answered only after a majority has confirmed, since the read came in, that it still is
    the primary. A primary that was cut off cannot give old answers.
23. The shards of a member do not wait for the drive, because everything is in the common log. The base moves on
    only after they have saved what comes before it, and only then are entries removed.
24. Members change one vote at a time, so that any two majorities have a member in common.

## Format 1

Format 1 had no data files and no indexes. A checkpoint was a file of kind 3 with every record in it, and the
manifest had no `data` and no `root`. geethdb still opens such a database, writes a checkpoint in format 2 and
then removes the old files. After that, an older geethdb refuses the database. `libs/store/src/format1.rs`
describes the old checkpoint.

## Changing the format

Numbers and tags in this document are never given a new meaning. A change that an older geethdb would
misunderstand raises the format number in the file header, and an older geethdb then refuses the file.
