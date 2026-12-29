# For security experts

This page is for somebody who wants to check geethdb, or has found something. It says what geethdb promises, how, where
in the code, and where it is weakest. The code is not public. If you want to check it, ask for it in an
[issue](https://github.com/geethdb/docs/issues).

**Nobody from outside has checked geethdb yet.** What is here was designed, written and attacked by the same side.

## If you have found something

Do not describe it in public. If the page Security of the repository offers to report a vulnerability, use that.
Otherwise open an issue that only says that you have found something, without any details, and wait for an answer.

## What it promises, and against whom

| Who | What they cannot do |
|---|---|
| Somebody who reads the network | see or change anything between computers |
| Somebody who can reach the ports | use anything without a token, or make the server fail or stop. With `--devices-only`, get past the TLS greeting |
| A user with a token or a password | read or change what their rights do not cover, or learn that it exists |
| An admin | change root or other admins, or let another server join |
| Somebody who guesses passwords | try more than a few in ten minutes, or find out which names exist |
| A program on an invited device | more than anybody else without a token |
| Somebody with a copy of the database folder, the backups or the drive | read them. They do see names, sizes and times of files |
| Somebody who can write to the database folder, but not to that of the keys | change, swap or shorten files unnoticed, or put back an older copy, up to a second or two before the end |
| Somebody with the folder of the keys as well | open the database, if the key has a password that they cannot guess. If they can write to both, put back an older copy unnoticed, if there is a witness from before |
| A database that has a witness | see or change anything there but its own numbers |
| A program of another user, if the server runs as [another user](service.md) | read its memory, its files or its keys |
| A server that is not or no longer a member | join, listen or vote |
| Whoever controls a [relay](relay.md) | read or change what goes through it, or connect themselves. They see who connects when and how much they send, can cut everybody off, and can lie about the addresses of callers |

It does **not** protect against:

- an administrator of the computer, or a program that runs as the same user while the server runs. It can read its
  memory, or replace the program
- members of the same replica set or cluster. They trust each other completely
- a drive that says it has saved something when it has not, although [a test](drive-test.md) finds such drives
- somebody with very many computers who only wants to keep a server busy

## How it does that

| Part | Method | Where |
|---|---|---|
| Between computers | TLS 1.3 only, with [rustls](https://github.com/rustls/rustls) and aws-lc-rs. No resumption, no early data | `connect/server/src/secure.rs` |
| Who a server is | self-signed P-256 certificates, compared by SHA-256 fingerprint. The addresses for programs and the invitations contain it | `secure.rs`, `connect/rust/src/secure.rs` |
| Between servers | certificates on both sides, then frames with a length, at most 64 KB from strangers and 512 MB from others | `peer.rs`, `members.rs`, `groups.rs` |
| Invitations | a random secret, valid once and for one hour. The server keeps its SHA-256 | `door.rs`, `devices.rs` |
| Devices | a certificate on the side of the client, checked during the handshake | `devices.rs`, `tunnel.rs`, `secure.rs` |
| A relay | the TLS connection of the caller ends at the server, not at the relay. Between server and relay, certificates on both sides and TLS 1.3 again. Callers from there never count as programs on this computer | `relay.rs`, `http.rs` |
| Users | random tokens. The database keeps their SHA-256 | `users.rs`, `access.rs` |
| Passwords of users | PBKDF2-HMAC-SHA512, 300,000 rounds, a salt for each. One check at a time, and limits for each address and name | `password.rs`, `sessions.rs` |
| Codes from a phone | RFC 6238 with HMAC-SHA1 and 160 random bits, one step of 30 seconds before and after. Each code and each of the 8 spare ones counts once, decided by the server that keeps the users. A wrong one counts like a wrong password | `code.rs`, `qr.rs`, `users.rs` |
| Limits of users | addresses, invited devices and an end, checked for every request | `users.rs`, `lib.rs` |
| Who may change whom | one place for the command line, SQL and Navigator | `users.rs` |
| Rights | checked where a query opens a collection, so that no kind of query gets around it | `libs/query/src/rights.rs`, `access.rs` |
| Requests | an HTTP parser of its own that only knows what geethdb needs and refuses the rest. `Host` and `Origin` are checked | `http.rs`, `lib.rs` |
| JSON and WebSockets | parsers of its own. A socket belongs to nobody until it has shown a token, which has 4 KB for that. Pages from other addresses are refused, and rights are checked again for every message | `json.rs`, `socket.rs` |
| Addresses of servers | a client compares the fingerprint before it sends a name or a password, and refuses to go on without one | `connect/rust/src/lib.rs`, `cli/src/address.rs` |
| Files | AES-256-GCM with a key for each file, from HKDF-SHA256 with the main key, a random salt and the name | `libs/seal/src/file.rs`, `key.rs` |
| The key | kept outside of the folder, on Windows with DPAPI. With a password: PBKDF2-HMAC-SHA512, 1,000,000 rounds | `libs/seal/src/ring.rs`, `password.rs` |
| Older copies | numbers that only grow, kept with the keys. Other members, the backups and a [witness](witness.md) notice it as well | `libs/seal/src/mark.rs`, `cli/src/watch.rs`, `connect/server/src/witness.rs`, `libs/raft` |
| Another user for the server | on Windows a scheduled task as `LOCAL SERVICE`, and folders that only it and administrators can open | `cli/src/service.rs` |
| Files of others | parsers of its own for JSON and CSV. A folder with files cannot lead to files elsewhere | `libs/query/src/exchange`, `cli/src/files.rs` |
| The journal | encrypted lines, each bound to the one before it, and the end kept with the keys | `connect/server/src/journal.rs` |

[How geethdb stores data](storage-format.md) has the formats byte by byte, and
[For clients in other languages](server.md#for-clients-in-other-languages) has every request. No Rust code of geethdb
is `unsafe`; the compiler refuses it. The packages for encryption, compression and checksums do have such code.

## Where to look first

These places are worth attacking first, because they were written for geethdb or because much depends on them:

1. **The HTTP parser** (`http.rs`). Everybody who can reach the port reaches it, unless `--devices-only` is on.
2. **WebSockets and JSON** (`socket.rs`, `json.rs`). They are the newest part. A socket stays open for a long time. Does it
   end when its user is removed, and can one program keep the server busy with watching?
3. **The verifiers of certificates** (`secure.rs`). They replace the usual check by names and authorities with one by
   fingerprints. A mistake there opens everything.
4. **The certificates** are written byte by byte in the same file, without a package for it.
5. **The first question of a stranger** with an invitation (`peer.rs`, `members.rs`, `tunnel.rs`).
6. **Signing in with a password** (`sessions.rs`, `users.rs`). A hash of each token is kept with the users, so that it
   counts at every server. Does it end everywhere when it should? Signing in is the only request without a token. Can it
   tell which users exist, keep others from signing in, or keep the server busy? Can a code count twice, or can
   somebody get around one, or around having to choose a password first (`account.rs`)?
7. **What follows a sign-in:** SQL, document queries, regular expressions, jobs and BSON. Any user can send these, and
   they must neither get around the rights nor use up the memory.
8. **The nonces** of AES-GCM are random and 96 bits long, with a key for each file. Is a file ever written so often that
   this is not enough?
9. **The numbers against older copies** are written every second. Whoever puts back a copy from the last second is not
   noticed by them. The [witness](witness.md) hears from the database itself how far it is, and a database that cannot
   reach its witness only warns.
10. **PowerShell** encrypts the keys with DPAPI and reads the password on Windows, because geethdb has no `unsafe` code.
   The secrets go through pipes, not through the command line.
11. **The relay** (`relay.rs`) is new. Can a stranger at its ports keep servers or callers out, or get at a caller of
   somebody else? Can it make a server believe something that only a program on the same computer may say?
12. **`geethdb service install`** runs as an administrator, and nobody has tried it on a real computer yet. Can another
   user of the computer change what it copies or starts? The user `LOCAL SERVICE` also has some services of Windows.

## What was tried already

- **Damaged input.** Tests change good input at random and send it to everything that reads what others have written:
  documents, the packets between members, the text of queries, and whole requests with and without a valid token. The
  server has to answer or close the connection, and must not crash or hang.
- **Strangers.** `connect/server/src/attacks.rs` has what a server or device that does not belong here can try.
- **Files.** The simulator changes files anywhere, cuts them off and swaps them. The database either notices or has lost
  nothing. This runs with and without encryption.
- **Missing checks.** Some tests switch off one check at a time in the storage and in the replicas, to see that
  the other tests notice.

To run the first ones for ten minutes each, with other random numbers than before:

```
GEETHDB_TEST_SECONDS=600 GEETHDB_TEST_SEED=7 cargo test -p geethdb-session --test garbage -- --nocapture
GEETHDB_TEST_SECONDS=600 GEETHDB_TEST_SEED=7 cargo test -p geethdb-types --test garbage -- --nocapture
```

They do not know which paths in the code they reach, as better tools for this do. That, a review by hand and an
attack on a real network are still missing.
