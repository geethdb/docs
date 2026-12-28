# Replicas

A replica set keeps the same database on several computers. Each of them is a **member** with all the data. One
member is the **primary**: it takes all changes and sends them to the others. With three members, everything goes
on by itself when any one of them fails. There is no arbiter, a computer that only votes: every member has data.

## Start one

On the first computer, `--replicas` turns a database into the first member of a replica set. It can already have
data in it:

```
geethdb serve --listen 0.0.0.0 --replicas
```

Then make an invitation there:

```
geethdb members invite
```

It shows the line that adds another member. Run that on the second computer with a new folder. It copies the data and
then keeps up:

```
geethdb serve --listen 0.0.0.0 --join geethdb-join://...
```

Do the same for the third one. **An invitation is for one member** and ends after an hour. Whoever has it gets a copy
of all data, so send it like a password. Only the owner and [root](users.md#root-and-the-admins) can make one. Once a member is in, it does not need the invitation any more: the same line
can start it every time, and so can `geethdb serve --listen 0.0.0.0`.

To try it on one computer, give each member two ports of its own. This uses four windows, the last one for
the invitations:

```
geethdb --data one init
geethdb --data one serve --replicas
geethdb --data one members invite
geethdb --data two serve --port 8411 --navigator-port 8410 --join geethdb-join://...
geethdb --data one members invite
geethdb --data three serve --port 8421 --navigator-port 8420 --join geethdb-join://...
```

`geethdb --data one members` shows how all of them are doing. geeth navigator does the same under Members.

## Use it

**Any member takes any request.** A member that is not the primary passes it on, so `geethdb`, Navigator and your
programs work with each of them.

For programs, `geethdb members` shows an address that lists all members. `geethdb users add` shows the same one with the
token of the [user](users.md) in it:

```
geethdb://TOKEN@HOST:8401/FINGERPRINT,HOST2:8401/FINGERPRINT2,HOST3:8401/FINGERPRINT3
```

`Client.open` in TypeScript and Python and `Client::open` in Rust take it, and so do `--server` and
`GEETHDB_SERVER`. If a member cannot be reached, the client goes on with the next one.

**A confirmed change is on the drives of at least two of three members.** Every read sees all changes that were
confirmed before it, whichever member it goes to.

**Reading from a nearby copy.** A query can ask the member it is connected to for an answer from its own copy.
That takes work off the primary, but the newest changes can be missing. Such queries can only read:

| Client | |
|---|---|
| TypeScript | `db.query(text, params, { here: true })` |
| Python | `db.query(text, params, here=True)` |
| Rust | `db.query_here(text, &params)` |

It also works while there is no primary, except on a member that has been started since.

## When a member fails

| Members | Vote | Can fail at the same time |
|---|---|---|
| 1 | 1 | none |
| 2 | 1 | the one that does not vote |
| 3 or 4 | 3 | one that votes, and those that do not |
| 5 or 6 | 5 | two that vote, and those that do not |

**The primary fails.** After one to two seconds without a sign of life, the others elect a new one. Until then,
requests wait. A change that was under way at that moment may have been made or not. The client then says `lost`
or `outcome_unknown`, as described under [If the connection breaks](server.md#if-the-connection-breaks).

**Another member fails.** Nothing changes for programs that are connected to the others. When it is back, it gets
what it has missed. If it was away for too long, it copies all the data again on its own.

**A member has lost data.** If somebody has put back an earlier copy of its folder, or its drive has lost something, it
does not have any more what it had confirmed. `geethdb members` then says `has lost data`, and the member may refuse to
start. Remove it, and let it join again with an empty folder.

**Too few are left.** More than half of those that vote have to run and reach each other. Otherwise, nothing can
be changed, because the others may have a primary of their own. Each member refuses requests after ten seconds
with `no_primary`. Start the missing members again, and all goes on.

**Two members are not enough** for one to take over: neither could tell whether the other has failed or only the
network between them. So only one votes, the second is a copy, and if the first one fails, you decide.

**Most of them are lost for good.** If their computers are gone and will never come back, stop a member that is
left and make it a replica set of its own:

```
geethdb members rescue
```

It explains what this means and wants `--yes` before it does anything. Changes that had not arrived at this member
are lost. The old members must never be started again.

## Change it

| Command | |
|---|---|
| `geethdb members` | show the members, their roles and how far they are behind |
| `geethdb members invite` | let one more member join within an hour |
| `geethdb members primary 2` | make member 2 the primary, without a number any that is up to date |
| `geethdb members remove 3` | take member 3 out; its folder can go then |
| `geethdb stop` | stop the member in this folder; a primary hands over first |

To update geethdb or restart a computer, stop one member, start it again, wait until `geethdb members` says that it is
up to date, and go on with the next.

If the address of a member changes, start it as before. It tells the others where it is now, as long as it can
reach one of them.

## How they are protected

The members talk over TCP with TLS 1.3 and prove to each other who they are, as
[How servers talk to each other](server.md#how-servers-talk-to-each-other) describes. Each has a key of its own in its
folder, so a member that was removed cannot get in again, even with all its files.

Each member also encrypts its own copy, with a [key](encryption.md) of its own that it shows when it joins. If the
members reach each other over the internet, start all of them with
[`--devices-only`](devices.md#with-replicas-and-clusters).

Replica sets from versions in which the members shared a token go on by themselves. Stop all members, replace the
program on all of them and start them as before. They use the old token once to prove to each other who they are,
without sending it, and only their own keys after that. Until all of them are there, `geethdb serve` says for which one
it waits. If one never comes back, remove it with `geethdb members remove`.

## Who votes

Which members vote is decided for you: always an odd number, so that there can be no draw.

## Limits

- Every member holds all data, so three members need three times the space, and changes are not faster with more
  of them. A [cluster](cluster.md) spreads the data over many computers.
- **Replicas do not undo a mistake.** A `DROP` reaches all members within moments. Switch on
  [backups](backups.md#replicas-and-clusters) with `--everywhere` to be able to go back to the moment before.
- Caches live only on the primary. When another member takes over, they start empty.
- `status`, `verify`, `backup`, `backups`, `checkpoint`, `history`, `journal` and `stop` are about the member that is
  asked, not about the primary.
- Several statements in one text are not one unit. If the primary fails between them, the ones before have been
  carried out.
- All of this was tested in a simulator and with real programs on one computer, but not yet on several real
  computers.
