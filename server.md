# The server

A database can be open in one program at a time. The server is that program, and all others ask it:

```
geethdb serve
```

It shows two addresses. Open the first one in a browser to see geeth navigator. The second one,
`127.0.0.1:8401`, is for programs. While the server runs, all other `geethdb` commands for the same folder are
sent to it, so they work as before. `geethdb stop` ends it.

`--port` and `--navigator-port` change the ports, and 0 picks a free one.

`--files FOLDER` lets [jobs](jobs.md#files) of admins read the files in this folder. Without it, the server reads none.

## Who can use it

Without more words, the server only answers programs on the same computer.
[Other computers](#from-other-computers) can use it if you allow that.

**On the computer of the server,** the token in the second line of the file `SERVER` opens the database. The file
is in the folder of the database, and whoever can read it can do everything. This token does not work from other
computers. To get a new one, stop the server, delete the file and start it again. If the
key of the database has a [password](encryption.md#a-password-for-the-key), the second line is only the word `password`,
and programs on this computer need a user, too.

**Everybody else needs a user** with a name, rights and a token or a password of its own.
[Users and their rights](users.md) tells how to make one:

```
geethdb users add ada write shop.*
```

Web pages from elsewhere cannot use the server, even if they are open in a browser on the same computer.

## From other computers

```
geethdb serve --listen 0.0.0.0
```

This listens in every network the computer is in. With one address of the computer instead of `0.0.0.0`, it
listens only there. Windows may ask whether `geethdb` may be reached; without that, others cannot connect.
Everything that leaves the computer is encrypted with TLS 1.3, and connections that are not encrypted are
refused.

It then shows an address for browsers and one for programs. The one for programs looks like
`geethdb://TOKEN@HOST:8401/FINGERPRINT`, where the word `TOKEN` stands for the token of a user. `geethdb users add`
shows the whole line. The fingerprint tells the server from everyone who only claims to be it. The clients check it
before they send anything, even the token. This also works for `geethdb` itself:

```
geethdb --server geethdb://... query "SELECT * FROM shop.orders"
```

With the variable `GEETHDB_SERVER`, you need not repeat the address. `backup`, `backups` and `stop` only work on
the computer of the server.

In a browser, open the address of Navigator and sign in with a name and a password, or paste the line.

[Users with a password](users.md#sign-in-with-a-password) leave the token out and say who they are:

```
geethdb --server geethdb://HOST:8401/FINGERPRINT --as ada shell
```

**A browser warns** when it opens Navigator from another computer, because nobody it knows vouches for the
certificate. Look at the certificate in the warning, and go on only if its SHA-256 fingerprint is the one that
`geethdb serve` shows. A certificate that browsers trust makes the warning go away:

```
geethdb serve --listen 0.0.0.0 --name db.example.com --certificate db.crt --key db.key
```

Both files have the PEM form. `--name` is a name that others use for this computer.

The server also has an identity of its own, in the files `SERVER.crt` and `SERVER.key` in the folder of the database.
Programs and other servers know it by its fingerprint, whatever certificate browsers get. Keep `SERVER.key` secret. It
is encrypted if the [database](encryption.md) is. If someone has seen it, stop the server and delete both files. The
server then has a new fingerprint, so everyone needs a new line, and a member or a group has to join again.

To keep the database running when a computer fails, let several of them hold it: see [Replicas](replicas.md).

**On the open internet,** start the server with `--devices-only`. Then only computers that you have invited can connect,
and strangers do not get to talk to geethdb at all. `--allow` limits the addresses from which others may connect.
[Connecting over the internet](devices.md) tells how. Without them, strangers get nothing without a token, which has 256
random bits, but they do reach the part of the server that reads requests, and no expert from outside has looked
for holes in it yet.

## How servers talk to each other

The members of a replica set and the groups of a cluster have a protocol of their own over TCP, on the same port:

- **Encrypted with TLS 1.3**, with a key exchange that is made to withstand future quantum computers, too.
- **Both sides prove who they are** with their identity. Each server knows the fingerprints of the others, and
  answers nobody else. No password or token is sent.
- **A new server needs an invitation.** `geethdb members invite` and `geethdb cluster invite` make one. It works once,
  for an hour, and for the first server that uses it.
- **For whom a request is** goes along when one server passes it on. The other one looks up the rights itself.
- **A member is no longer trusted** as soon as it was removed.
- **Signs of life** come every second, so that a computer that is gone is noticed within seconds, while long work can
  take its time.

Binary frames carry [BSON](storage-format.md). They have a limit in size, and strangers have one of 64 KB and ten
seconds.

## Ways in for programs

| Way | For whom |
|---|---|
| the clients for [TypeScript](#from-typescript-or-javascript), [Python](#from-python) and [Rust](#from-rust) | most programs |
| [JSON over HTTP](api.md#json-over-http) | every other language, `curl`, and tools that call APIs |
| [WebSocket](api.md#sockets) | pages and programs that show changes as they happen |
| [BSON over HTTP](#for-clients-in-other-languages) | clients of your own that should be quick and exact |

[APIs, sockets and schemas](api.md) also explains addresses such as `gt://ada@db.example.com/shop`.

## From TypeScript or JavaScript

The file `clients/geethdb.ts` in the [download](getting-started.md#install) is all you need. It has no dependencies.
It runs in browsers and in Node; it is tested with version 26.

```ts
import { readFileSync } from 'node:fs';
import { Client, Decimal } from './geethdb.ts';

const [address, token] = readFileSync('geethdb-data/SERVER', 'utf8').split('\n');
const db = new Client(`http://${address}`, token.trim());

await db.query('INSERT INTO users (_id, name, balance) VALUES ($id, $name, $balance)', {
  id: 3,
  name: "Conan O'Brien",
  balance: new Decimal('4.20'),
});
const [found] = await db.query('SELECT name, balance FROM users WHERE balance > $least', { least: 4 });
if (found.kind === 'table') console.log(found.rows[0]);
```

Each statement in the text gives one answer. Its `kind` is `table`, `documents`, `value` or `done`. Errors are
of the class `GeethdbError`, with a `code` from the list below.

JavaScript has only one type of number, so some values come as a class: `Decimal`, `Time`, `Uuid` and, for
floats such as 5.0, `Float`. Whole numbers beyond 2^53 come as `bigint`. Nothing is rounded.

On another computer, `Client.open('geethdb://...')` takes the line that `geethdb users add` shows. This works
in Node. Browsers cannot check fingerprints, so there the server needs a certificate that they trust, and the
client is made with `new Client('https://db.example.com:8401', token)`. A page from another address than the
server's own still cannot use it.

People can sign in with a password. This counts at all servers in the line, for up to a week and until 12 hours have
passed without a request:

```ts
const db = await Client.signIn('geethdb://HOST:8401/FINGERPRINT', 'ada', password);
await db.query('SELECT 1');
await db.signOut();
```

If the user needs a [code](users.md#a-code-from-your-phone), the error has the `code` `code_needed`. Then ask for it and
sign in with `{ code }` as the last argument. Python takes `code=`, and Rust has `Client::sign_in_with`.

## From Python

The file `clients/geethdb.py` in the [download](getting-started.md#install) is all you need. It has no dependencies
and is for Python 3.10 and later. It is tested with 3.11.

```python
from decimal import Decimal
from geethdb import Client

db = Client.of_folder('geethdb-data')
db.query('INSERT INTO users (_id, name, balance) VALUES ($id, $name, $balance)',
         {'id': 4, 'name': 'Grace', 'balance': Decimal('4.20')})
[found] = db.query('SELECT name, balance FROM users WHERE balance > $least', {'least': 4})
for user in found.rows:
    print(user['name'], user['balance'])
```

Each statement in the text gives one `Answer` with a `kind`, which is `table`, `documents`, `value` or `done`.
Errors are of the class `GeethdbError`, with a `code` from the list below.

Decimal numbers are of Python's type `Decimal`. Times come as the class `Time`, because Python's `datetime` has
no nanoseconds; `.datetime()` makes one. A `datetime` with a time zone can be sent as it is. On another computer,
use `Client.open('geethdb://...')`, or
`Client.sign_in('geethdb://HOST:8401/FINGERPRINT', 'ada', password)` for
people with a password, and `db.sign_out()` at the end.

## From Rust

The crate `geethdb-client` does the same. It is not in the download yet:

```rust
use geethdb_client::Client;
use geethdb_types::Object;

let mut db = Client::new("127.0.0.1:8401", token);
let params = Object::new().with("least", 4);
let answers = db.query("SELECT name, balance FROM users WHERE balance > $least", &params)?;
```

A client is for one thread. Use one in each. On another computer, use `Client::open("geethdb://...")`, or
`Client::sign_in("geethdb://HOST:8401/FINGERPRINT", "ada", password)` for people with a password.

## Monitoring your programs

Your programs can send how long their work takes. Navigator then shows under Performance how often each kind of
work was done, how long it took, what failed and what was slowest, as numbers and over time.

```ts
import { Client, Monitor } from './geethdb.ts';

const monitor = new Monitor(db, 'web shop');
const orders = await monitor.time('load orders', () => loadOrders());
app.use(monitor.http); // Express: measures every request
```

```python
from geethdb import Client, Monitor

monitor = Monitor(Client.of_folder('geethdb-data'), 'web shop')
with monitor.time('load orders'):
    orders = load_orders()

@monitor.time('send mail')
def send_mail(): ...
```

```rust
let monitor = Monitor::new(client, "web shop");
let orders = monitor.time("load orders", || load_orders())?;
```

- **Names:** use the same name for the same kind of work, such as `load order` and not `load order 17`. A program
  can have 300 kinds of work in a minute. The others are added up as `(other work)`. `monitor.http` puts `:id` in
  the place of numbers and ids in addresses.
- **What is sent:** the names, the times, and for work that failed the message of the error. `monitor.http` also
  sends the path of each request, without what comes after the `?`. It is stored in the database, so nothing
  secret should be in it.
- **When:** every ten seconds and at the end, in the background. In Node, call `await monitor.close()` before
  the program ends. The time that counts is the one at which it arrives.
- **If the server is away,** the measurements of that time are left out, and the program goes on. If the server
  is killed, it loses those of the last ten seconds.
- **Kept** are sums for each minute, for one week, in the collection `_apm.apps`.

## Parameters

Put values into a query with `$name`, not by joining texts. Then a name such as `O'Brien` cannot break the
query, and nobody can slip in statements of their own. It works in SQL and in document queries, wherever a
value can stand, and also after `LIMIT` and `OFFSET`:

```
SELECT * FROM users WHERE city = $city LIMIT $n
db.users.find({city: $city}).limit($n)
```

## Transactions

Send all statements from `BEGIN` to `COMMIT` as one text, with parameters as usual. They happen together or not at
all, and there is one result for each of them:

```ts
await db.query(
  `BEGIN;
   UPDATE accounts SET balance = balance - $n WHERE id = $from;
   UPDATE accounts SET balance = balance + $n WHERE id = $to;
   COMMIT`,
  { n: 5, from: 1, to: 2 },
);
```

[Queries](queries.md#transactions) has the details.

## If the connection breaks

If there is no answer to a change, it may have been made or not. The clients say so, with the code `lost` in
TypeScript and Python and `Error::Lost` in Rust, and never send a change twice on their own. Look first, or write
changes so that doing them twice does no harm.

With [replicas](replicas.md), this can also happen when the primary fails in the middle of a change. The code is
then `lost` or `outcome_unknown`. If a client could not even reach the server, it says `unreachable`: nothing was
done. A client that knows several members tries the
next one before it says so, and also if a member is stopping or cut off from the others (status 503).

## For clients in other languages

The server speaks HTTP/1.1. Every request is a `POST` to `/v1/` and one of the names below, with the token in the header
`Authorization: Bearer …`. With `Content-Type: application/json`, bodies and answers are [JSON](api.md#json-over-http).
Otherwise they are BSON, with the types that
[How geethdb stores data](storage-format.md) lists. The file `clients/values.txt` in the download has sample documents
as bytes and as text to test with.

| Request | Fields | Answer |
|---|---|---|
| `query` | `text`, `params`, `limit` (rows for each statement), `read_only`, `database` (names without one belong to it), `here` (answer from this member's own copy) | several documents, see below |
| `edit` | `collection`, `old`, and `new` or `new_text` | `kind`: `done`, `gone`, or `changed` with the record as it is `now` |
| `sign-in` | `name`, `password`, and `code` if this user needs one. The only request without a token, with 4 KB at most | `token`, `name` and `until`. The token counts at every server of the replica set or cluster. Also `last`, when and from where it was before, `spare_left` after a spare code, and `must` if a `password` or a `code` has to be set up first |
| `sign-out` | | `kind`: `done`. The token from `sign-in` has ended |
| `account` | | the user's own: `name`, `password`, `code` (`on`, `needed`, `spare_left`), `signed_in`, a list with `id`, `begun`, `until`, `from` and `here`, and `must` |
| `account` | `what`: `password`, `old`, `new`, and `code` if one is on | `token`, a new one. All that was signed in with the old password has ended, also the token of this request |
| `account` | `what`: `code`, `password` | `secret`, `link` and `picture`, rows of `0` and `1`, for an app. It counts after `what`: `code on` with a `code`, which gives `spare`, a list |
| `account` | `what`: `code off` or `spare codes`, `password`, `code` | `kind`: `done`, or `spare` |
| `account` | `what`: `sign out`, `id`; or `sign out others` | `kind`: `done` |
| `status` | | `you` (`admin`, `root`, `password`, and for users `name` and `rights`), version, and the collections that you may read with their columns and indexes. Admins also get folder, shards, `encrypted` (whether the database is) and `backups`: `on`, `folder`, `keep_seconds`, `since`, `last`, `trouble`, `same_drive`, `encrypted` and `everywhere`. In a cluster also `group`, the one whose shards these are, `groups`, how many there are, and a `hint` if the numbers are not exact |
| `apm` | `seconds` | how long the work of the last seconds took, in nanoseconds |
| `measure` | `app`, and `work`, a list like `[['GET /orders', 1500000, false, 'more about it']]` with nanoseconds and whether it failed | `kind`: `done` |
| `apps` | `seconds` | `apps`: what each program that sent measurements did in the last seconds |
| `apps` | `seconds`, `app` | the same for one program: `work`, `slowest`, `failures`, and `line`, which has a point for every so many `minutes` |
| `command` | `words`, a list such as `['create', 'users']` | `out`, `note`, and `failed` if it did not work |
| `members` | | `members`, a list with `id`, `address`, `fingerprint`, `votes`, `primary`, `reachable` and `behind`; `answered_by`; `removed`; `trouble` if a copy failed; `link` for programs. The list is empty if there are no replicas |
| `members` | `what`: `primary` or `remove`, `id` | `kind`: `done`, `id` |
| `members`, `cluster` | `what`: `invite` | `kind`: `done`, `link`, the invitation |
| `cluster` | | `groups`, a list with `id`, `address`, `slots` (its part of 65,536), `home`, `leaving`, `records`, `bytes`, `clean` (nothing is left of what has moved away), `arriving`, `moving` and `trouble`; `id` of the group that was asked; `link` for programs. The list is empty if there is no cluster |
| `cluster` | `what`: `add`, `link`, an invitation | `kind`: `done`, `id` |
| `cluster` | `what`: `remove`, `id` | `kind`: `done`, `id` |
| `users` | | `users`, a list with `name`, `rights` such as `{'shop.*': 'write', '*': 'read'}`, `roles`, `tokens`, each with `made`, `valid` and `until`, `signed_in` (how many times), `limits` (`from`, `devices`, `until`), `last` (`at`, `from`), and `password`, `temporary`, `code`, `needs_code`, `disabled` and `root`, which are true or false. Also `roles`, a list with `name`, `rights` and how many `users`, and `codes`, who needs one |
| `users` | `what`: `add`, `grant`, `revoke`, `token`, `password`, `disable`, `enable`, `remove` or `root`; `name`; `level`, `collections`, `roles`, `days`, `keep`, `password`, `temporary`. `add` with a `password` makes no token, and with the `level` `none` gives no right | `kind`: `done`, `name`; for a new token also `token` and `link` |
| `users` | `what`: `limit`, `name`, and `from`, `devices` (lists) or `days`. An empty list or 0 takes the limit away | `kind`: `done`, `name` |
| `users` | `what`: `sign out` or `reset code`, `name`; `require code`, `name`, `needed`; or `codes`, `for`: `nobody`, `admins` or `all` | `kind`: `done` |
| `users` | `what`: `add role`, `grant role`, `revoke role` or `remove role`; `name`; `level`, `collections` | `kind`: `done`, `name` |
| `devices` | | `devices`, a list with `name`, `made`, and `until` for an invitation that nobody has used yet |
| `devices` | `what`: `add` or `remove`; `name` | `kind`: `done`, `name`; for a new one also `link`, the invitation |
| `backups` | `what`: `to`, `folder`, and if you like `keep_seconds`, `key` or `unencrypted`; or `what`: `off` | for all servers: `kind`: `done`, and the `key`. Only on the computer of the server |
| `jobs` | `id`, if you want only one | `jobs`, a list with `id`, `state` (`waiting`, `running`, `done`, `failed` or `cancelled`), `text`, `who`, `into`, `asked`, `began`, `ended`, `tries`, `result` or `trouble`. While it runs, also `stage` of `stages`, the `part` of that stage (from 0 to 1) that is done, and `saved` records |
| `jobs` | `what`: `start`, `text`, `params`, `database`; or `cancel`, `id` | `id` and its `state` |
| `load` | `collection` with `shard_parts`, `note` and `indexes`, or `collection` with `records`, a list of `{key: [...], doc: {...}}` | `added`, `same` and `other`: how many records were new, there already, or there with other content; `example`, a key of the last kind |
| `export` | | `collections`, those that you may read, each as `load` takes it, and with `kind` and `records` |
| `export` | `collection`, `format` (`json` or `csv`), `after`, `columns` for CSV if there is no table | `text`, `records`, and `next` if there are more: send it as `after` |
| `export` | `collection`, `what`: `fields`, `after` | `fields`, the names that these records have, `records` and `next` |
| `import` | `collection`, `format` (`json`, `csv`, or `bson` for documents that follow each other), `data` (a piece of the file as bytes), `end` (whether it is the last one), `state` from the answer before, `key` (a list of fields), `replace`; `floats` if JSON comes from a language in which 4.2 is a float | `used`: how many bytes of it are done, the next piece begins there; `state`; `added`, `same`, `replaced` and `other`; `example`, a key of the last kind; `failed` if something is wrong with the file |
| `witness` | `id`, `numbers`, `older` | what it knew before: `numbers`, `older`; `user`, and `witness`, the id of its own database |
| `witness` | `what`: `list`, or `invite` or `forget` with `name` | `databases`; `link`; `kind`: `done` |
| `schema` | `collections`, a list of names; `for`: `json`, `typescript` or `python` | `schemas`, or `text` for a programming language: see [Schemas](api.md#schemas) |
| `ping` | | `kind`: `done` |

A member of a replica set that is not the primary passes requests on, except for `ping`, queries with `here` and
commands about the member itself.

`members`, `cluster`, `users`, `devices`, `backups` and `load` are only for admins, `what`: `invite` or `add` for
`members` and `cluster` only for root and the owner, `apm` and `apps` for those who may
read everything, and `measure` for those who may write something. `witness` with `what` is for admins, and without it
for all users but the owner. `export` and `import` look at the rights for the collection. In `command`, others can use
`query`, `put`, `get`, `del`, `list`, `collections`, `create` and `drop`.

`edit` changes one record only if it still looks like `old`, so two people cannot undo each other's work by
accident. Without `old`, it adds a record. Without `new` and `new_text`, it deletes one. `new_text` is a record
as text, such as `{name: 'Ada'}`.

The answer to `query` is a row of BSON documents. For each statement, there is one that describes the result:

| `kind` | Other fields |
|---|---|
| `table` | `columns`, `rows` (how many follow), `more` (whether the limit cut some off), `nanos` (the time it took) |
| `documents` | `rows`, `more`, `nanos` |
| `value` | `value`, `nanos` |
| `done` | `text`, `nanos` |

After `table` and `documents` come the rows, each a document. The last document of the answer has the kind
`end`, or `error` with `code` and `message`. The statements before an error have been carried out, except in a
[transaction](queries.md#transactions). An answer
without such a last document is not complete.

If the whole request fails, the status is 400 or higher, and the answer is a single `error` document.

| Code | Meaning |
|---|---|
| `refused` | the request is wrong or not possible; the message says why |
| `unknown_server` | said by the clients: the server has shown a certificate that the address does not name; nothing was sent |
| `not_found`, `exists` | there is no such collection or index; there already is such a record, collection or index, or a [unique index](queries.md#unique-indexes) has the value |
| `unreachable` | a group of the cluster cannot be reached, and the request needs it; nothing was done |
| `busy` | others changed the same records again and again, or the cluster was changing; nothing was done, so try again |
| `no_access` | the token is missing, wrong or has ended, the name and the password do not fit together, or the owner's token came from another computer (status 401) |
| `code_needed` | the name and the password are right, but this user needs a code as well, or the one that came does not count (status 401) |
| `new_password_needed`, `code_setup_needed` | the user has to do this first, with the request `account` (status 403) |
| `not_allowed` | the user does not have the right for this; nothing was done |
| `in_use`, `io`, `damaged` | another program has the files, the drive failed, a file is damaged |
| `stopped` | a shard takes no more changes after an earlier failure of the drive |
| `outcome_unknown` | the drive or the primary failed at a moment when it is unclear whether the change is safe |
| `no_primary` | a replica set has no primary, because too few members run; nothing was done |
| `stopping` | the member that was asked is stopping; nothing was done |
| `bug` | geethdb has a mistake; the server goes on |

With `--listen`, the same port also takes TLS 1.3, and other computers have to use it. A client that knows the
fingerprint compares it with the SHA-256 of the server's certificate and has to do so before it sends anything.

Unused connections are closed after a minute. A client should not reuse one that was idle for 30 seconds,
because a request that crosses with the closing is lost.

With `--devices-only`, the server only goes on with TLS clients that offer the protocol `geethdb-device/1` and show the
certificate of a known device. After that, they speak the same HTTP as programs on the computer of the server do, with
a `Host` of their own computer. `geethdb connect` does all of this, so other clients need not care.

## Limits

- A request can have 64 MB, and all results of one request together 512 MB.
- There can be 256 connections at the same time, and 64 from other computers that have not shown a token yet, 16 of
  them from one address. A user can have 64, and requests with 256 MB in all at the same time. The owner can always
  get in.
- Each query may use a quarter of the memory that the server is allowed, so many large queries at the same
  moment need more memory than that.
- A query goes on if its client goes away.
