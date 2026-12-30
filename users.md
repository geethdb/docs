# Users and their rights

Whoever uses a database from another computer needs a user: each person and each program one of its own. Then each of
them can only do what it has to, and you can shut one out without the others noticing.

## Let someone in

People sign in with a name and a password, and programs have a token.

```
geethdb users add ada write shop.* --password
geethdb users add reports read --days 90
```

The first line makes a user `ada` who can change the records of the database `shop`, and asks for a password. It needs
12 characters or more; four or five words are good. With `--temporary`, ada has to choose another one at the first
sign-in, so that nobody else knows it. Navigator always does that for new users. The second line makes a user for a
program that reads everything, whose token ends after 90 days. It shows a line like this:

```
geethdb://TOKEN@HOST:8401/FINGERPRINT
```

It goes into programs, into `geethdb --server` and into the sign-in page of geeth navigator. **Copy it at once and send
it like a password.** The database only keeps a hash of the token, so nobody can show it again.

In Navigator, admins do all of this under Users. When a database is new, its overview shows **First steps**: there you
make the user [root](#root-and-the-admins) with a password, which your browser can save. A user can have both, a
password and tokens.

## Sign in with a password

| Where | How |
|---|---|
| geeth navigator | open its address and enter the name and the password |
| `geethdb` | `geethdb connect gt://ada@HOST/shop`, or only `gt://ada@HOST` for all databases |
| a program | `Client.connect('gt://ada:PASSWORD@HOST/shop?fingerprint=…')` in TypeScript and Python, `Client::connect` in Rust |

[The address](api.md#the-address) explains the parts. `geethdb` asks for the password, and signs out at the end. For
scripts, the variables `GEETHDB_USER` and `GEETHDB_USER_PASSWORD` can have the name and the password, but a token is
better there: you can replace it without anybody having to learn a new password.

**Your own account** is in Navigator at the top, or in `geethdb connect gt://ada@HOST account`. There you change your
password, for which the old one is needed, and see where you are signed in. You can end each of these, or all but the
one that you use. If somebody has forgotten their password, an admin gives them a new one.

Whoever goes on working stays signed in for up to a week. After 12 hours without a request it ends, and earlier if you
sign out, if the password changes or if the user is switched off. A page of Navigator that stays open can count as
working, so sign out when you leave a computer that others use.

It counts at every server of a replica set or a cluster, and a server can stop or start again without anybody having to
sign in again.

## A code from your phone

With a code, a password that was stolen or guessed is not enough to get in. An app on your phone shows a new one every
30 seconds. Any app for such codes works, because geethdb follows the standard (RFC 6238).

In Navigator, press **Set up a code** in your account, scan the picture and type the code that the app shows. In a
terminal, this does the same:

```
geethdb connect gt://ada@HOST account code
```

- **Keep the 8 spare codes** that you get then on paper, but not on the phone. Each one works once, in the place of a
  code. `account code spare` makes new ones.
- From then on, Navigator and `geethdb` ask for a code when you sign in. For scripts, the variable `GEETHDB_USER_CODE`
  can have it, but a user with a token is better there: programs with a token never need one.
- A new password, new spare codes and doing without the code need a code, too. So whoever finds your computer unlocked
  cannot lock you out.
- **If the phone is gone,** use a spare code. If these are gone as well, an admin helps with
  `geethdb users code ada reset`, after making sure that it is really you. For root, the owner does that.

An admin can ask for it: `geethdb users code ada required` for one user. Only root and the owner can say
`geethdb users codes admins` for all admins and root, or `all` for everybody with a password. Whoever has no app yet
then has to set one up before anything else.

## Root and the admins

An admin can do nearly everything, but not decide who else is an admin. That is up to **root**, a user above all
admins. A new database has none. Only its owner can make root, on the computer of the server:

```
geethdb root
```

This asks for a password. The same command gives root another one if it was forgotten.

| Who | Can change |
|---|---|
| the owner, on the computer of the server | everybody |
| root | everybody but the owner and root. Its own password it changes like everybody else |
| an admin | users who are no admins, and the admin's own token and password |

- **Nobody but the owner** can remove root, give it a password without knowing the old one, or make another one. Root
  cannot be switched off and has no tokens, so the way in is always the password.
- **Only root and the owner** can let another server join a [replica set](replicas.md) or a [cluster](cluster.md),
  because it gets a copy of the data and of all users.
- Use root only for this, and an ordinary user for daily work.

## What the levels allow

| Level | Allows |
|---|---|
| `read` | reading records, searching, asking, running jobs |
| `write` | also adding, changing and deleting records |
| `manage` | also creating, changing and dropping collections, tables, indexes and caches, and saving the results of jobs |
| `admin` | everything, also users who are no admins, and members and groups that are there already |

Behind the level come the collections it is for:

| Written as | Meaning |
|---|---|
| nothing | all collections |
| `users` | the collection `users` |
| `shop.*` | all collections of the database `shop`, also those to come |

A user can have several rights. If more than one fits, the highest counts. `admin` is always for everything.

What someone may not read does not turn up for them: not in lists, and errors do not say whether it exists.

## Roles

A role is a set of rights with a name, for people who all do the same. If it changes, it changes for each of them at
once.

```
geethdb users role add support write shop.orders shop.customers
geethdb users give ada support
geethdb users role grant support read shop.*
```

A user can have several roles and rights besides them. `geethdb users take ada support` takes the role back, and
`geethdb users role remove support` ends it for all. A role cannot make anybody an admin.

## From where, and for how long

```
geethdb users limit reports --from 10.0.0.0/8,192.168.1.7 --days 90
geethdb users limit ada --devices ada-laptop
```

The first line lets `reports` in only from these addresses, and for 90 days. The second one lets `ada` in only from an
[invited device](devices.md). This counts for tokens, passwords, and for whoever is signed in already. `any` takes a
limit back: `--from any`.

If there is a proxy between geethdb and the others, all of them seem to come from the address of the proxy.

## Change it

| Command | |
|---|---|
| `geethdb users` | show the users, what they may do, whether they have a password and until when their tokens are valid |
| `geethdb users grant ada read reports` | give another right, or change the level of one |
| `geethdb users revoke ada reports` | take this right away; without a collection, all of them |
| `geethdb users password ada` | give a new password; whoever was signed in with the old one is out. With `--temporary`, ada has to choose another one |
| `geethdb users sign-out ada` | end everything that ada is signed in to. The password and the tokens stay |
| `geethdb users disable ada` | switch the user off. Nothing is lost, and nobody gets in as `ada` |
| `geethdb users enable ada` | switch the user on again, with the same rights, tokens and password |
| `geethdb users token ada` | make a new token; the old one ends at once |
| `geethdb users token ada --keep` | make another one, while the old ones stay valid. A user can have 8 |
| `geethdb users remove ada` | shut the user out |

To change the token of a program without a break, make a new one with `--keep`, put it into the program, and make a
last one without `--keep` later, or let the old one end by itself with `--days`.

## In SQL

The same is possible in the shell, on the query page of Navigator and from programs:

```sql
CREATE USER ada PASSWORD 'four words are good';
GRANT WRITE ON shop.* TO ada;
GRANT READ ON reports TO ada;
ALTER USER ada DISABLE;
SHOW USERS;
```

| Statement | |
|---|---|
| `CREATE USER ada PASSWORD '…'` | a user who signs in with a password, without any rights yet |
| `CREATE USER reports DAYS 90` | a user with a token, and the answer shows it. Without `DAYS`, it does not end |
| `ALTER USER ada PASSWORD '…'` | a new password; `TEMPORARY` after it means only for the first time. Also `ENABLE`, `DISABLE` and `SIGN OUT` |
| `GRANT READ ON a, shop.* TO ada` | also `WRITE` and `MANAGE`. Without `ON`, it is for everything. `GRANT ADMIN TO ada` |
| `REVOKE ALL ON a FROM ada` | takes this right away; without `ON`, all of them |
| `DROP USER ada` | shuts the user out |
| `CREATE ROLE support`, `DROP ROLE support` | makes a role without any rights yet, or ends it |
| `GRANT WRITE ON orders TO ROLE support` | gives a role a right. `REVOKE ALL … FROM ROLE support` takes it away |
| `GRANT ROLE support TO ada` | gives a user a role. `REVOKE ROLE support FROM ada` takes it back |
| `SHOW USERS`, `SHOW ROLES` | the users or the roles, and their rights |

- The same people as above may use them. Root can only be made with `geethdb root`.
- They cannot stand together with other statements in one text, so they cannot be part of a transaction either.
- A program should send a password as a [parameter](server.md#parameters): `ALTER USER ada PASSWORD $new`. The journal
  never has it, but the history of a shell could.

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
- **Wrong tokens and passwords** are counted and written down once a minute at most. Signing in and out is written down
  each time. A password is never in it.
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
- **In a cluster,** the users of group 1 count for all groups. When a group joins, its own users end. A change reaches
  the other groups at once, or as soon as they can be reached again.
- **Backups** have the users in them. Restoring an old one brings back users that were removed since, and tokens that
  were replaced. The same goes for devices, and for whoever was signed in then, if that is less than 12 hours ago. Look
  at `geethdb users` and `geethdb devices` afterwards. `geethdb load` only takes the records.

## How passwords and codes are protected

- The database only keeps a hash of each: PBKDF2-HMAC-SHA512 with 300,000 rounds and a salt of its own.
- After 10 wrong passwords from one address within ten minutes, that address has to wait. The same goes for a name after
  50 of them, except at addresses from which this user has signed in before. So strangers elsewhere cannot shut
  anybody out. After 10 wrong codes for a name within an hour, no code of that name counts for a while.
- The answer is the same, and takes as long, whether the name is wrong, the password is wrong or the user is off.
- Passwords that many people have, or that are only one letter again and again or a row of the keyboard, are refused.
  So are those that are little more than a common word or a part of the user's name.
- A code counts once, on all servers together. Of spare codes, the database only keeps hashes. The secret of the app is
  in the database, because the server needs it to know the codes. It is encrypted if the
  [database is](encryption.md), and it is in the backups.
- From other computers, a password only travels over the encrypted connection, after the server has proved who it is.
  A browser needs a certificate that it trusts for this, or [an invited computer](devices.md).

## Limits

- **While the server that keeps the users cannot be reached** (the primary, or group 1 of a cluster), signing in counts
  only at the server that has answered, and until that one stops. That is enough to look what is wrong. Spare codes do
  not work then, but codes from the app do.
- **Signing out then** ends it at once at the server that you ask. geethdb says that the others do not know yet, and
  this server goes on trying to tell them until it stops. If somebody else may have the token, change the password.
- **In a cluster,** the other groups hear of somebody who has signed in or out about a second later.
- Whoever was an admin before there was root still is one, but can no longer change other admins.
- All members of a replica set and all groups of a cluster need the same version. An older one does not know codes,
  roles and limits, and would let in users that are switched off.
- Rights are for whole collections, not for single records or fields.
- A query that has begun goes on if the right is taken away meanwhile. The next one is refused.
- `geethdb load` is only for admins, because it does not look at the rules of a table. Sending measurements needs
  `write`.
- A member that is cut off from the others does not hear that somebody was removed. Until it is back in touch, it may
  still answer that user from its own copy.
