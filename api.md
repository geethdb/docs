# APIs, sockets and schemas

Every program can talk to geethdb: with one address, over plain HTTP and JSON, over a WebSocket that tells it when
something has changed, and with a schema that other tools understand. For TypeScript, Python and Rust there are
[clients](server.md#from-typescript-or-javascript) that do all of this for you.

## The address

```
gt://USER:PASSWORD@HOST:PORT/DATABASE?fingerprint=HEX
```

```
geethdb connect gt://ada@db.example.com/shop
geethdb connect gt://ada@db.example.com/shop query "SELECT count(*) FROM orders"
```

The first line asks for the password and opens the shell. The second one runs a single command there.

| Part | |
|---|---|
| `USER:PASSWORD@` | a [user with a password](users.md). A token can take the place of both: `gt://TOKEN@HOST` |
| `HOST:PORT` | the port is 8401 if you say nothing. Several members of a replica set have commas in between |
| `/DATABASE` | names without a database belong to this one: `orders` then means `shop.orders` |
| `?fingerprint=` | the certificate that the server has to show. With several servers, one for each, or one for all |

- Write special characters in a name or a password as in other addresses, such as `%40` for `@`.
- **A password in an address can be seen** in the list of running programs and in the history of your terminal. Without
  it, `geethdb connect` asks, and programs should take the address from a place that only they can read.
- **Another computer has to prove who it is.** `geethdb connect` shows the fingerprint of a server that it does not know,
  asks once whether it is the right one, and remembers it. Programs need it in the address. Without it, they get the
  error `unknown_server` with the fingerprint that was found, and nothing has been sent, neither a name nor a password.
- The server has to [listen for other computers](server.md) first, or let in [invited ones](devices.md).
- In the shell, `use shop` changes the database, and `use main` goes back to the usual one.

## From your program

```ts
import { Client } from './geethdb.ts';

interface Order { id: number; city: string; total: number }

const db = await Client.connect(process.env.DATABASE!); // gt://ada:...@db.example.com/shop?fingerprint=...
const orders = db.collection<Order>('orders');

await orders.insertOne({ id: 1, city: 'Oslo', total: 5 });
const last = await orders.find({ city: 'Oslo' }, { sort: { id: -1 }, limit: 10 });
const stop = await orders.watch({ city: 'Oslo' }, (now) => console.log(now.length));
```

```python
import os
from geethdb import Client

db = Client.connect(os.environ['DATABASE'])
orders = db.collection('orders')

orders.insert_one({'id': 2, 'city': 'Oslo', 'total': 7})
last = orders.find({'city': 'Oslo'}, sort={'id': -1}, limit=10)
for now in orders.watch({'city': 'Oslo'}):
    print(len(now))
```

| TypeScript | Python |
|---|---|
| `find(filter, {sort, skip, limit, fields})`, `findOne`, `count`, `aggregate` | `find(where, sort=, skip=, limit=, fields=)`, `find_one`, `count`, `aggregate` |
| `insertOne`, `insertMany`, `updateOne`, `updateMany`, `replaceOne`, `deleteOne`, `deleteMany` | `insert_one`, `insert_many`, `update_one`, `update_many`, `replace_one`, `delete_one`, `delete_many` |
| `watch(filter, listener)` gives a function that ends it | `watch(where)` is a loop that waits for changes |

| `load(records, {key, replace})` for [very many](#many-records-at-once) | `load(records, key=, replace=)` |

They take the filters and changes of [document queries](queries.md#document-queries), and work on tables, too. `query`
runs any text in any language of geethdb. `db.use('other')` gives a client for another database.

### Many records at once

`insert_many` is one step: all records are saved, or none. For thousands or millions, use `load`. It takes a list or
anything that gives records one after the other, so they never have to be in memory together:

```python
import csv

with open('orders.csv', newline='', encoding='utf-8') as file:
    done = orders.load({'id': int(row['id']), 'city': row['city']} for row in csv.DictReader(file))
print(done)  # {'added': 1000000, 'same': 0, 'replaced': 0, 'other': 0}
```

```typescript
const done = await orders.load(readOrders()); // a list, a generator or an async generator
```

A million orders take [3 to 4 seconds](benchmarks.md#from-a-program) from Python, encrypted and safe on the drive.

- **Records are saved piece by piece,** 1 to 8 MB at a time. If one is wrong, the error says which, such as `record 30000`.
  Those before it are saved, and it says how many.
- **It can run again.** A record that is there with the same content counts as `same`. So give the records a key of
  their own; without `_id`, they would come twice.
- **One with the same key and other content** stays, and counts as `other`, with the key of one as an `example`. With
  `replace`, the new one takes its place.
- `key` names the fields that make up the key of a collection without columns, if it is not `_id`.

## JSON over HTTP

Each request is a `POST` to `/v1/` and [one of the names](server.md#for-clients-in-other-languages), with a token. If the
body is JSON, so is the answer:

```
curl http://127.0.0.1:8401/v1/query \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"text": "SELECT id, name FROM users WHERE id = $id", "params": {"id": 1}}'
```

```json
{"results": [{"kind": "table", "columns": ["id", "name"], "rows": [{"id": 1, "name": "Ada"}], "more": false, "nanos": 85100}]}
```

- `results` has one entry for each statement: `kind`, `rows` or `value`, and `more` if `limit` has cut some off.
- `query` takes `text`, `params`, `limit`, `read_only` and `database`.
- Values that JSON does not have are written like in [exported files](files.md): `{"$date": "2026-12-28T10:00:00Z"}`,
  `{"$numberDecimal": "4.20"}` or `{"$vector": [0.5, 1]}`. You can send them the same way.
- If a statement fails, the status is 400 and the answer has `code` and `message`, with the `results` of those before it.
  [All codes](server.md#for-clients-in-other-languages) are the same as in BSON.
- A user signs in with `/v1/sign-in` and `{"name": "ada", "password": "…"}`, and gets a `token`. If the answer has the
  code `code_needed`, send a `code` from the [app of the user](users.md#a-code-from-your-phone) as well.
- JavaScript rounds whole numbers beyond 2^53 when it reads JSON. BSON does not have this problem.
- An answer in JSON can have 64 MB. BSON is smaller, quicker, and can have more.

## Sockets

A WebSocket at `/v1/socket` stays open, and both sides can speak at any time. Send an `id` of your own, the name of a
request and its body, and the answer comes back with the same `id`. Several requests can be on their way at once.

```
→ {"id": 1, "request": "token", "body": {"token": "…"}}
← {"id": 1, "status": 200, "body": {"kind": "done", "version": "0.1.0"}}
→ {"id": 2, "request": "query", "body": {"text": "SELECT 1 AS one"}}
← {"id": 2, "status": 200, "body": {"results": [ … ]}}
```

The token can also be in the header `Authorization` when the connection is made, and `sign-in` takes a name and a
password instead. Messages of text are JSON, and binary ones are BSON.

### Hearing of changes

`watch` takes the same body as `query`. It answers at once, and speaks up each time that the answer has changed:

```
→ {"id": 3, "request": "watch", "body": {"text": "SELECT count(*) AS n FROM orders"}}
← {"id": 3, "status": 200, "body": {"results": [ … ]}}
← {"id": 3, "status": 200, "event": "changed", "body": {"results": [ … ]}}
→ {"id": 4, "request": "unwatch", "body": {"id": 3}}
```

- You get the whole new answer, not a list of changes. So it does not matter if a program was away for a moment. The
  clients connect again by themselves.
- Every query that only reads can be watched, with joins, sums and searches, but not the cache.
- The server looks at most four times a second, and less often for queries that take long. Several quick changes can come
  as one. In a cluster, it looks once a second.
- If the user may no longer read this, or was removed, it ends with `"event": "ended"`.

| Limits | |
|---|---|
| A message to the server | 4 MB, and 4 KB before the token |
| Watched queries of one connection | 32 |
| Silence | the server sends a ping every 30 seconds, and hangs up after 75 without a sign of life |
| Pages in a browser | only those that come from the server itself |

## Schemas

`geethdb schema` describes your tables and collections for other programs:

```
geethdb schema orders
geethdb schema --for typescript > tables.ts
geethdb schema --for python > tables.py
```

Without `--for`, it is [JSON Schema](https://json-schema.org), which editors, form builders, test tools and generators of
APIs understand. It says which fields there are, of which type, and which have to be there. What JSON Schema has no word
for is in fields that begin with `x-`: `x-type`, `x-key`, `x-indexes`, `x-checks` and `x-references`. Programs get the
same with the request `schema`, from the tables that they may read.

**The schema comes first.** `CREATE TABLE` says what is allowed, the server refuses everything else, and the types for
your programs are made from it. So there is one place that is always right. See
[tables and their rules](queries.md#rules-for-rows). For collections without columns, the schema only says that their
records are objects.
