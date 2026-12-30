# Queries

geethdb takes SQL and document queries. Both work on the same data, and both give the same answers. A cache
keeps values in memory for a limited time. For work on whole tables, such as reports over all orders, there are also
[jobs](jobs.md), and [searches](search.md) find texts by their words and similar vectors. An AI can [answer
questions](answers.md) from them.

```
geethdb query "SELECT name FROM users WHERE id = 1"
geethdb query --file report.sql
geethdb shell
```

A text can hold several statements with `;` in between, in either language. They run one after the other, and
if one fails, the ones before it stay done. In the shell, each statement is one line; only
[jobs](jobs.md) may take more.

In PowerShell and bash, a `$` inside double quotes disappears. For operators such as `$gt`, use the shell, a
file, or single quotes on the outside:

```
geethdb query 'db.orders.find({total: {$gt: 5}})'
```

Programs should put values into a query with `$name` instead of joining texts:
`SELECT * FROM users WHERE city = $city`. [The server](server.md#parameters) tells how.

## How values work

- `42` is a whole number, `4.20` an exact decimal and `4.2e0` a float, in every language.
- Whole numbers and decimals are calculated exactly. A result that does not fit is an error. A division that
  does not end is rounded to 20 digits after the point.
- A calculation with a float gives a float. A float is hardly ever exactly equal to a decimal: `4.2e0` is not
  `4.2`.
- Numbers of different types compare by their amount, so `1 = 1.0`. Other values of different types are never
  equal.
- Sorting puts null first, then numbers, then text by its bytes, so `Z` comes before `a`.

## SQL

### Tables

```sql
CREATE TABLE orders (
  user_id INT,
  n INT,
  total DECIMAL(10, 2) NOT NULL,
  state TEXT DEFAULT 'open',
  at TIMESTAMP,
  invoice TEXT UNIQUE,
  CHECK (total >= 0),
  PRIMARY KEY (user_id, n)
);

DROP TABLE orders;
```

A table needs a primary key. Rows are stored in its order, so conditions on its first columns are quick; all
others read the whole table unless there is an index.

`UNIQUE` after a column, or `UNIQUE (a, b)` after all of them, makes a [unique index](#unique-indexes).
`CHECK` and `REFERENCES` are [rules for rows](#rules-for-rows).

In a database with several shards, `SHARD BY (user_id)` after the last bracket names the first columns of the key
that decide the shard. Rows that agree in them stay together and can be changed in one statement. Without it, the
whole key decides.

| Type | Holds |
|---|---|
| `INT` | whole numbers of 64 bits |
| `DECIMAL`, `DECIMAL(10, 2)` | exact decimals; the second form allows 10 digits, 2 of them after the point |
| `FLOAT` | floats of 64 bits |
| `TEXT`, `BOOL`, `BYTES`, `UUID` | what the names say |
| `TIMESTAMP` | a moment, to the nanosecond |
| `ARRAY`, `OBJECT` | lists and objects of anything |
| `VECTOR`, `VECTOR(384)` | 32-bit floats; the second form allows only this many |
| `ANY` | anything |

A value that would lose something is refused: 4.205 does not go into `DECIMAL(10, 2)`. Use `round(x, 2)`.

A collection of documents can be used like a table without columns. Its key is the field `_id`, and a field
that a document does not have is null.

### Reading

```sql
SELECT u.name, count(*) AS orders, sum(o.total) AS spent
FROM users u
LEFT JOIN orders o ON o.user_id = u.id
WHERE u.city IN ('London', 'Paris')
GROUP BY u.name
HAVING count(*) > 1
ORDER BY spent DESC
LIMIT 10 OFFSET 20;
```

- `SELECT DISTINCT`, and [queries in brackets](#queries-in-brackets) after `FROM`, after `IN`, after `EXISTS` and
  as a single value.
- [Joins](#joins), [`UNION` and the like](#several-queries-in-one), and [`WITH`](#several-queries-in-one), also for
  [queries that use themselves](#queries-that-use-themselves).
- [Views](#views), which are queries with a name.
- [Window functions](#window-functions) such as `row_number() OVER (...)`.
- `= <> < <= > >=`, `AND OR NOT`, `IN`, `BETWEEN`, `LIKE`, `ILIKE`, `REGEXP`, `IS NULL`, `IS TRUE`,
  `IS DISTINCT FROM`, `CASE`, `+ - * / %`, `||` for text.
- `address.city` is a field inside an object, and `tags[0]` the first element of an array.
- `{name: u.name, tags: ['a']}` makes an object.
- `TIMESTAMP '2026-12-26 10:00:00'`, `UUID '...'`, `DECIMAL '5'` and `X'00ff'` are constants of these types. A
  time without a time zone is in UTC.
- `ORDER BY spent DESC NULLS LAST` puts null where you want it.

### Functions

| | |
|---|---|
| Of many rows | `count sum avg min max array_agg string_agg(x, ', ') bool_and bool_or stddev stddev_pop variance var_pop` |
| Text | `lower upper trim ltrim rtrim length substr left right lpad rpad replace instr split_part starts_with ends_with reverse repeat concat regexp_like` |
| Numbers | `abs sign round trunc floor ceil mod power sqrt exp ln log10 pi greatest least random` |
| Times | `now date_trunc('month', t) extract(year FROM t) date_add(t, 3, 'day') date_diff('day', from, to) date_format(t, '%Y-%m-%d')`, and `t + INTERVAL '3 days'` |
| Vectors | `cosine_distance l2_distance inner_product`, see [search](search.md#vectors) |
| Lists | `array_length array_contains(list, x) array_to_string(list, ', ') string_to_array(text, ',') array_concat(a, b) array_distinct(list) array_union(a, b) array_intersect(a, b) array_except(a, b) range(from, to, step)`, and `passages(text, 800)`, which [divides a long text](answers.md#how-the-passages-are-found) |
| Others | `coalesce ifnull nullif iif typeof uuid cast(x AS TYPE)` |

Functions of many rows take `DISTINCT`, and a condition of their own:
`count(*) FILTER (WHERE state = 'paid')`.

`x REGEXP '^a.*z$'` and `regexp_like(x, pattern, 'i')` search with a regular expression. They take the usual
syntax without looking around and without references to earlier brackets. In return, no pattern can make them slow.

SQL words can be written in any case. Names cannot: `Name` and `name` are different. Text takes single quotes.
A name that is also an SQL word takes double quotes: `"order"`.

`SELECT *` with several tables puts the table in front of each name, as in `u.name`.

`EXPLAIN SELECT ...` tells how a query is carried out, for example whether it reads by key or by an index.

### Joins

```sql
SELECT u.name, o.total
FROM users u
FULL JOIN orders o ON o.user_id = u.id;
```

| | Gives pairs that fit, and |
|---|---|
| `JOIN`, `INNER JOIN` | nothing more |
| `LEFT JOIN` | rows of the left table without a partner |
| `RIGHT JOIN` | rows of the right table without a partner |
| `FULL JOIN` | rows of both without a partner |
| `CROSS JOIN` | nothing more; it has no `ON`, and every row fits every other |

The columns of a missing partner are null. A query can join up to 32 tables.

If the columns have the same name on both sides, `JOIN orders USING (user_id)` is shorter. The name alone then
means the column of whichever side has a row. `NATURAL JOIN` uses all columns that both tables have.

**Large tables:** geethdb goes through the largest table with all cores, and finds the partners in one of two ways:

- **Next to each other.** If both tables have the join's column at the beginning of their keys, such as `orders (id)` and
  `lines (order_id, n)`, it reads both in the same order. That needs little memory, however large they are.
- **In memory.** Otherwise the other tables, with only the fields and rows that the query needs, have to fit into its
  [memory](#memory). If they do not, use a [job](jobs.md).

The order in which you write tables that are joined with `JOIN` makes no difference to that. `EXPLAIN` says `by the same`
for the first way. In a [cluster](cluster.md#how-fast-it-is), all groups do this together.

### Queries in brackets

```sql
SELECT name, (SELECT max(total) FROM orders o WHERE o.user_id = u.id) AS largest
FROM users u
WHERE EXISTS (SELECT 1 FROM orders o WHERE o.user_id = u.id AND o.state = 'open');
```

They can use the tables around them, except after `FROM`. Results are kept as long as the query runs, so the same
question is not answered twice.

### Window functions

```sql
SELECT user_id, at, total,
       row_number() OVER w AS n,
       sum(total) OVER w AS so_far,
       total - lag(total) OVER w AS change
FROM orders
WINDOW w AS (PARTITION BY user_id ORDER BY at);
```

They look at other rows of the result without putting them together, as `GROUP BY` would.

- `row_number rank dense_rank percent_rank cume_dist ntile(4) lag lead first_value last_value nth_value`, and all
  functions of many rows.
- `ROWS`, `RANGE` or `GROUPS` limits what they see, as in
  `avg(total) OVER (ORDER BY at ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)`. Without it, a window with `ORDER BY`
  goes from its beginning to the current row and all that are equal to it.
- They can be used in `SELECT` and `ORDER BY`. To filter by one, put the query in brackets:
  `SELECT * FROM (SELECT ..., row_number() OVER (...) AS n FROM orders) x WHERE n = 1`.

### Several queries in one

```sql
SELECT city FROM users
UNION
SELECT city FROM shops
ORDER BY city;

WITH spent AS (SELECT user_id, sum(total) AS total FROM orders GROUP BY user_id)
SELECT u.name, spent.total FROM users u JOIN spent ON spent.user_id = u.id;
```

- `UNION` gives the rows of both queries, each of them once. `UNION ALL` keeps repeated rows and is quicker.
- `INTERSECT` gives rows that both have, `EXCEPT` those of the first that the second does not have. `INTERSECT`
  goes before the other two; brackets change that. With `ALL` they count: 3 equal rows `EXCEPT ALL` 1 leave 2.
- The queries need the same number of columns, and the first one gives them their names. Null counts as equal to
  null here. `ORDER BY` and `LIMIT` at the end are about the whole result.
- `WITH` gives names to queries, which the queries after them can use like tables. If a name is used
  twice, its query runs twice. `WITH spent (who, total) AS (...)` also names its columns, and so does
  `FROM (SELECT ...) AS s (who, total)`.

### Queries that use themselves

After `WITH RECURSIVE`, a query can go on from what it has found. This finds everybody who works for Ada, directly or
not:

```sql
WITH RECURSIVE team (id, name, depth) AS (
  SELECT id, name, 0 FROM staff WHERE name = 'Ada'
  UNION ALL
  SELECT s.id, s.name, t.depth + 1 FROM team t JOIN staff s ON s.boss = t.id
)
SELECT name, depth FROM team ORDER BY depth, name;
```

The part before the last `UNION` runs once. The part after it runs again and again, each time with the rows that were
new in the round before, until there are no new ones.

- With `UNION` in place of `UNION ALL`, rows that were there already do not count as new. So circles come to an end.
- A `LIMIT` ends what would go on for ever:
  `WITH RECURSIVE n (i) AS (SELECT 1 UNION ALL SELECT i + 1 FROM n) SELECT i FROM n LIMIT 100`. Otherwise, a query is
  stopped after a million rounds, or when its rows do not fit into the memory for queries.
- The second part can use the name once, in its `FROM`. It cannot group, and the name cannot be on the side of an
  outer join that may have no partner. Two queries cannot use each other.

### Views

A view is a query with a name. It is read like a table, and always shows what is there at that moment:

```sql
CREATE VIEW spent (who, total) AS SELECT user_id, sum(total) FROM orders GROUP BY user_id;
SELECT * FROM spent WHERE total > 100;
DROP VIEW spent;
```

- Views can only be read, and only with SQL. Document queries, jobs and searches do not know them.
- A view can read other views, up to 8 one after another.
- Whoever reads a view needs the right to read it and everything that it reads.
- With `SELECT *`, columns that are added to a table later appear in the view as well. If something that it reads is
  removed or renamed, the view says so until that is back.
- To change a view, drop it and create it again. That does not touch any records.

### Indexes

```sql
CREATE INDEX by_state ON orders (state, total);
CREATE UNIQUE INDEX one_mail ON users (mail);
DROP INDEX by_state ON orders;
```

[Indexes](#indexes-1) below says when they help. `IF NOT EXISTS` and `IF EXISTS` work here, too.

### Changing

```sql
INSERT INTO users (id, name) VALUES (1, 'Ada'), (2, 'Bob');
INSERT INTO old_orders SELECT * FROM orders WHERE at < '2025-01-01';
UPDATE orders SET total = total * 2, state = 'paid' WHERE user_id = 1;
DELETE FROM orders WHERE user_id = 1 AND n = 2;
```

Each statement happens completely or not at all, also if the rows are in several shards or groups of a
[cluster](cluster.md).

`RETURNING` gives the rows as they are after the change, or, with `DELETE`, as they were before it:

```sql
UPDATE orders SET total = total * 2 WHERE user_id = 1 RETURNING n, total;
```

If a row may be there already, say what should happen then:

```sql
INSERT INTO stock (sku, n) VALUES ('pen', 5)
ON CONFLICT (sku) DO UPDATE SET n = stock.n + excluded.n
RETURNING sku, n;

INSERT INTO users (id, name) VALUES (1, 'Ada') ON CONFLICT DO NOTHING;
```

- In the brackets stand the columns of the key or of a unique index. `DO NOTHING` also works without them and then
  covers all of these.
- `excluded` is the new row. A name alone, or with the table in front, means the row that is there.
- `DO UPDATE SET ... WHERE ...` leaves the row alone if the condition does not hold.

### Transactions

```sql
BEGIN;
UPDATE accounts SET balance = balance - 5 WHERE id = 1;
UPDATE accounts SET balance = balance + 5 WHERE id = 2;
COMMIT;
```

All statements in between happen together or not at all. They see what the ones before them have done, and nothing
that others change in the meantime. If one of them fails, nothing is changed. `ROLLBACK` in place of `COMMIT`
changes nothing on purpose.

- `BEGIN` and `COMMIT` have to be in the same text, so a program sends all of it with one call. In the shell, the
  lines are collected until `COMMIT` and then run together. `cancel` forgets them.
- If others change records that the transaction changes too, it runs again by itself. After too many times it says
  that it is busy.
- Two transactions at the same time can each change a record that the other one has only read. If that matters, let
  both change a record that they share.
- Queries of both languages can be mixed. Creating, changing and removing tables and indexes is not possible
  inside, and neither are caches.
- All changes have to fit into a quarter of the memory limit.

### Changing tables

```sql
ALTER TABLE users ADD COLUMN level INT NOT NULL DEFAULT 1;
ALTER TABLE users RENAME COLUMN level TO grade;
ALTER TABLE users ALTER COLUMN grade TYPE DECIMAL(10, 2);
ALTER TABLE users ALTER COLUMN grade SET DEFAULT 2;
ALTER TABLE users ALTER COLUMN grade DROP NOT NULL;
ALTER TABLE users DROP COLUMN grade;
ALTER TABLE users RENAME TO people;
```

- Adding, renaming and removing columns takes a moment, however large the table is. Rows that are there already
  show the default of a new column.
- Another type is only possible if all values fit it. The rows are then written again.
- `NOT NULL` is refused if a row has no value.
- Columns of the key can only be renamed, and a column with an index has to lose the index before it can be removed.
- `geethdb get` and `geethdb put` work with records as they are stored. There, a renamed column has its first name.

### Rules for rows

A table can refuse rows that make no sense:

```sql
CREATE TABLE users (id INT PRIMARY KEY, age INT CHECK (age >= 0));
CREATE TABLE posts (
  id INT PRIMARY KEY,
  author INT REFERENCES users ON DELETE CASCADE,
  start TIMESTAMP,
  finish TIMESTAMP,
  CONSTRAINT right_order CHECK (start < finish)
);

ALTER TABLE posts ADD CONSTRAINT has_start CHECK (start IS NOT NULL);
ALTER TABLE posts DROP CONSTRAINT right_order;
```

- `CHECK` refuses a row if the condition is false. As in other databases, it accepts one if the result is null. The
  condition can use all columns of the row, but no other rows, and nothing that changes by itself, such as `now()`.
- `REFERENCES`, or `FOREIGN KEY (a, b) REFERENCES t` for several columns, accepts only keys of rows that are in the
  other table. Null refers to nothing. A table can refer to itself.
- When a row that others refer to is deleted, `ON DELETE` says what happens to those. `CASCADE` deletes them too,
  `SET NULL` lets them refer to nothing, and without either, the row cannot be deleted. That is decided at the end of a
  statement, so it can delete both sides at once. `RESTRICT` means the same here as `NO ACTION`; some other
  databases refuse such a statement with `RESTRICT`.
- References are always to the whole primary key of a table with fixed columns. The columns that refer get an index, so
  that deleting stays quick.
- A table that others refer to cannot be dropped or renamed before those references are gone.
- The rules hold in both languages, for imports, and in the whole cluster. A new rule is refused if a row that is there
  already breaks it.
- `ALTER TABLE ... DROP CONSTRAINT` needs the name of a rule. Without `CONSTRAINT`, a rule gets one such as `check_age`
  or `link_author`. geeth navigator shows them under Structure.
- Rows can refer to others only as long as jobs do not replace the whole table, so `SAVE TO` such a table is
  refused.

## Document queries

```js
db.orders.insertOne({_id: 1, items: [{sku: 'pen', n: 2}], total: 2.40})
db.orders.find({total: {$gt: 2}}, {items: 1}).sort({total: -1}).skip(10).limit(5)
db.orders.updateOne({_id: 1}, {$set: {state: 'paid'}, $inc: {version: 1}}, {upsert: true})
db.orders.aggregate([{$unwind: '$items'}, {$group: {_id: '$items.sku', n: {$sum: '$items.n'}}}])
```

A collection is created by the first document put into it. A document without an `_id` gets a new one. In
another database, write `db.shop.orders.find({})`.

| | |
|---|---|
| Reading | `find` with `sort`, `skip`, `limit`, `project`, and `count`, `explain`, `toArray` or `pretty` at the end; [`search`](search.md) and [`ask`](answers.md); `findOne`, `countDocuments`, `estimatedDocumentCount`, `distinct`, `aggregate` |
| Changing | `insertOne`, `insertMany`, `updateOne`, `updateMany`, `replaceOne`, `deleteOne`, `deleteMany`, `findOneAndUpdate`, `findOneAndReplace`, `findOneAndDelete`, `bulkWrite`, `renameCollection`, `drop` |
| Indexes | `createIndex`, `dropIndex`, `getIndexes` |
| Filters | `$eq $ne $gt $gte $lt $lte $in $nin $exists $not $and $or $nor $all $size $elemMatch $like $regex $options $type $mod $expr` |
| Changes | `$set $setOnInsert $unset $inc $mul $min $max $push $addToSet $pull $pullAll $pop $rename $currentDate`, and `$each $position $sort $slice` inside of `$push` |
| Stages | `$match $group $sort $project $addFields $set $unset $skip $limit $unwind $count $sortByCount $bucket $sample $replaceRoot $replaceWith $setWindowFields $lookup $graphLookup $unionWith $facet $merge $out` |
| Groups | `$sum $avg $min $max $count $first $last $push $addToSet $mergeObjects $stdDevPop $stdDevSamp` |

Calculations, in `$project`, `$addFields`, `$group`, `$expr` and so on:

| | |
|---|---|
| Numbers | `$add $subtract $multiply $divide $mod $abs $round $trunc $floor $ceil $sqrt $pow $exp $ln $log10 $rand` |
| Of a list or several values | `$sum $avg $min $max $stdDevPop $stdDevSamp` |
| Text | `$concat $toLower $toUpper $trim $ltrim $rtrim $split $substrCP $strLenCP $indexOfCP $replaceAll $regexMatch` |
| Lists | `$size $in $arrayElemAt $first $last $slice $concatArrays $reverseArray $sortArray $range $indexOfArray $setUnion $setIntersection $setDifference $map $filter $reduce` |
| Objects | `$objectToArray $arrayToObject $mergeObjects` |
| Conditions | `$eq $ne $gt $gte $lt $lte $and $or $not $cond $switch $ifNull` |
| Types | `$type $isArray $isNumber $toString $toInt $toDecimal $toDouble $toBool $toDate` |
| Times | `$year $month $dayOfMonth $hour $minute $second $millisecond $dayOfWeek $isoDayOfWeek $dayOfYear $isoWeek $isoWeekYear $dateToString $dateFromString $dateTrunc $dateAdd $dateSubtract $dateDiff` |
| Names | `$let $literal`, and `$$ROOT` and `$$NOW` |

This is modelled on MongoDB, with some differences:

- A field that holds an array fits a filter if the array or any of its elements does. `_id` is only compared
  as a whole.
- Regular expressions are written as text: `{name: {$regex: '^a', $options: 'i'}}`, not `/^a/i`. `$like` takes the
  patterns of SQL.
- Unknown operators are errors, and so is `$sum` of something that is not a number.
- A condition has to be true or false. `{$cond: ['$count', 1, 2]}` is an error; write `{$gt: ['$count', 0]}`.
- `$type` uses the names of geethdb, such as `integer`, `decimal`, `text` and `timestamp`. `$toInt` rounds.
- Times are in UTC. The operators for times take no time zone.
- `insertMany`, `updateMany` and `deleteMany` change up to 1,000 records at a time if there are several shards. If
  something fails, some records may have been changed already.
- There can be one `$facet` in a pipeline, and none inside of another stage.
- Changes cannot use the place of an element that the filter found (`items.$`), or `arrayFilters`. Use a
  [list of stages](#changing-with-calculations) with `$map`.
- Not supported yet: `$bucketAuto`, `$geoNear`, and windows measured in time.

These queries also work on tables.

### Joining collections

`$lookup` adds a field with all records of another collection that belong to a document:

```js
db.users.aggregate([
  {$lookup: {from: 'orders', localField: '_id', foreignField: 'user', as: 'orders'}},
  {$addFields: {count: {$size: '$orders'}, spent: {$sum: '$orders.total'}}}
])
```

`'$orders.total'` goes through the array and stands for the totals of all orders. `$sum`, `$avg`, `$min` and
`$max` work on the elements of such an array, or on several values: `{$max: ['$a', '$b']}`.

If one of the fields holds an array, any of its elements can match. A field that is not there matches null. With
up to 1,000 documents, an index on `foreignField` makes this quick.

For any other condition, or to work on what was found, `$lookup` takes a pipeline. `let` gives names to values of the
document outside, which the pipeline uses with `$$`:

```js
db.users.aggregate([
  {$lookup: {
    from: 'orders',
    let: {user: '$_id', since: '$member_since'},
    pipeline: [
      {$match: {$expr: {$and: [{$eq: ['$user', '$$user']}, {$gte: ['$at', '$$since']}]}}},
      {$sort: {total: -1}},
      {$limit: 3}
    ],
    as: 'largest'
  }}
])
```

`{$unionWith: 'old_orders'}` adds the documents of another collection. `$facet` runs several pipelines over the
same documents, for example to get a page of results together with their number:

```js
db.orders.aggregate([
  {$match: {state: 'open'}},
  {$facet: {page: [{$sort: {total: -1}}, {$limit: 10}], all: [{$count: 'n'}]}}
])
```

### Following links

`$graphLookup` goes on from what it finds, as [`WITH RECURSIVE`](#queries-that-use-themselves) does in SQL. This finds
everybody above each person:

```js
db.staff.aggregate([
  {$graphLookup: {
    from: 'staff',
    startWith: '$boss',
    connectFromField: 'boss',
    connectToField: '_id',
    as: 'above',
    maxDepth: 5,
    depthField: 'steps'
  }}
])
```

It starts with the records whose `connectToField` is `startWith`. The `connectFromField` of those leads to the next
ones. Each record is found once, so circles come to an end, and the nearest come first. `restrictSearchWithMatch` is a
filter for all of them. An index on `connectToField` makes it quick; the key needs none.

### Looking at the documents around

`$setWindowFields` does what [window functions](#window-functions) do in SQL:

```js
db.orders.aggregate([
  {$setWindowFields: {
    partitionBy: '$user',
    sortBy: {at: 1},
    output: {
      so_far: {$sum: '$total', window: {documents: ['unbounded', 'current']}},
      previous: {$shift: {output: '$total', by: -1, default: 0}},
      n: {$documentNumber: {}}
    }
  }}
])
```

Without `window`, a calculation is about all documents of its part.

### Saving the result

`{$out: 'report'}` as the last stage saves the result in a collection in place of everything that was there.
`$merge` adds it to what is there:

```js
db.orders.aggregate([
  {$group: {_id: '$user', spent: {$sum: '$total'}}},
  {$merge: {into: 'totals', on: '_id', whenMatched: 'merge', whenNotMatched: 'insert'}}
])
```

- `whenMatched` can be `merge`, `replace`, `keepExisting` or `fail`, and `whenNotMatched` can be `insert`, `discard` or
  `fail`. `on` names the fields of the key or of a unique index.
- Everything is saved together or nothing is. So the result has to fit into a quarter of the memory limit.

### Changing with calculations

A list of stages in place of the changes can use the values that are there. It takes `$set`, `$unset`, `$project` and
`$replaceWith`:

```js
db.orders.updateMany({}, [{$set: {
  items: {$map: {input: '$items', as: 'i', in: {$mergeObjects: ['$$i', {n: {$add: ['$$i.n', 1]}}]}}}
}}])
```

`findOneAndUpdate` changes one document and gives it back, as it was before or, with `returnDocument: 'after'`, as it is
now. No two programs get the same document this way, so it can hand out work:

```js
db.jobs.findOneAndUpdate({state: 'waiting'}, {$set: {state: 'taken'}}, {sort: {at: 1}, returnDocument: 'after'})
```

## Indexes

An index makes it quick to find records by something other than their key. Both languages use all indexes, no
matter which language created them:

```js
db.orders.createIndex({state: 1, total: 1}, {name: 'by_state'})
db.orders.createIndex({'items.sku': 1})
db.orders.getIndexes()
db.orders.dropIndex('by_state')
```

- An index helps with `=`, `IN`, `BETWEEN`, `<`, `>` and the like, if they compare the field itself with a
  constant. `lower(name) = 'ada'` cannot use an index on `name`.
- An index on several fields helps with the first one, or the first two, and so on. So put fields that are
  compared with `=` first, and one that needs a range last.
- Joins look up partners in an index if there are at most 1,000 rows to find partners for.
- Arrays have an entry for each element. One record can have at most 10,000 entries in an index; a longer
  array is refused.
- If an index would lead to too many records, geethdb reads the whole collection instead, which is quicker
  then.
- Results are the same with and without an index, and in the same order.
- With a `LIMIT`, sorting uses an index as well: `ORDER BY at DESC LIMIT 10` takes the ten newest records from the end
  of an index on `at`, or of the key, without reading the others. If there is a condition with `=`, put its field in
  front of the one to sort by, as in an index on `(user_id, at)`. All fields have to go in the same direction. Sorting
  documents by `_id`, or by a field inside of another one, still reads everything.
- `EXPLAIN SELECT ...` and `db.orders.find({...}).explain()` name the index that is used.
- Every index makes writing slower and takes space. While an index is being built, writers of the collection's
  shards wait.

### Indexes for searching

`CREATE TEXT INDEX` and `CREATE VECTOR INDEX`, or `createIndex({body: 'text'})` and `createIndex({v: 'vector'})`, make
indexes for [searches](search.md). They do not help with anything else.

### Unique indexes

A unique index refuses a value that another record has already:

```js
db.users.createIndex({mail: 1}, {unique: true})
```

- It can be created if all values differ already. Otherwise the error names one that does not.
- Null, and a field that is not there, can appear any number of times. If the index has several fields, one that is
  null is enough. MongoDB differs here: it allows only one document without the field.
- Each element of an array counts as a value.
- Only the result of a statement counts. So `UPDATE` can exchange the values of two rows.
- A value can have up to about 1,000 bytes.
- In a database with several shards or groups, the index has to include the columns after `SHARD BY`. Any other
  unique index needs all records in one shard, and such a database cannot be split or get more groups while the
  index is there.

## Memory

Sorting, grouping, joining, `DISTINCT` and results may use a quarter of the memory that geethdb is allowed,
which is 256 MB unless `--memory` says otherwise. A query that needs more is refused; it never slows the
computer down. Ask for fewer rows or fields, allow more, or use a [job](jobs.md), which can go beyond its memory.
Sorting with a `LIMIT` keeps only that many rows.

## Cache

```sql
CREATE CACHE sessions (max_bytes = '64MB', ttl = '30m');
DROP CACHE sessions;
```

```js
cache.sessions.set('key', {user: 1})
cache.sessions.set('key', 5, {ttl: '10s', nx: true})
cache.sessions.get('key')
cache.sessions.incr('visits', 1, {ttl: '1m'})
```

| Call | What it does |
|---|---|
| `set(key, value, {ttl, nx})` | keeps a value; with `nx: true` only if there is none, and says whether it did |
| `get(key)`, `mget([key, key])` | gives the value, or null |
| `incr(key, by, {ttl})` | adds to a number, which starts at 0; the time runs from the first call |
| `del(key, key)` | removes values and says how many there were |
| `expire(key, '30m')`, `ttl(key)` | changes the time left; tells it in seconds, or -1 if there is no limit |
| `clear()`, `stats()` | empties the cache; tells its size, hits and misses |

Times are written like `'500ms'`, `'90s'`, `'30m'`, `'12h'` or `'7d'`. When the cache is full, the values that
were not used for longest go first. Without `CREATE CACHE`, the first `set` makes a cache of 64 MB without a
time limit. All caches together can have a quarter of the memory that geethdb may use, which is 256 MB if you change
nothing. If they need more, the largest one gives way.

**What is in a cache is lost when the program ends.** Only its name and limits are saved. So a cache is useful
with [the server](server.md), where all programs share it, or within one `geethdb shell`.
